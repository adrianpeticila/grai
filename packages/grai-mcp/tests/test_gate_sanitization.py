"""Regression tests for ANSI escape sequence and control character sanitization."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]
MCP_GATE_PATH = REPO_ROOT / "packages" / "grai-mcp" / "src" / "grai_mcp" / "gate.py"
PLUGIN_GATE_PATH = REPO_ROOT / "plugin" / "grai-gate" / "scripts" / "gate.py"
GATE_SCRIPTS = (
    ("mcp", MCP_GATE_PATH),
    ("plugin", PLUGIN_GATE_PATH),
)

PROOF_DRAFT = (
    "This release note covers the build -- \x1b[31mMARKER\x1b[0m details for review.\n"
    "Another line also uses -- \x1b[31mMARKER\x1b[0m to trigger a hard tell.\n"
    "The third sentence keeps the draft realistic and easy to score.\n"
    "A fourth sentence gives the rhythm check enough text to run cleanly.\n"
)

CLEAN_DRAFT = (
    "Short note.\n"
    "The deployment finished cleanly without any extra drama or ceremony today.\n"
    "Logs stayed quiet.\n"
    "We checked metrics, traces, queues, and error budgets across every region before closing the ticket.\n"
)


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_gate(script_path, args, stdin_bytes=None):
    return subprocess.run(
        [sys.executable, str(script_path)] + list(args),
        input=stdin_bytes,
        capture_output=True,
        timeout=20,
    )


def _assert_no_terminal_controls(test_case, raw_bytes):
    text = raw_bytes.decode("utf-8", errors="replace")
    test_case.assertNotIn(b"\x1b", raw_bytes)
    for ch in text:
        code = ord(ch)
        if ch in ("\n", "\r"):
            continue
        test_case.assertFalse(
            code < 0x20 or 0x7F <= code <= 0x9F,
            "Unexpected control character U+%04X in output: %r" % (code, text),
        )


class GateSanitizationUnitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.modules = [
            (label, _load_module("gate_mod_" + label, path))
            for label, path in GATE_SCRIPTS
        ]

    def test_strip_terminal_controls_sequences_and_bytes(self):
        for label, mod in self.modules:
            with self.subTest(copy=label):
                strip = mod._strip_terminal_controls
                # 7-bit CSI SGR and private-mode cursor sequences
                self.assertEqual(strip("\x1b[31mRED\x1b[0m \x1b[?25ltext\x1b[2J"), "RED text")
                # 8-bit CSI
                self.assertEqual(strip("\x9b31mRED\x9b0m"), "RED")
                # OSC terminated by BEL and ST (7-bit and 8-bit)
                self.assertEqual(strip("\x1b]0;Window Title\x07safe"), "safe")
                self.assertEqual(
                    strip("\x1b]8;;https://evil.example\x1b\\click\x1b]8;;\x1b\\"),
                    "click",
                )
                self.assertEqual(strip("\x9d0;Title\x9cvisible"), "visible")
                # DCS / APC sequences
                self.assertEqual(strip("\x1bP1$r\x1b\\ok\x1b_apc\x1b\\"), "ok")
                # 2-byte and nF ESC sequences
                self.assertEqual(strip("\x1bc\x1b(Bhello"), "hello")
                # Malformed / incomplete ESC sequences (bare ESC at end, truncated CSI)
                self.assertEqual(strip("hello\x1b"), "hello")
                self.assertNotIn("\x1b", strip("hello\x1b[31"))
                # C0, DEL, and C1 control bytes
                self.assertEqual(strip("a\x00\x07\x08\x0b\x0c\x1fb\x7fc\x80\x85\x9fd"), "abcd")
                # Preserve regular spaces and printable Unicode
                prose = "Café naïve \u2014 日本語 text with spaces"
                self.assertEqual(strip(prose), prose)

    def test_sanitize_quote_strips_before_truncation_and_preserves_word_breaks(self):
        for label, mod in self.modules:
            with self.subTest(copy=label):
                # Long CSI sequences should not eat into the 64-char truncation budget
                raw = ("\x1b[38;5;196m" * 10) + "hello\n\tworld" + ("\x1b[0m" * 10)
                cleaned = mod._sanitize_quote(raw, limit=20)
                self.assertEqual(cleaned, "hello world")
                self.assertNotIn("\x1b", cleaned)

    def test_report_lines_defensively_sanitizes_prebuilt_result(self):
        for label, mod in self.modules:
            with self.subTest(copy=label):
                prebuilt = {
                    "pass": False,
                    "score": 50,
                    "cv": 0.25,
                    "flags": [
                        {
                            "key": "em_dash",
                            "name": "em-dash\x1b[31m",
                            "count": 2,
                            "penalty": 20,
                            "hard": True,
                            "quote": "bad \x1b]0;title\x07\x1b[31mQUOTE\x1b[0m\x07\x85",
                        }
                    ],
                    "worst": {
                        "key": "em_dash",
                        "name": "em-dash\x1b[31m",
                        "count": 2,
                        "penalty": 20,
                        "hard": True,
                        "quote": "bad \x1b]0;title\x07\x1b[31mQUOTE\x1b[0m\x07\x85",
                    },
                    "advisory": {},
                }
                rendered = "\n".join(mod.report_lines(prebuilt))
                self.assertIn('Worst offender: em-dash ("bad QUOTE")', rendered)
                _assert_no_terminal_controls(self, rendered.encode("utf-8"))

                # Quote that becomes empty after stripping should not render ("")
                prebuilt["worst"]["quote"] = "\x1b[31m\x1b[0m"
                rendered_empty = "\n".join(mod.report_lines(prebuilt))
                self.assertIn("- Worst offender: em-dash", rendered_empty)
                self.assertNotIn('("")', rendered_empty)

    def test_analyze_scoring_unchanged_on_raw_input(self):
        for label, mod in self.modules:
            with self.subTest(copy=label):
                result = mod.analyze(PROOF_DRAFT)
                self.assertFalse(result["pass"])
                self.assertIsNotNone(result["worst"])
                self.assertIn("MARKER", result["worst"]["quote"])
                self.assertNotIn("\x1b", result["worst"]["quote"])


class GateSanitizationCLITest(unittest.TestCase):
    def test_proof_draft_cli_and_hook_modes(self):
        for label, script in GATE_SCRIPTS:
            with self.subTest(copy=label):
                # CLI stdin mode
                proc = _run_gate(script, [], stdin_bytes=PROOF_DRAFT.encode("utf-8"))
                self.assertEqual(proc.returncode, 1)
                combined = proc.stdout + proc.stderr
                self.assertIn(b"Worst offender:", proc.stdout)
                self.assertIn(b"MARKER", proc.stdout)
                _assert_no_terminal_controls(self, combined)

                # PostToolUse hook mode (inline content)
                payload = json.dumps(
                    {
                        "toolCall": {
                            "args": {
                                "path": "draft.md",
                                "content": PROOF_DRAFT,
                            }
                        }
                    }
                ).encode("utf-8")
                hook_proc = _run_gate(script, ["--hook"], stdin_bytes=payload)
                self.assertEqual(hook_proc.returncode, 0)
                self.assertEqual(hook_proc.stdout.strip(), b"{}")
                self.assertIn(b"Worst offender:", hook_proc.stderr)
                self.assertIn(b"MARKER", hook_proc.stderr)
                _assert_no_terminal_controls(self, hook_proc.stdout + hook_proc.stderr)

    def test_osc_and_c0_c1_in_draft_quotes(self):
        draft = (
            "Release notes -- \x1b]0;PWN\x07\x07\x08\x7f\x85\x9b31mSAFE\x9b0m\x1b details here.\n"
            "Second line -- \x1b]8;;https://evil.example\x1b\\SAFE\x1b]8;;\x1b\\ triggers tell.\n"
            "Third sentence keeps the text realistic for scoring.\n"
            "Fourth sentence provides enough sentences for the cadence check.\n"
        )
        for label, script in GATE_SCRIPTS:
            with self.subTest(copy=label):
                proc = _run_gate(script, [], stdin_bytes=draft.encode("utf-8"))
                self.assertEqual(proc.returncode, 1)
                self.assertIn(b"SAFE", proc.stdout)
                _assert_no_terminal_controls(self, proc.stdout + proc.stderr)

    def test_malicious_filenames_and_cli_options(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            clean_file = tmp / "doc_\x1b[32mNAME\x1b[0m.md"
            clean_file.write_text(CLEAN_DRAFT, encoding="utf-8")

            fail_file_1 = tmp / "fail1_\x1b[31mONE\x1b[0m.md"
            fail_file_1.write_text(PROOF_DRAFT, encoding="utf-8")

            fail_file_2 = tmp / "fail2_\x1b]0;T\x07\x85TWO.md"
            fail_file_2.write_text(PROOF_DRAFT, encoding="utf-8")

            bin_file = tmp / "bin_\x1b[33mBIN\x1b[0m.md"
            bin_file.write_bytes(b"hello\x00world")

            missing_file = str(tmp / "missing_\x1b[35mGONE\x1b[0m.md")

            for label, script in GATE_SCRIPTS:
                with self.subTest(copy=label):
                    # -v clean filename
                    proc_v = _run_gate(script, ["-v", str(clean_file)])
                    self.assertEqual(proc_v.returncode, 0)
                    self.assertIn(b"NAME", proc_v.stdout)
                    _assert_no_terminal_controls(self, proc_v.stdout + proc_v.stderr)

                    # Multi-file failing output ("File: ...")
                    proc_multi = _run_gate(script, [str(fail_file_1), str(fail_file_2)])
                    self.assertEqual(proc_multi.returncode, 1)
                    self.assertIn(b"File:", proc_multi.stdout)
                    self.assertIn(b"ONE", proc_multi.stdout)
                    self.assertIn(b"TWO", proc_multi.stdout)
                    _assert_no_terminal_controls(self, proc_multi.stdout + proc_multi.stderr)

                    # Binary file error on stderr
                    proc_bin = _run_gate(script, [str(bin_file)])
                    self.assertEqual(proc_bin.returncode, 2)
                    self.assertIn(b"looks binary", proc_bin.stderr)
                    _assert_no_terminal_controls(self, proc_bin.stdout + proc_bin.stderr)

                    # Missing file error on stderr (checks both path and OSError str(exc))
                    proc_missing = _run_gate(script, [missing_file])
                    self.assertEqual(proc_missing.returncode, 2)
                    self.assertIn(b"cannot read", proc_missing.stderr)
                    self.assertIn(b"GONE", proc_missing.stderr)
                    _assert_no_terminal_controls(self, proc_missing.stdout + proc_missing.stderr)

                    # Unknown CLI option on stderr
                    proc_opt = _run_gate(script, ["--\x1b[31mbadopt\x1b[0m"])
                    self.assertEqual(proc_opt.returncode, 2)
                    self.assertIn(b"unknown option", proc_opt.stderr)
                    self.assertIn(b"--badopt", proc_opt.stderr)
                    _assert_no_terminal_controls(self, proc_opt.stdout + proc_opt.stderr)

                    # JSON mode preserves schema, exit codes, and emits no raw ESC
                    proc_json = _run_gate(script, ["-j", str(fail_file_1)])
                    self.assertEqual(proc_json.returncode, 1)
                    self.assertNotIn(b"\x1b", proc_json.stdout + proc_json.stderr)
                    parsed = json.loads(proc_json.stdout.decode("utf-8"))
                    self.assertFalse(parsed["pass"])
                    self.assertIn("flags", parsed)
                    self.assertIn("worst", parsed)
                    self.assertIn("report", parsed)
                    self.assertNotIn("\x1b", parsed["worst"]["quote"])


if __name__ == "__main__":
    unittest.main()
