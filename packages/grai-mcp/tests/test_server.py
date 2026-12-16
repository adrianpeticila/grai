"""End-to-end stdio handshake for the installed console script."""

import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

TIMEOUT = 20
SRC = Path(__file__).resolve().parent.parent / "src"
REPO_ROOT = Path(__file__).resolve().parents[3]
PLUGIN_SERVER_PATH = REPO_ROOT / "plugin" / "grai-gate" / "mcp_server.py"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import grai_mcp.gate as gate  # noqa: E402
import grai_mcp.server as server  # noqa: E402


def _load_plugin_server():
    prev = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("plugin_grai_mcp_server", PLUGIN_SERVER_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.dont_write_bytecode = prev


plugin_server = _load_plugin_server()


def _script():
    found = shutil.which("grai-gate-mcp")
    if found:
        return [found]
    return [sys.executable, "-m", "grai_mcp.server"]


def _run_raw(cmd, raw_input, env=None):
    proc = subprocess.run(
        cmd,
        input=raw_input,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        env=env,
    )
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    return proc, [json.loads(line) for line in lines]


def _run(messages):
    payload = "".join(json.dumps(m) + "\n" for m in messages)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC) + (":" + env["PYTHONPATH"] if "PYTHONPATH" in env else "")
    _, responses = _run_raw(_script(), payload, env=env)
    return responses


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


class MalformedInputResilienceTest(unittest.TestCase):
    def _server_commands(self):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(SRC) + (":" + env["PYTHONPATH"] if "PYTHONPATH" in env else "")
        return [
            ("grai_mcp", [sys.executable, "-m", "grai_mcp.server"], env),
            ("plugin", [sys.executable, "-B", str(PLUGIN_SERVER_PATH)], dict(os.environ)),
        ]

    def _server_modules(self):
        return [("grai_mcp", server), ("plugin", plugin_server)]

    def test_non_dict_params_returns_invalid_params_and_keeps_server_alive(self):
        payload = (
            '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":["marker"]}\n'
            '{"jsonrpc":"2.0","id":99,"method":"ping"}\n'
        )
        for label, cmd, env in self._server_commands():
            with self.subTest(server=label):
                proc, responses = _run_raw(cmd, payload, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(len(responses), 2)
                self.assertEqual(responses[0]["id"], 1)
                self.assertEqual(responses[0]["error"]["code"], -32602)
                self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 99, "result": {}})

    def test_non_dict_arguments_returns_invalid_params_and_keeps_server_alive(self):
        payload = (
            '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"grai_score_draft","arguments":["marker"]}}\n'
            '{"jsonrpc":"2.0","id":99,"method":"ping"}\n'
        )
        for label, cmd, env in self._server_commands():
            with self.subTest(server=label):
                proc, responses = _run_raw(cmd, payload, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(len(responses), 2)
                self.assertEqual(responses[0]["id"], 2)
                self.assertEqual(responses[0]["error"]["code"], -32602)
                self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 99, "result": {}})

    def test_non_dict_resources_read_params_returns_invalid_params(self):
        payload = (
            '{"jsonrpc":"2.0","id":3,"method":"resources/read","params":["ui://grai/app.html"]}\n'
            '{"jsonrpc":"2.0","id":99,"method":"ping"}\n'
        )
        env = dict(os.environ)
        env["PYTHONPATH"] = str(SRC) + (":" + env["PYTHONPATH"] if "PYTHONPATH" in env else "")
        proc, responses = _run_raw([sys.executable, "-m", "grai_mcp.server"], payload, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[0]["id"], 3)
        self.assertEqual(responses[0]["error"]["code"], -32602)
        self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 99, "result": {}})

    def test_deeply_nested_json_returns_parse_error_and_keeps_server_alive(self):
        nested = "[" * 100000 + "]" * 100000
        payload = nested + '\n{"jsonrpc":"2.0","id":99,"method":"ping"}\n'
        for label, cmd, env in self._server_commands():
            with self.subTest(server=label):
                proc, responses = _run_raw(cmd, payload, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(len(responses), 2)
                self.assertIsNone(responses[0]["id"])
                self.assertEqual(responses[0]["error"]["code"], -32700)
                self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 99, "result": {}})

    def test_call_tool_direct_rejects_non_dict_arguments(self):
        for label, mod in self._server_modules():
            with self.subTest(server=label):
                result = mod.call_tool("grai_score_draft", ["marker"])
                self.assertTrue(result.get("isError"))
                none_result = mod.call_tool("grai_score_draft", None)
                self.assertTrue(none_result.get("isError"))
                self.assertIn("text is required", none_result["content"][0]["text"])

    def test_verify_seal_catches_deeply_nested_json(self):
        nested = "[" * 100000 + "]" * 100000
        for label, mod in self._server_modules():
            with self.subTest(server=label):
                result = mod.call_tool("grai_verify_seal", {"record_json": nested})
                self.assertTrue(result.get("isError"))
                self.assertIn("not valid JSON", result["content"][0]["text"])

    def test_notification_with_invalid_params_emits_no_response(self):
        payload = (
            '{"jsonrpc":"2.0","method":"tools/call","params":["marker"]}\n'
            '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"grai_score_draft","arguments":["marker"]}}\n'
            '{"jsonrpc":"2.0","id":99,"method":"ping"}\n'
        )
        for label, cmd, env in self._server_commands():
            with self.subTest(server=label):
                proc, responses = _run_raw(cmd, payload, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(responses, [{"jsonrpc": "2.0", "id": 99, "result": {}}])

    def test_explicit_null_id_receives_error_response(self):
        payload = (
            '{"jsonrpc":"2.0","id":null,"method":"tools/call","params":["marker"]}\n'
            '{"jsonrpc":"2.0","id":null,"method":"tools/call","params":{"name":"grai_score_draft","arguments":["marker"]}}\n'
            '{"jsonrpc":"2.0","id":null,"method":"unknown/method"}\n'
            '{"jsonrpc":"2.0","method":"unknown/method"}\n'
        )
        for label, cmd, env in self._server_commands():
            with self.subTest(server=label):
                proc, responses = _run_raw(cmd, payload, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(len(responses), 3)
                self.assertEqual(responses[0]["id"], None)
                self.assertEqual(responses[0]["error"]["code"], -32602)
                self.assertEqual(responses[1]["id"], None)
                self.assertEqual(responses[1]["error"]["code"], -32602)
                self.assertEqual(responses[2]["id"], None)
                self.assertEqual(responses[2]["error"]["code"], -32601)

    def test_main_guards_unexpected_handler_exception(self):
        for label, mod in self._server_modules():
            with self.subTest(server=label):
                orig_handle = mod.handle

                def flaky_handle(message):
                    if isinstance(message, dict) and message.get("method") == "boom":
                        raise RuntimeError("secret internal details")
                    return orig_handle(message)

                stdin_data = (
                    '{"jsonrpc":"2.0","id":7,"method":"boom"}\n'
                    '{"jsonrpc":"2.0","id":null,"method":"boom"}\n'
                    '{"jsonrpc":"2.0","method":"boom"}\n'
                    '{"jsonrpc":"2.0","id":99,"method":"ping"}\n'
                )
                stdout_buf = io.StringIO()
                with (
                    mock.patch.object(mod, "handle", side_effect=flaky_handle),
                    mock.patch.object(sys, "stdin", io.StringIO(stdin_data)),
                    mock.patch.object(sys, "stdout", stdout_buf),
                ):
                    rc = mod.main()

                self.assertEqual(rc, 0)
                responses = [
                    json.loads(line)
                    for line in stdout_buf.getvalue().splitlines()
                    if line.strip()
                ]
                self.assertEqual(len(responses), 3)
                self.assertEqual(responses[0]["id"], 7)
                self.assertEqual(responses[0]["error"]["code"], -32603)
                self.assertEqual(responses[0]["error"]["message"], "Internal error")
                self.assertNotIn("secret internal details", json.dumps(responses[0]))
                self.assertEqual(responses[1]["id"], None)
                self.assertEqual(responses[1]["error"]["code"], -32603)
                self.assertEqual(responses[2], {"jsonrpc": "2.0", "id": 99, "result": {}})

    def test_omitted_and_null_params_and_arguments_remain_valid(self):
        payload = (
            '{"jsonrpc":"2.0","id":1,"method":"ping"}\n'
            '{"jsonrpc":"2.0","id":2,"method":"ping","params":null}\n'
            '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"grai_score_draft","arguments":null}}\n'
        )
        for label, cmd, env in self._server_commands():
            with self.subTest(server=label):
                proc, responses = _run_raw(cmd, payload, env=env)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(len(responses), 3)
                self.assertEqual(responses[0], {"jsonrpc": "2.0", "id": 1, "result": {}})
                self.assertEqual(responses[1], {"jsonrpc": "2.0", "id": 2, "result": {}})
                self.assertTrue(responses[2]["result"].get("isError"))


if __name__ == "__main__":
    unittest.main()
