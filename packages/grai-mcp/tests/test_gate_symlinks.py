"""Regression tests for symlink and non-regular file rejection in grai_mcp.gate."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SRC = Path(__file__).resolve().parent.parent / "src"
GATE_SCRIPT = SRC / "grai_mcp" / "gate.py"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import grai_mcp.gate as gate  # noqa: E402


def _run_gate(args, stdin_text=None):
    return subprocess.run(
        [sys.executable, str(GATE_SCRIPT)] + list(args),
        input=stdin_text,
        capture_output=True,
        text=True,
        timeout=20,
    )


class GateSymlinkTest(unittest.TestCase):
    def test_cli_refuses_symlink_to_outside_file(self):
        canary = "CANARY_OUTSIDE_REPO_TEXT"
        with tempfile.TemporaryDirectory(prefix="grai-mcp-outside-") as outside, (
            tempfile.TemporaryDirectory(prefix="grai-mcp-repo-")
        ) as repo:
            canary_file = Path(outside) / "secret.md"
            canary_file.write_text("marker -- %s\n" % canary, encoding="utf-8")
            link_path = Path(repo) / "canary-link.md"
            os.symlink(str(canary_file), str(link_path))

            proc = _run_gate(["-v", str(link_path)])

            self.assertEqual(proc.returncode, 2)
            self.assertIn(
                "[grai-gate] error: refusing symlink %s" % link_path,
                proc.stderr,
            )
            self.assertNotIn(canary, proc.stdout)
            self.assertNotIn(canary, proc.stderr)

    def test_cli_refuses_broken_symlink(self):
        with tempfile.TemporaryDirectory(prefix="grai-mcp-repo-") as repo:
            link_path = Path(repo) / "broken-link.md"
            os.symlink("/nonexistent/outside/secret.md", str(link_path))

            proc = _run_gate([str(link_path)])

            self.assertEqual(proc.returncode, 2)
            self.assertIn(
                "[grai-gate] error: refusing symlink %s" % link_path,
                proc.stderr,
            )

    def test_read_path_skips_symlink(self):
        canary = "CANARY_OUTSIDE_REPO_TEXT"
        with tempfile.TemporaryDirectory(prefix="grai-mcp-outside-") as outside, (
            tempfile.TemporaryDirectory(prefix="grai-mcp-repo-")
        ) as repo:
            canary_file = Path(outside) / "secret.md"
            canary_file.write_text("marker -- %s\n" % canary, encoding="utf-8")
            link_path = Path(repo) / "canary-link.md"
            os.symlink(str(canary_file), str(link_path))

            self.assertIsNone(gate._read_path("canary-link.md", [repo]))
            self.assertIsNone(gate._read_path(str(link_path), None))

    def test_cli_rejects_fifo_without_hanging(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("os.mkfifo not available on this platform")
        with tempfile.TemporaryDirectory(prefix="grai-mcp-fifo-") as repo:
            fifo_path = Path(repo) / "pipe.md"
            os.mkfifo(str(fifo_path))

            proc = _run_gate([str(fifo_path)])

            self.assertEqual(proc.returncode, 2)
            self.assertIn("cannot read", proc.stderr)

    def test_regular_file_stdin_and_json_unchanged(self):
        clean_text = (
            "Ship it now.\n\n"
            "The fix is a gate that reads after the write and stays quiet "
            "when the draft already sounds like a person typed it by hand.\n\n"
            "Keep notes short.\n\n"
            "That is the whole idea.\n"
        )
        slop_text = (
            "The pitch -- loud and polished -- lands first.\n"
            "Buyers stall on the second slide.\n"
            "A plain claim wins the room.\n"
            "The demo closes the deal.\n"
        )
        with tempfile.TemporaryDirectory(prefix="grai-mcp-regular-") as repo:
            clean_file = Path(repo) / "clean.md"
            clean_file.write_text(clean_text, encoding="utf-8")
            slop_file = Path(repo) / "slop.md"
            slop_file.write_text(slop_text, encoding="utf-8")

            proc_clean = _run_gate(["-j", str(clean_file)])
            self.assertEqual(proc_clean.returncode, 0)
            self.assertTrue(json.loads(proc_clean.stdout)["pass"])

            proc_slop = _run_gate([str(slop_file)])
            self.assertEqual(proc_slop.returncode, 1)

            proc_stdin = _run_gate([], stdin_text=clean_text)
            self.assertEqual(proc_stdin.returncode, 0)


if __name__ == "__main__":
    unittest.main()
