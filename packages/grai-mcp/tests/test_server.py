"""End-to-end stdio handshake for the installed console script."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest

TIMEOUT = 20
SRC = Path(__file__).resolve().parent.parent / "src"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import grai_mcp.gate as gate  # noqa: E402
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


class SecurityAndLimitsTest(unittest.TestCase):
    def test_html_comments_stripped_and_edge_cases(self):
        self.assertEqual(
            gate._strip_html_comments("alpha<!--hidden-->beta"),
            "alpha beta",
        )
        self.assertEqual(
            gate._strip_html_comments("a<!--1--><!--2-->b"),
            "a  b",
        )
        self.assertEqual(
            gate._strip_html_comments("a\n<!--\nline1\nline2\n-->\nb"),
            "a\n \nb",
        )
        self.assertEqual(
            gate._strip_html_comments("x<!-- outer <!-- inner -->y"),
            "x y",
        )
        self.assertEqual(
            gate._strip_html_comments("keep <!-- trailing text"),
            "keep <!-- trailing text",
        )
        self.assertEqual(
            gate._strip_html_comments("a<!--ok-->b<!--unclosed"),
            "a b<!--unclosed",
        )

        # Closed comment containing an em dash should not be flagged.
        clean_with_comment = (
            "Short line.\n"
            "<!-- " + gate.EM_DASH + " hidden slop -->\n"
            "A much longer sentence follows to keep the rhythm varied and natural.\n"
            "Stop.\n"
            "Another medium sentence rounds out the short sample.\n"
        )
        res = gate.analyze(clean_with_comment)
        self.assertFalse(any(f["key"] == "em_dash" for f in res["flags"]))

    def test_unclosed_html_comments_linear_time(self):
        burst = "<!--" * 20000
        t0 = time.perf_counter()
        self.assertEqual(gate._strip_html_comments(burst), burst)
        gate._parse_blocks(burst)
        self.assertLess(time.perf_counter() - t0, 0.1)

        t1 = time.perf_counter()
        gate.analyze(burst)
        self.assertLess(time.perf_counter() - t1, 0.25)

    def test_analyze_enforces_max_chars(self):
        with self.assertRaises(ValueError):
            gate.analyze("a" * (gate.MAX_CHARS + 1))

    def test_score_draft_rejects_oversized_input(self):
        res = server.call_tool(
            "grai_score_draft",
            {"text": "a" * (gate.MAX_CHARS + 5)},
        )
        self.assertTrue(res.get("isError"))

    def test_open_workbench_rejects_oversized_input(self):
        res = server.call_tool(
            "grai_open_workbench",
            {"text": "a" * (gate.MAX_CHARS + 5)},
        )
        self.assertTrue(res.get("isError"))


if __name__ == "__main__":
    unittest.main()
