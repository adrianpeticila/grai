"""Regression tests for bounded stdin reads and JSON RecursionError handling in gate.py."""

import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
GATE_SCRIPTS = (
    ("grai_mcp", REPO_ROOT / "packages" / "grai-mcp" / "src" / "grai_mcp" / "gate.py"),
    ("plugin", REPO_ROOT / "plugin" / "grai-gate" / "scripts" / "gate.py"),
)
TIMEOUT = 20


class _BoundedTrackingStdin:
    """In-memory stdin stand-in that records read size arguments and total chars read."""

    def __init__(self, total_chars, prefix="", fill="a"):
        self._prefix = prefix
        self._fill = fill
        self._total = total_chars
        self._pos = 0
        self.read_sizes = []

    def isatty(self):
        return False

    def read(self, size=-1):
        self.read_sizes.append(size)
        remaining = self._total - self._pos
        if remaining <= 0:
            return ""
        count = remaining if (size is None or size < 0) else min(size, remaining)
        start = self._pos
        end = start + count
        self._pos = end

        parts = []
        if start < len(self._prefix):
            parts.append(self._prefix[start:end])
        fill_count = end - max(start, len(self._prefix))
        if fill_count > 0:
            parts.append(self._fill * fill_count)
        return "".join(parts)


def _load_gate_module(name, path):
    prev_dont_write = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location(f"test_gate_{name}", str(path))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.dont_write_bytecode = prev_dont_write


def _stream_to_gate(script_path, payload_bytes, args=(), chunk_size=65536):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.Popen(
        [sys.executable, "-B", str(script_path)] + list(args),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    written = 0
    try:
        for offset in range(0, len(payload_bytes), chunk_size):
            chunk = payload_bytes[offset : offset + chunk_size]
            try:
                proc.stdin.write(chunk)
                proc.stdin.flush()
                written += len(chunk)
            except BrokenPipeError:
                break
    finally:
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        proc.stdin = None
    stdout, stderr = proc.communicate(timeout=TIMEOUT)
    return proc.returncode, stdout.decode("utf-8"), stderr.decode("utf-8"), written


class GateStdinHardeningTest(unittest.TestCase):
    def test_deeply_nested_json_fails_open(self):
        nested = ('{"a":' * 10000 + "1" + "}" * 10000).encode("ascii")
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        for label, script_path in GATE_SCRIPTS:
            with self.subTest(gate=label):
                proc = subprocess.run(
                    [sys.executable, "-B", str(script_path), "--hook"],
                    input=nested,
                    capture_output=True,
                    timeout=TIMEOUT,
                    env=env,
                )
                self.assertEqual(proc.returncode, 0)
                self.assertEqual(proc.stdout.decode("utf-8"), "{}\n")
                self.assertEqual(proc.stderr.decode("utf-8"), "")

    def test_oversized_json_hook_stdin_is_bounded_and_fails_open(self):
        six_mib = 6 * 1024 * 1024
        for label, script_path in GATE_SCRIPTS:
            with self.subTest(gate=label):
                gate = _load_gate_module(label, script_path)
                fake_stdin = _BoundedTrackingStdin(
                    total_chars=six_mib,
                    prefix='  {"toolCall": {"name": "write_file", "args": {"content": "',
                    fill="a",
                )
                fake_stdout = io.StringIO()
                fake_stderr = io.StringIO()
                with (
                    mock.patch.object(sys, "stdin", fake_stdin),
                    mock.patch.object(sys, "stdout", fake_stdout),
                    mock.patch.object(sys, "stderr", fake_stderr),
                ):
                    code = gate.run_cli(["--hook"])

                self.assertEqual(code, 0)
                self.assertEqual(fake_stdout.getvalue(), "{}\n")
                self.assertEqual(fake_stderr.getvalue(), "")
                self.assertEqual(fake_stdin.read_sizes, [gate.MAX_CHARS + 1])

    def test_oversized_plain_text_stdin_is_bounded_and_errors(self):
        six_mib = 6 * 1024 * 1024
        for label, script_path in GATE_SCRIPTS:
            with self.subTest(gate=label):
                gate = _load_gate_module(label, script_path)
                fake_stdin = _BoundedTrackingStdin(total_chars=six_mib, fill="a")
                fake_stdout = io.StringIO()
                fake_stderr = io.StringIO()
                with (
                    mock.patch.object(sys, "stdin", fake_stdin),
                    mock.patch.object(sys, "stdout", fake_stdout),
                    mock.patch.object(sys, "stderr", fake_stderr),
                ):
                    code = gate.run_cli([])

                self.assertEqual(code, 2)
                self.assertEqual(fake_stdout.getvalue(), "")
                self.assertIn(
                    f"[grai-gate] error: stdin exceeds the {gate.MAX_CHARS} character limit",
                    fake_stderr.getvalue(),
                )
                self.assertEqual(fake_stdin.read_sizes, [gate.MAX_CHARS + 1])

    def test_streaming_6mib_plain_text_over_pipe_stops_early(self):
        payload = b"a" * (6 * 1024 * 1024)
        for label, script_path in GATE_SCRIPTS:
            with self.subTest(gate=label):
                code, stdout, stderr, written = _stream_to_gate(script_path, payload)
                self.assertEqual(code, 2)
                self.assertEqual(stdout, "")
                self.assertIn(
                    "[grai-gate] error: stdin exceeds the 2000000 character limit",
                    stderr,
                )
                self.assertLess(written, len(payload))

    def test_streaming_6mib_json_hook_over_pipe_stops_early_and_fails_open(self):
        prefix = b'{"toolCall":{"name":"write_file","args":{"content":"'
        payload = prefix + b"a" * (6 * 1024 * 1024 - len(prefix) - 4) + b'"}}}'
        for label, script_path in GATE_SCRIPTS:
            with self.subTest(gate=label):
                code, stdout, stderr, written = _stream_to_gate(
                    script_path, payload, args=["--hook"]
                )
                self.assertEqual(code, 0)
                self.assertEqual(stdout, "{}\n")
                self.assertEqual(stderr, "")
                self.assertLess(written, len(payload))

    def test_valid_hook_json_under_limit_still_runs_hook(self):
        payload = json.dumps(
            {
                "toolCall": {
                    "name": "write_to_file",
                    "args": {
                        "TargetFile": "draft.md",
                        "CodeContent": (
                            "The pitch \u2014 loud and polished \u2014 lands first.\n"
                            "Buyers stall on the second slide.\n"
                            "A plain claim wins the room.\n"
                            "The demo closes the deal.\n"
                        ),
                    },
                }
            }
        ).encode("utf-8")
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        for label, script_path in GATE_SCRIPTS:
            with self.subTest(gate=label):
                proc = subprocess.run(
                    [sys.executable, "-B", str(script_path), "--hook"],
                    input=payload,
                    capture_output=True,
                    timeout=TIMEOUT,
                    env=env,
                )
                self.assertEqual(proc.returncode, 0)
                self.assertEqual(proc.stdout.decode("utf-8"), "{}\n")
                self.assertIn("em dash", proc.stderr.decode("utf-8").lower())


if __name__ == "__main__":
    unittest.main()
