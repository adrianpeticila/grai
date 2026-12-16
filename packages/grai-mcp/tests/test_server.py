"""End-to-end stdio handshake for the installed console script."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

TIMEOUT = 20
SRC = Path(__file__).resolve().parent.parent / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import grai_mcp.server as server  # noqa: E402


def _script():
    found = shutil.which("grai-gate-mcp")
    if found:
        return [found]
    return [sys.executable, "-m", "grai_mcp.server"]


def _run(messages):
    payload = "".join(json.dumps(m) + "\n" for m in messages)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC) + (":" + env["PYTHONPATH"] if "PYTHONPATH" in env else "")
    proc = subprocess.run(
        _script(),
        input=payload,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env=env,
    )
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return [json.loads(line) for line in lines]


class HandshakeTest(unittest.TestCase):
    def test_initialize_and_list(self):
        responses = _run(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            ]
        )
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "grai-gate")
        self.assertIn("resources", responses[0]["result"]["capabilities"])
        names = [t["name"] for t in responses[1]["result"]["tools"]]
        self.assertEqual(
            names,
            [
                "grai_score_draft",
                "grai_open_workbench",
                "grai_issue_agency_seal",
                "grai_verify_seal",
            ],
        )

    def test_mcp_app_resource_and_workbench(self):
        responses = _run(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "id": 2, "method": "resources/list", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "resources/read",
                    "params": {"uri": "ui://grai/app.html"},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {"name": "grai_open_workbench", "arguments": {}},
                },
            ]
        )
        resources = responses[1]["result"]["resources"]
        self.assertEqual(resources[0]["uri"], "ui://grai/app.html")
        self.assertEqual(resources[0]["mimeType"], "text/html;profile=mcp-app")

        contents = responses[2]["result"]["contents"]
        self.assertEqual(contents[0]["mimeType"], "text/html;profile=mcp-app")
        self.assertIn("<!DOCTYPE html>", contents[0]["text"])
        self.assertIn("<script>", contents[0]["text"])

        wb = responses[3]["result"]
        self.assertFalse(wb.get("isError", False))
        self.assertEqual(wb["structuredContent"]["mode"], "workbench")
        self.assertEqual(responses[0]["result"]["protocolVersion"], "2025-06-18")

    def test_short_draft_is_not_pass(self):
        responses = _run(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "grai_score_draft",
                        "arguments": {"text": "First sentence here. Second sentence here."},
                    },
                },
            ]
        )
        sc = responses[-1]["result"]["structuredContent"]
        self.assertIsNone(sc["score"])
        self.assertIsNone(sc["pass"])
        self.assertIn("cta", sc)

    def test_score_is_local(self):
        text = (
            "The gate reads the draft. It counts sentence length. It flags the "
            "patterns. Nothing leaves the machine. The score comes back."
        )
        responses = _run(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "grai_score_draft",
                        "arguments": {"text": text},
                    },
                },
            ]
        )
        result = responses[-1]["result"]
        self.assertFalse(result.get("isError", False))
        body = json.loads(result["content"][0]["text"])
        self.assertTrue(body["ok"])
        self.assertIn("score", body)
        self.assertIn("cv", body)

    def test_empty_text_is_rejected(self):
        responses = _run(
            [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "grai_score_draft", "arguments": {"text": "  "}},
                },
            ]
        )
        self.assertTrue(responses[-1]["result"].get("isError"))


class ScoreOfflineContractTest(unittest.TestCase):
    def setUp(self):
        self._orig_analyze = server.gate_engine.analyze
        self._orig_post = server._post_json
        self.network_calls = []

    def tearDown(self):
        server.gate_engine.analyze = self._orig_analyze
        server._post_json = self._orig_post

    def _forbid_network(self, *args, **kwargs):
        self.network_calls.append((args, kwargs))
        raise AssertionError("score path attempted a network call")

    def test_analyze_failure_never_posts(self):
        def boom(text):
            raise RuntimeError("engine exploded")

        server.gate_engine.analyze = boom
        server._post_json = self._forbid_network

        with self.assertRaises(ValueError):
            server._score_payload("One sentence here. Another one follows. A third.")

        self.assertEqual(self.network_calls, [])

    def test_tool_call_returns_error_without_posting(self):
        def boom(text):
            raise RuntimeError("engine exploded")

        server.gate_engine.analyze = boom
        server._post_json = self._forbid_network

        result = server.call_tool(
            "grai_score_draft",
            {"text": "One sentence here. Another one follows. A third."},
        )

        self.assertTrue(result.get("isError"))
        self.assertEqual(self.network_calls, [])


class GateCliEndOfOptionsTest(unittest.TestCase):
    GATE_SCRIPT = SRC / "grai_mcp" / "gate.py"
    CLEAN_TEXT = (
        "# A gate, not a cheerleader\n\n"
        "Buy it now.\n\n"
        "Post blur hits the moment five tools write with one template voice, "
        "so I cut the draft to one sentence and watched the room lean in.\n\n"
        "Ship smaller.\n\n"
        "The fix is a gate that reads after the write and stays quiet when the "
        "draft already sounds like a person typed it by hand at some ungodly hour.\n\n"
        "That is the whole idea.\n"
    )
    FAILING_TEXT = (
        "Here's why the demo kills the deal.\n"
        "Buyers stall on credibility.\n"
        "A noisy room went quiet fast.\n"
        "Proof beats promises in month two.\n"
    )

    def _run_gate(self, args, cwd, stdin_text=None):
        return subprocess.run(
            [sys.executable, str(self.GATE_SCRIPT)] + list(args),
            input=stdin_text,
            capture_output=True,
            text=True,
            cwd=str(cwd),
            timeout=TIMEOUT,
        )

    def test_end_of_options_scans_dash_h_and_failing_draft(self):
        with tempfile.TemporaryDirectory(prefix="grai-mcp-gate-") as tmpdir:
            root = Path(tmpdir)
            (root / "failing_draft.md").write_text(self.FAILING_TEXT, encoding="utf-8")
            (root / "-h").write_text(self.CLEAN_TEXT, encoding="utf-8")

            proc = self._run_gate(["--", "failing_draft.md", "-h"], cwd=root)
            self.assertEqual(proc.returncode, 1)
            self.assertNotIn("Usage:", proc.stdout)
            self.assertIn("[grai-gate] Slop Score:", proc.stdout)
            self.assertEqual(proc.stderr, "")

            proc_verbose = self._run_gate(["-v", "--", "failing_draft.md", "-h"], cwd=root)
            self.assertEqual(proc_verbose.returncode, 1)
            self.assertIn("File: failing_draft.md", proc_verbose.stdout)
            self.assertIn("clean: -h", proc_verbose.stdout)

    def test_end_of_options_scans_dash_prefixed_filename_with_flags(self):
        with tempfile.TemporaryDirectory(prefix="grai-mcp-gate-") as tmpdir:
            root = Path(tmpdir)
            (root / "-marker.md").write_text(self.FAILING_TEXT, encoding="utf-8")

            proc = self._run_gate(["-v", "--", "-marker.md"], cwd=root)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("[grai-gate] Slop Score:", proc.stdout)
            self.assertEqual(proc.stderr, "")

            proc_json = self._run_gate(["-j", "--", "-marker.md"], cwd=root)
            self.assertEqual(proc_json.returncode, 1)
            payload = json.loads(proc_json.stdout)
            self.assertFalse(payload["pass"])
            self.assertEqual(payload["file"], "-marker.md")

    def test_end_of_options_allows_literal_double_dash_filename(self):
        with tempfile.TemporaryDirectory(prefix="grai-mcp-gate-") as tmpdir:
            root = Path(tmpdir)
            (root / "--").write_text(self.FAILING_TEXT, encoding="utf-8")

            proc = self._run_gate(["--", "--"], cwd=root)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("[grai-gate] Slop Score:", proc.stdout)
            self.assertEqual(proc.stderr, "")

    def test_end_of_options_with_no_files_uses_stdin(self):
        with tempfile.TemporaryDirectory(prefix="grai-mcp-gate-") as tmpdir:
            proc = self._run_gate(["--"], cwd=tmpdir, stdin_text=self.FAILING_TEXT)
            self.assertEqual(proc.returncode, 1)
            self.assertTrue(proc.stdout.startswith("[grai-gate] Slop Score:"))

            proc_clean = self._run_gate(["-v", "--"], cwd=tmpdir, stdin_text=self.CLEAN_TEXT)
            self.assertEqual(proc_clean.returncode, 0)
            self.assertIn("clean:", proc_clean.stdout)


if __name__ == "__main__":
    unittest.main()
