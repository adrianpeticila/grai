#!/usr/bin/env python3
"""grai-gate deterministic test suite.

The suite exercises the shipped engine, the command line, and the Antigravity
hook contract. It has no third-party dependencies. Exit 0 means every check
passed. Exit 1 means at least one check failed.

Set GRAI_GATE_PATH to point at another build to prove the suite can fail.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent / "grai-gate"
DEFAULT_GATE = PLUGIN / "scripts" / "gate.py"
GATE = Path(os.environ.get("GRAI_GATE_PATH", str(DEFAULT_GATE))).resolve()

EM = chr(8212)
DOUBLE = chr(45) * 2
TRIPLE = chr(45) * 3
UTM = (
    "https://grai.page?utm_source=antigravity"
    "&utm_medium=gate&utm_campaign=gate_v0.1#developer"
)

RESULTS = []
SAMPLES = {}


def record(name, passed, detail=""):
    RESULTS.append((name, bool(passed)))
    note = (" :: " + detail) if (detail and not passed) else ""
    print(("PASS " if passed else "FAIL ") + name + note)


def check(name, function):
    try:
        function()
    except Exception as exc:
        record(name, False, "%s: %s" % (exc.__class__.__name__, exc))
        return
    record(name, True)


def run(args, stdin_text=None, env=None, cwd=None):
    child_env = os.environ.copy()
    for key in ("GRAI_UTM_SOURCE", "GITHUB_ACTIONS", "PRE_COMMIT"):
        child_env.pop(key, None)
    if env:
        child_env.update(env)
    return subprocess.run(
        [sys.executable, str(GATE)] + list(args),
        input=stdin_text,
        capture_output=True,
        text=True,
        cwd=str(cwd or PLUGIN),
        env=child_env,
    )


def hook_payload(path, content=None, tool="write_to_file", error=None, workspaces=None):
    args = {"TargetFile": path}
    if content is not None:
        args["CodeContent"] = content
    payload = {"toolCall": {"name": tool, "args": args}}
    if workspaces is not None:
        payload["workspacePaths"] = workspaces
    if error is not None:
        payload["error"] = error
    return json.dumps(payload)


def write_sample(directory, name, text):
    path = Path(directory) / name
    path.write_text(text, encoding="utf-8")
    return path


def make_samples(directory):
    clean = """# A gate, not a cheerleader

Buy it now.

Post blur hits the moment five tools write with one template voice, so I cut the draft to one sentence and watched the room lean in.

Ship smaller.

The fix is a gate that reads after the write and stays quiet when the draft already sounds like a person typed it by hand at some ungodly hour.

Notes:
- Keep review notes short.
- A score printed once beats ten vague gut feelings.

That is the whole idea.
"""
    em_dash = (
        "The pitch " + EM + " loud and polished " + EM + " lands first.\n"
        "Buyers stall on the second slide.\n"
        "A plain claim wins the room.\n"
        "The demo closes the deal.\n"
    )
    double_dash = (
        "The pitch " + DOUBLE + " loud and polished " + DOUBLE + " lands first.\n"
        "Buyers stall on the second slide.\n"
        "A plain claim wins the room.\n"
        "The demo closes the deal.\n"
    )
    heres = (
        "Here's why the demo kills the deal.\n"
        "Buyers stall on credibility.\n"
        "A noisy room went quiet fast.\n"
        "Proof beats promises in month two.\n"
    )
    contrast = (
        "It is not a marketing problem, it is a positioning problem.\n"
        "Rewrites happen weekly.\n"
        "Positioning holds for quarters.\n"
        "Cheap talk fills the calendar.\n"
    )
    arrows = (
        "- Queue drains -> deploy the staging build now\n"
        "- Third branch lands -> the review pile grows\n"
        "The release train leaves on Friday.\n"
    )
    triplets = (
        "# Cadence\n"
        "A long opening line gives this section a pulse before the list begins.\n"
        "- We ship the core onboarding flow every week.\n"
        "- We shape the story around real numbers daily.\n"
        "- We burn the roadmap notes nobody reads now.\n"
        "Then prose breaks the bullet run for good.\n"
    )
    triplets_four = (
        "- We ship the core onboarding flow every week.\n"
        "- We shape the story around real numbers daily.\n"
        "- We burn the roadmap notes nobody reads now.\n"
        "- We keep the release notes shorter than the meeting.\n"
    )
    closing = (
        "Budgets shift by the week.\n"
        "Roadmaps die at the first investor call.\n"
        "Thoughts?\n"
    )
    zombies = (
        "Delving into retention shows the month one drop.\n"
        "Founders keep trying to leverage the platform.\n"
        "It is a game changer for hiring.\n"
        "More soon.\n"
    )
    flat = (
        "One two three four.\n"
        "Five six seven eight.\n"
        "Nine ten eleven twelve.\n"
        "One two three four.\n"
        "Five six seven eight.\n"
    )
    low_burst = (
        "Ship it now.\n"
        "The draft reads like a brochure.\n"
        "A longer sentence gives the whole paragraph a pulse.\n"
        "Cut the rest and ship.\n"
        "Keep the one line that earns its place.\n"
    )
    borderline = (
        "Ship it now.\n"
        "The draft reads like a brochure.\n"
        "A longer sentence gives the whole paragraph a real pulse.\n"
        "Cut the rest and ship.\n"
        "Keep the one line that earns its place.\n"
    )
    fenced = (
        "The prose outside the fence is short.\n"
        "A second sentence gives the sample a longer rhythm so the cadence math has something to work with.\n"
        "```\n"
        "Inside the fence: " + EM + " delve deeper " + DOUBLE + " -> done\n"
        "```\n"
    )
    frontmatter = (
        TRIPLE + "\n"
        + "title: Gate notes\n"
        + "note: has an " + EM + " and a delve\n"
        + TRIPLE + "\n"
        + "The first line stays short.\n"
        + "A second sentence runs long enough to give the sample some real rhythm and a little air.\n"
        + "Third line lands.\n"
        + "The fourth sentence keeps going for a while, because flat cadence is the thing this engine is built to catch.\n"
        + "Done.\n"
    )
    verdict = (
        "The harsh reality is: pricing low will burn your capital fast.\n"
        "We learned this the hard way.\n"
        "Never compromise margin.\n"
    )
    quote_colon = (
        "The founder said: we doubled our prices yesterday.\n"
        "Revenue grew that week.\n"
        "Nobody complained.\n"
    )
    prose_triad = (
        "Why did they leave? Was it the pricing? Could they not afford support?\n"
        "We called each one.\n"
        "The feedback was sobering.\n"
    )
    smooth_bridge = (
        "That's why we restructured the entire billing tier last Monday.\n\n"
        "In other words, monthly subscribers were transitioned to annual.\n\n"
        "This means that support volume dropped ninety percent.\n"
    )

    SAMPLES["clean"] = write_sample(directory, "clean.md", clean)
    SAMPLES["em_dash"] = write_sample(directory, "em_dash.md", em_dash)
    SAMPLES["double_dash"] = write_sample(directory, "double_dash.md", double_dash)
    SAMPLES["heres"] = write_sample(directory, "heres.md", heres)
    SAMPLES["contrast"] = write_sample(directory, "contrast.md", contrast)
    SAMPLES["arrows"] = write_sample(directory, "arrows.md", arrows)
    SAMPLES["triplets"] = write_sample(directory, "triplets.md", triplets)
    SAMPLES["triplets_four"] = write_sample(directory, "triplets_four.md", triplets_four)
    SAMPLES["closing"] = write_sample(directory, "closing.md", closing)
    SAMPLES["zombies"] = write_sample(directory, "zombies.md", zombies)
    SAMPLES["flat"] = write_sample(directory, "flat.md", flat)
    SAMPLES["low_burst"] = write_sample(directory, "low_burst.md", low_burst)
    SAMPLES["borderline"] = write_sample(directory, "borderline.md", borderline)
    SAMPLES["fenced"] = write_sample(directory, "fenced.md", fenced)
    SAMPLES["frontmatter"] = write_sample(directory, "frontmatter.md", frontmatter)
    SAMPLES["verdict"] = write_sample(directory, "verdict.md", verdict)
    SAMPLES["quote_colon"] = write_sample(directory, "quote_colon.md", quote_colon)
    SAMPLES["prose_triad"] = write_sample(directory, "prose_triad.md", prose_triad)
    SAMPLES["smooth_bridge"] = write_sample(directory, "smooth_bridge.md", smooth_bridge)


def result_for(key):
    return gate.analyze(SAMPLES[key].read_text(encoding="utf-8"))


def has_flag(result, key):
    return any(item["key"] == key for item in result["flags"])


def test_clean_engine():
    result = result_for("clean")
    assert result["pass"] is True
    assert result["score"] == 100
    assert result["hard_flags"] == 0
    assert result["flags"] == []
    assert result["cv"] is not None and result["cv"] >= 0.40


def test_clean_report_empty():
    assert gate.report_lines(result_for("clean")) == []


def test_em_dash():
    result = result_for("em_dash")
    assert has_flag(result, "em_dash")
    assert result["score"] < 85
    assert result["pass"] is False


def test_double_hyphen():
    result = result_for("double_dash")
    assert has_flag(result, "em_dash")
    assert result["pass"] is False


def test_heres():
    result = result_for("heres")
    assert has_flag(result, "heres_why")
    assert result["pass"] is False


def test_contrast():
    result = result_for("contrast")
    assert has_flag(result, "contrast")
    assert result["pass"] is False


def test_arrows():
    result = result_for("arrows")
    assert has_flag(result, "arrows")
    assert result["pass"] is False


def test_triplets():
    result = result_for("triplets")
    assert has_flag(result, "triplet")
    assert result["pass"] is False


def test_triplets_four_ignored():
    result = result_for("triplets_four")
    assert not has_flag(result, "triplet")


def test_closing():
    result = result_for("closing")
    assert has_flag(result, "closing")
    assert result["pass"] is False


def test_zombies():
    result = result_for("zombies")
    zombie = [item for item in result["flags"] if item["key"] == "zombie"]
    assert len(zombie) == 1
    assert zombie[0]["count"] >= 3
    assert zombie[0]["hard"] is False
    assert result["pass"] is False


def test_flat():
    result = result_for("flat")
    assert has_flag(result, "flat")
    assert result["cv"] is not None and result["cv"] < 0.32
    assert result["pass"] is False


def test_low_burst():
    result = result_for("low_burst")
    assert has_flag(result, "low_burst")
    assert result["cv"] is not None and 0.32 <= result["cv"] < 0.35
    assert result["pass"] is False


def test_borderline():
    result = result_for("borderline")
    assert has_flag(result, "borderline")
    assert result["cv"] is not None and 0.35 <= result["cv"] < 0.40
    assert result["pass"] is True


def test_verdict_colon():
    result = result_for("verdict")
    assert has_flag(result, "verdict_colon")


def test_quote_colon_clean():
    result = result_for("quote_colon")
    assert not has_flag(result, "verdict_colon")


def test_prose_triad():
    result = result_for("prose_triad")
    assert has_flag(result, "prose_triad")


def test_smooth_bridge():
    result = result_for("smooth_bridge")
    assert has_flag(result, "smooth_bridge")


def test_advisory_metrics():
    result = result_for("clean")
    adv = result.get("advisory", {})
    assert "lexical_mtld" in adv
    assert "structure_density" in adv


def test_long_single_hard_flag_passes():
    lines = []
    for index in range(30):
        if index % 3 == 0:
            lines.append("Short line %d." % index)
        elif index % 3 == 1:
            lines.append(
                "This is a longer sentence number %d with enough words to move the rhythm around."
                % index
            )
        else:
            lines.append("Medium sentence %d sits here." % index)
    lines.append("It is not a marketing problem, it is a positioning problem.")
    result = gate.analyze("\n".join(lines) + "\n")
    assert result["sentences"] >= 20
    assert result["hard_occurrences"] == 1
    assert result["pass"] is True


def test_long_dense_hard_flags_fail():
    lines = []
    for index in range(20):
        lines.append("Short line %d." % index)
        lines.append("It is not problem %d, it is opportunity %d." % (index, index))
    result = gate.analyze("\n".join(lines) + "\n")
    assert result["sentences"] >= 20
    assert result["hard_occurrences"] >= 2
    assert result["pass"] is False


def test_fenced_ignored():
    result = result_for("fenced")
    assert result["pass"] is True
    assert result["flags"] == []


def test_frontmatter_ignored():
    result = result_for("frontmatter")
    assert result["pass"] is True
    assert result["flags"] == []


def test_report_shape():
    result = result_for("em_dash")
    lines = gate.report_lines(result, source="antigravity")
    assert len(lines) == 5
    assert lines[0].startswith("[grai-gate] Slop Score:")
    assert lines[1].startswith("- Worst offender:")
    assert lines[2].startswith("- Tells detected:")
    assert lines[3].startswith(
        '- Fix prompt: "Fix the flagged tells only. Do not pad, split or '
        'merge sentences to move the rhythm. The CV is measured after the '
        'edit, never targeted. Eliminate: '
    )
    assert lines[4].startswith("- Pro Cockpit:")
    joined = "\n".join(lines)
    assert EM not in joined
    assert DOUBLE not in joined
    assert UTM in joined


def test_report_names_match():
    result = result_for("em_dash")
    lines = gate.report_lines(result)
    for item in result["flags"]:
        assert item["name"] in lines[2]
        assert item["name"] in lines[3]


def test_utm_default_cli():
    proc = run([str(SAMPLES["em_dash"])])
    assert proc.returncode == 1
    assert "utm_source=cli" in proc.stdout
    assert "utm_medium=gate" in proc.stdout
    assert "#developer" in proc.stdout


def test_utm_env_override_wins():
    proc = run(
        [str(SAMPLES["em_dash"])],
        env={"GRAI_UTM_SOURCE": "precommit", "GITHUB_ACTIONS": "true"},
    )
    assert proc.returncode == 1
    assert "utm_source=precommit" in proc.stdout
    assert "utm_source=github-action" not in proc.stdout


def test_utm_detect_pre_commit():
    proc = run([str(SAMPLES["em_dash"])], env={"PRE_COMMIT": "1"})
    assert proc.returncode == 1
    assert "utm_source=precommit" in proc.stdout


def test_utm_detect_github_actions():
    proc = run([str(SAMPLES["em_dash"])], env={"GITHUB_ACTIONS": "true"})
    assert proc.returncode == 1
    assert "utm_source=github-action" in proc.stdout


def test_utm_override_sanitized():
    proc = run(
        [str(SAMPLES["em_dash"])],
        env={"GRAI_UTM_SOURCE": "Bad Source!<x>"},
    )
    assert proc.returncode == 1
    assert "utm_source=badsourcex" in proc.stdout


def test_cli_clean_silent():
    proc = run([str(SAMPLES["clean"])])
    assert proc.returncode == 0
    assert proc.stdout == ""
    assert proc.stderr == ""


def test_cli_slop():
    proc = run([str(SAMPLES["em_dash"])])
    assert proc.returncode == 1
    assert proc.stdout.count("[grai-gate] Slop Score:") == 1
    assert len(proc.stdout.strip().splitlines()) == 5


def test_cli_json_clean():
    proc = run(["-j", str(SAMPLES["clean"])])
    assert proc.returncode == 0
    value = json.loads(proc.stdout)
    assert value["pass"] is True
    assert value["score"] == 100
    assert value["flags"] == []
    assert value["report"] == []


def test_cli_json_slop():
    proc = run(["-j", str(SAMPLES["em_dash"])])
    assert proc.returncode == 1
    value = json.loads(proc.stdout)
    assert value["pass"] is False
    assert len(value["report"]) == 5
    assert value["worst"]["name"] == "em dash"


def test_cli_verbose_clean():
    proc = run(["-v", str(SAMPLES["clean"])])
    assert proc.returncode == 0
    assert "clean:" in proc.stdout
    assert "score 100/100" in proc.stdout


def test_cli_multi():
    proc = run([
        str(SAMPLES["clean"]),
        str(SAMPLES["em_dash"]),
        str(SAMPLES["heres"]),
    ])
    assert proc.returncode == 1
    assert proc.stdout.count("File:") == 2
    assert proc.stdout.count("[grai-gate] Slop Score:") == 2


def test_cli_missing():
    proc = run([str(SAMPLES["clean"].parent / "ghost.md")])
    assert proc.returncode == 2
    assert "cannot read" in proc.stderr


def test_cli_symlink_rejected():
    canary = "CANARY_OUTSIDE_REPO_TEXT"
    with tempfile.TemporaryDirectory(prefix="grai-canary-outside-") as outside:
        canary_file = Path(outside) / "secret.md"
        canary_file.write_text("marker -- %s\n" % canary, encoding="utf-8")
        link_path = SAMPLES["clean"].parent / "canary-link.md"
        if link_path.exists() or link_path.is_symlink():
            link_path.unlink()
        os.symlink(str(canary_file), str(link_path))
        try:
            proc = run(["-v", str(link_path)])
        finally:
            if link_path.is_symlink():
                link_path.unlink()
        assert proc.returncode == 2
        assert "[grai-gate] error: refusing symlink" in proc.stderr
        assert canary not in proc.stdout
        assert canary not in proc.stderr


def test_cli_fifo_rejected():
    if not hasattr(os, "mkfifo"):
        return
    fifo_path = SAMPLES["clean"].parent / "pipe.md"
    if fifo_path.exists():
        fifo_path.unlink()
    os.mkfifo(str(fifo_path))
    try:
        proc = run([str(fifo_path)])
    finally:
        if fifo_path.exists():
            fifo_path.unlink()
    assert proc.returncode == 2
    assert "cannot read" in proc.stderr


def test_hook_symlink_ignored():
    canary = "CANARY_OUTSIDE_REPO_TEXT"
    with tempfile.TemporaryDirectory(prefix="grai-canary-hook-") as outside:
        canary_file = Path(outside) / "secret.md"
        canary_file.write_text(
            SAMPLES["em_dash"].read_text(encoding="utf-8") + "\n" + canary + "\n",
            encoding="utf-8",
        )
        link_path = SAMPLES["clean"].parent / "hook-link.md"
        if link_path.exists() or link_path.is_symlink():
            link_path.unlink()
        os.symlink(str(canary_file), str(link_path))
        try:
            proc = run(
                ["--hook"],
                stdin_text=hook_payload(
                    str(link_path),
                    workspaces=[str(SAMPLES["clean"].parent)],
                ),
            )
        finally:
            if link_path.is_symlink():
                link_path.unlink()
        assert proc.returncode == 0
        assert proc.stdout == "{}\n"
        assert proc.stderr == ""
        assert canary not in proc.stdout
        assert canary not in proc.stderr


def test_cli_stdin_clean():
    text = SAMPLES["clean"].read_text(encoding="utf-8")
    proc = run([], stdin_text=text)
    assert proc.returncode == 0
    assert proc.stdout == ""
    assert proc.stderr == ""


def test_cli_stdin_slop():
    text = SAMPLES["em_dash"].read_text(encoding="utf-8")
    proc = run([], stdin_text=text)
    assert proc.returncode == 1
    assert proc.stdout.startswith("[grai-gate] Slop Score:")


def test_cli_stdin_link():
    text = (
        "[docs](https://example.com) Here is why we ship fast. "
        "It is not marketing, it is positioning. "
        "One two three four. Five six seven eight.\n"
    )
    proc = run([], stdin_text=text)
    assert proc.returncode == 1
    assert proc.stdout.startswith("[grai-gate] Slop Score:")


def test_cli_help():
    for flag in ("-h", "--help"):
        proc = run([flag])
        assert proc.returncode == 0
        assert "Usage:" in proc.stdout
        assert "advisory style linter" in proc.stdout
        assert "anti-slop" not in proc.stdout
        assert "slop found" in proc.stdout
        assert DOUBLE not in proc.stdout.replace("--help", "").replace("--hook", "")
    action = (PLUGIN / "action.yml").read_text(encoding="utf-8")
    assert "anti-slop" not in action
    assert "Deterministic style check" in action


def test_cli_end_of_options_help_filename():
    with tempfile.TemporaryDirectory(prefix="grai-gate-eoo-") as tmpdir:
        write_sample(tmpdir, "failing_draft.md", SAMPLES["em_dash"].read_text(encoding="utf-8"))
        write_sample(tmpdir, "-h", SAMPLES["clean"].read_text(encoding="utf-8"))
        proc = run(["--", "failing_draft.md", "-h"], cwd=tmpdir)
        assert proc.returncode == 1
        assert "Usage:" not in proc.stdout
        assert "[grai-gate] Slop Score:" in proc.stdout
        assert proc.stderr == ""

        proc_verbose = run(["-v", "--", "failing_draft.md", "-h"], cwd=tmpdir)
        assert proc_verbose.returncode == 1
        assert "Usage:" not in proc_verbose.stdout
        assert "File: failing_draft.md" in proc_verbose.stdout
        assert "clean: -h" in proc_verbose.stdout


def test_cli_end_of_options_dash_filename():
    with tempfile.TemporaryDirectory(prefix="grai-gate-eoo-") as tmpdir:
        write_sample(tmpdir, "-marker.md", SAMPLES["em_dash"].read_text(encoding="utf-8"))
        proc = run(["-v", "--", "-marker.md"], cwd=tmpdir)
        assert proc.returncode == 1
        assert "[grai-gate] Slop Score:" in proc.stdout
        assert proc.stderr == ""

        proc_json = run(["-j", "--", "-marker.md"], cwd=tmpdir)
        assert proc_json.returncode == 1
        value = json.loads(proc_json.stdout)
        assert value["pass"] is False
        assert value["file"] == "-marker.md"


def test_cli_end_of_options_literal_double_dash():
    with tempfile.TemporaryDirectory(prefix="grai-gate-eoo-") as tmpdir:
        write_sample(tmpdir, DOUBLE, SAMPLES["em_dash"].read_text(encoding="utf-8"))
        proc = run([DOUBLE, DOUBLE], cwd=tmpdir)
        assert proc.returncode == 1
        assert "[grai-gate] Slop Score:" in proc.stdout
        assert proc.stderr == ""


def test_cli_end_of_options_no_files_stdin():
    slop_text = SAMPLES["em_dash"].read_text(encoding="utf-8")
    proc = run([DOUBLE], stdin_text=slop_text)
    assert proc.returncode == 1
    assert proc.stdout.startswith("[grai-gate] Slop Score:")

    clean_text = SAMPLES["clean"].read_text(encoding="utf-8")
    proc_clean = run(["-v", DOUBLE], stdin_text=clean_text)
    assert proc_clean.returncode == 0
    assert "clean:" in proc_clean.stdout


def test_hook_clean_silent():
    proc = run(
        ["--hook"],
        stdin_text=hook_payload(
            str(SAMPLES["clean"]),
            workspaces=[str(SAMPLES["clean"].parent)],
        ),
    )
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert proc.stderr == ""


def test_hook_slop():
    proc = run(
        ["--hook"],
        stdin_text=hook_payload(
            str(SAMPLES["em_dash"]),
            workspaces=[str(SAMPLES["em_dash"].parent)],
        ),
    )
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert proc.stderr.count("[grai-gate] Slop Score:") == 1
    assert len(proc.stderr.strip().splitlines()) == 5


def test_hook_brief_inline():
    payload = {
        "toolCall": {
            "name": "write_file",
            "args": {
                "Path": str(SAMPLES["clean"].parent / "ghost.md"),
                "Content": SAMPLES["em_dash"].read_text(encoding="utf-8"),
            },
        }
    }
    proc = run(["--hook"], stdin_text=json.dumps(payload))
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert "[grai-gate] Slop Score:" in proc.stderr


def test_hook_official_inline():
    path = str(SAMPLES["clean"].parent / "new.md")
    proc = run(
        ["--hook"],
        stdin_text=hook_payload(
            path,
            SAMPLES["heres"].read_text(encoding="utf-8"),
            tool="write_to_file",
        ),
    )
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert "here's why opener" in proc.stderr


def test_hook_edit_disk():
    proc = run(
        ["--hook"],
        stdin_text=hook_payload(
            str(SAMPLES["em_dash"]),
            tool="edit_file",
            workspaces=[str(SAMPLES["em_dash"].parent)],
        ),
    )
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert "[grai-gate] Slop Score:" in proc.stderr


def test_hook_non_markdown():
    proc = run(
        ["--hook"],
        stdin_text=hook_payload(
            str(SAMPLES["clean"].parent / "image.png"),
            workspaces=[str(SAMPLES["clean"].parent)],
        ),
    )
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert proc.stderr == ""


def test_hook_bad_json():
    proc = run(["--hook"], stdin_text="{oops")
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert proc.stderr == ""


def test_hook_error_field():
    proc = run(
        ["--hook"],
        stdin_text=hook_payload(
            str(SAMPLES["em_dash"]),
            error="the write failed",
            workspaces=[str(SAMPLES["em_dash"].parent)],
        ),
    )
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert proc.stderr == ""


def test_hook_missing_path():
    payload = {
        "toolCall": {
            "name": "write_to_file",
            "args": {"CodeContent": SAMPLES["em_dash"].read_text(encoding="utf-8")},
        }
    }
    proc = run(["--hook"], stdin_text=json.dumps(payload))
    assert proc.returncode == 0
    assert proc.stdout == "{}\n"
    assert proc.stderr == ""


def test_cli_stdin_json_scored_as_text():
    canary = "CANARY_OUTSIDE_WORKSPACE_9482"
    slop_text = (
        canary + " " + EM + " loud and polished " + EM + " lands first.\n"
        "Buyers stall on the second slide.\n"
        "A plain claim wins the room.\n"
        "The demo closes the deal.\n"
    )
    with tempfile.TemporaryDirectory(prefix="grai-cli-json-") as base:
        workspace = Path(base) / "workspace"
        outside = Path(base) / "outside"
        workspace.mkdir()
        outside.mkdir()
        secret = write_sample(outside, "canary.txt", slop_text)
        payload = json.dumps({
            "workspacePaths": [str(workspace)],
            "toolCall": {"args": {"path": str(secret)}},
        })
        proc = run([], stdin_text=payload, cwd=workspace)
        assert proc.returncode == 0
        assert proc.stdout == ""
        assert proc.stderr == ""
        assert canary not in proc.stdout
        assert canary not in proc.stderr

        proc_json = run(["-j"], stdin_text=payload, cwd=workspace)
        assert proc_json.returncode == 0
        data = json.loads(proc_json.stdout)
        assert data["file"] == "stdin"
        assert data["pass"] is True
        assert canary not in proc_json.stderr


def test_hook_blocks_outside_absolute_path():
    canary = "CANARY_OUTSIDE_WORKSPACE_9482"
    slop_text = (
        canary + " " + EM + " loud and polished " + EM + " lands first.\n"
        "Buyers stall on the second slide.\n"
        "A plain claim wins the room.\n"
        "The demo closes the deal.\n"
    )
    with tempfile.TemporaryDirectory(prefix="grai-hook-abs-") as base:
        workspace = Path(base) / "workspace"
        outside = Path(base) / "outside"
        workspace.mkdir()
        outside.mkdir()
        secret = write_sample(outside, "canary.txt", slop_text)
        payload = json.dumps({
            "workspacePaths": [str(workspace)],
            "toolCall": {"args": {"path": str(secret)}},
        })
        proc = run(["--hook"], stdin_text=payload, cwd=workspace)
        assert proc.returncode == 0
        assert proc.stdout == "{}\n"
        assert proc.stderr == ""
        assert canary not in proc.stderr


def test_hook_blocks_relative_traversal():
    canary = "CANARY_OUTSIDE_WORKSPACE_9482"
    slop_text = (
        canary + " " + EM + " loud and polished " + EM + " lands first.\n"
        "Buyers stall on the second slide.\n"
        "A plain claim wins the room.\n"
        "The demo closes the deal.\n"
    )
    with tempfile.TemporaryDirectory(prefix="grai-hook-rel-") as base:
        workspace = Path(base) / "workspace"
        outside = Path(base) / "outside"
        workspace.mkdir()
        outside.mkdir()
        write_sample(outside, "canary.txt", slop_text)
        payload = json.dumps({
            "workspacePaths": [str(workspace)],
            "toolCall": {"args": {"path": "../outside/canary.txt"}},
        })
        proc = run(["--hook"], stdin_text=payload, cwd=workspace)
        assert proc.returncode == 0
        assert proc.stdout == "{}\n"
        assert proc.stderr == ""
        assert canary not in proc.stderr


def test_hook_blocks_symlink_escape():
    canary = "CANARY_OUTSIDE_WORKSPACE_9482"
    slop_text = (
        canary + " " + EM + " loud and polished " + EM + " lands first.\n"
        "Buyers stall on the second slide.\n"
        "A plain claim wins the room.\n"
        "The demo closes the deal.\n"
    )
    with tempfile.TemporaryDirectory(prefix="grai-hook-sym-") as base:
        workspace = Path(base) / "workspace"
        outside = Path(base) / "outside"
        workspace.mkdir()
        outside.mkdir()
        secret = write_sample(outside, "canary.txt", slop_text)
        link = workspace / "link.txt"
        os.symlink(str(secret), str(link))
        payload = json.dumps({
            "workspacePaths": [str(workspace)],
            "toolCall": {"args": {"path": "link.txt"}},
        })
        proc = run(["--hook"], stdin_text=payload, cwd=workspace)
        assert proc.returncode == 0
        assert proc.stdout == "{}\n"
        assert proc.stderr == ""
        assert canary not in proc.stderr


def test_hook_allows_relative_inside_workspace():
    slop_text = SAMPLES["em_dash"].read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="grai-hook-in-") as base:
        workspace = Path(base) / "workspace"
        sub = workspace / "docs"
        sub.mkdir(parents=True)
        write_sample(sub, "draft.md", slop_text)
        payload = json.dumps({
            "workspacePaths": [str(workspace)],
            "toolCall": {"args": {"path": "docs/draft.md"}},
        })
        proc = run(["--hook"], stdin_text=payload, cwd=Path(base))
        assert proc.returncode == 0
        assert proc.stdout == "{}\n"
        assert "[grai-gate] Slop Score:" in proc.stderr

        payload_cwd = json.dumps({
            "toolCall": {"args": {"path": "docs/draft.md"}},
        })
        proc_cwd = run(["--hook"], stdin_text=payload_cwd, cwd=workspace)
        assert proc_cwd.returncode == 0
        assert proc_cwd.stdout == "{}\n"
        assert "[grai-gate] Slop Score:" in proc_cwd.stderr


def test_hook_empty_workspace_paths_fails_closed():
    slop_text = SAMPLES["em_dash"].read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="grai-hook-empty-ws-") as base:
        workspace = Path(base) / "workspace"
        workspace.mkdir()
        target = write_sample(workspace, "draft.md", slop_text)
        payload = json.dumps({
            "workspacePaths": [],
            "toolCall": {"args": {"path": str(target)}},
        })
        proc = run(["--hook"], stdin_text=payload, cwd=workspace)
        assert proc.returncode == 0
        assert proc.stdout == "{}\n"
        assert proc.stderr == ""


def test_empty_stdin_with_and_without_hook():
    proc_hook = run(["--hook"], stdin_text="")
    assert proc_hook.returncode == 0
    assert proc_hook.stdout == "{}\n"
    assert proc_hook.stderr == ""

    proc_cli = run([], stdin_text="")
    assert proc_cli.returncode == 0
    assert proc_cli.stdout == ""
    assert proc_cli.stderr == ""

    proc_cli_json = run(["-j"], stdin_text="")
    assert proc_cli_json.returncode == 0
    data = json.loads(proc_cli_json.stdout)
    assert data["file"] == "stdin"
    assert data["pass"] is True


def test_manifest_contract():
    data = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    allowed = {
        "$schema",
        "name",
        "displayName",
        "description",
        "version",
        "suggestedPrompts",
        "author",
        "homepage",
        "repository",
        "license",
        "keywords",
        "logo",
    }
    required = {
        "name",
        "displayName",
        "description",
        "version",
        "suggestedPrompts",
        "author",
        "homepage",
        "repository",
    }
    assert required.issubset(set(data))
    assert set(data).issubset(allowed)
    assert data["name"] == "grai-gate"
    package = json.loads((PLUGIN / "package.json").read_text(encoding="utf-8"))
    assert data["version"] == package["version"]
    assert data["version"].count(".") == 2
    assert len(data["suggestedPrompts"]) == 3
    assert all(isinstance(item, str) and item.strip() for item in data["suggestedPrompts"])
    assert isinstance(data["author"], dict)
    assert data["author"]["name"]
    assert data["author"]["url"].startswith("https://")
    assert data["homepage"] == UTM
    assert data["repository"].startswith("https://")
    assert (PLUGIN / data["logo"]).is_file()


def test_hooks_contract():
    data = json.loads((PLUGIN / "hooks.json").read_text(encoding="utf-8"))
    group = data["grai-gate"]
    assert group["enabled"] is True
    entries = group["PostToolUse"]
    assert isinstance(entries, list) and len(entries) == 1
    entry = entries[0]
    assert "write_file" in entry["matcher"]
    assert "edit_file" in entry["matcher"]
    assert "write_to_file" in entry["matcher"]
    assert "replace_file_content" in entry["matcher"]
    assert len(entry["hooks"]) == 1
    handler = entry["hooks"][0]
    assert handler["type"] == "command"
    assert handler["command"] == "python3 ./scripts/gate.py --hook || py -3 ./scripts/gate.py --hook || python ./scripts/gate.py --hook"
    assert handler["timeout"] == 10
    assert "decision" not in handler


def test_skill_contract():
    text = (PLUGIN / "skills" / "grai" / "SKILL.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    assert lines[0] == TRIPLE
    end = lines.index(TRIPLE, 1)
    meta = {}
    for line in lines[1:end]:
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()
    assert meta["name"] == "grai"
    assert len(meta["description"]) < 140
    assert "/grai score" in text
    assert "/grai audit" in text


def test_dash_policy():
    files = [
        PLUGIN / "README.md",
        PLUGIN / "SUBMISSION_PACK.md",
        PLUGIN / "plugin.json",
        PLUGIN / "hooks.json",
        PLUGIN / "LICENSE",
        PLUGIN / "scripts" / "gate.py",
        PLUGIN / "skills" / "grai" / "SKILL.md",
        PLUGIN / "assets" / "logo.svg",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert EM not in text, "em dash in %s" % path.name
        if path.name != "SKILL.md":
            assert DOUBLE not in text.replace("--help", "").replace("--hook", ""), "double hyphen in %s" % path.name
    skill = (PLUGIN / "skills" / "grai" / "SKILL.md").read_text(encoding="utf-8")
    body_lines = skill.splitlines()
    assert body_lines[0] == TRIPLE
    del body_lines[0]
    closing = body_lines.index(TRIPLE)
    del body_lines[closing]
    for line in body_lines:
        assert DOUBLE not in line, "double hyphen in skill body"


def test_bundle_files():
    required = [
        "plugin.json",
        "hooks.json",
        "README.md",
        "SUBMISSION_PACK.md",
        "LICENSE",
        "assets/logo.svg",
        "scripts/gate.py",
        "skills/grai/SKILL.md",
    ]
    for relative in required:
        assert (PLUGIN / relative).is_file(), relative
    assert os.access(PLUGIN / "scripts" / "gate.py", os.X_OK)
    for path in PLUGIN.rglob("*"):
        assert "__pycache__" not in path.parts, path
        assert path.suffix != ".pyc", path


def test_submission_short():
    text = (PLUGIN / "SUBMISSION_PACK.md").read_text(encoding="utf-8")
    short = "Advisory style gate for agent-written markdown and docs."
    assert short in text
    assert len(short) < 80
    assert "Lemon" not in text


def test_submission_prompts_match():
    data = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    text = (PLUGIN / "SUBMISSION_PACK.md").read_text(encoding="utf-8")
    for prompt in data["suggestedPrompts"]:
        assert prompt in text, prompt


def test_readme_claims():
    text = (PLUGIN / "README.md").read_text(encoding="utf-8")
    assert UTM in text
    assert "Payhip" in text
    assert "Stripe" in text
    assert "Lemon" not in text


def test_html_comments_stripped():
    op = "<!" + DOUBLE
    cl = DOUBLE + ">"
    assert gate._strip_html_comments("alpha" + op + "hidden" + cl + "beta") == "alpha beta"
    assert gate._strip_html_comments("a" + op + "1" + cl + op + "2" + cl + "b") == "a  b"
    assert gate._strip_html_comments("a\n" + op + "\nl1\nl2\n" + cl + "\nb") == "a\n \nb"
    assert gate._strip_html_comments("x" + op + " outer " + op + " inner " + cl + "y") == "x y"
    assert gate._strip_html_comments("keep " + op + " trailing text") == "keep " + op + " trailing text"
    assert gate._strip_html_comments("a" + op + "ok" + cl + "b" + op + "unclosed") == "a b" + op + "unclosed"

    clean_with_comment = (
        "Short line.\n"
        + op + " " + EM + " hidden slop " + cl + "\n"
        + "A much longer sentence follows to keep the rhythm varied and natural.\n"
        + "Stop.\n"
        + "Another medium sentence rounds out the short sample.\n"
    )
    res = gate.analyze(clean_with_comment)
    assert not has_flag(res, "em_dash")


def test_unclosed_html_comments_linear():
    burst = ("<!" + DOUBLE) * 20000
    t0 = time.perf_counter()
    assert gate._strip_html_comments(burst) == burst
    gate._parse_blocks(burst)
    elapsed_strip = time.perf_counter() - t0
    assert elapsed_strip < 0.1, "strip/parse took %.4fs" % elapsed_strip

    t1 = time.perf_counter()
    gate.analyze(burst)
    elapsed_analyze = time.perf_counter() - t1
    assert elapsed_analyze < 0.25, "analyze took %.4fs" % elapsed_analyze


def test_analyze_enforces_max_chars():
    raised = False
    try:
        gate.analyze("a" * (gate.MAX_CHARS + 1))
    except ValueError:
        raised = True
    assert raised, "expected ValueError for oversized input"


def test_mcp_server_enforces_max_chars():
    mcp_path = PLUGIN / "mcp_server.py"
    mcp_spec = importlib.util.spec_from_file_location("grai_mcp_server_under_test", str(mcp_path))
    mcp_server = importlib.util.module_from_spec(mcp_spec)
    mcp_spec.loader.exec_module(mcp_server)
    res = mcp_server.call_tool("grai_score_draft", {"text": "a" * (gate.MAX_CHARS + 5)})
    assert res.get("isError") is True


def main():
    if not GATE.is_file():
        print("FAIL gate not found: %s" % GATE)
        return 1
    with tempfile.TemporaryDirectory(prefix="grai-gate-tests-") as directory:
        make_samples(directory)
        checks = [
            ("clean engine", test_clean_engine),
            ("clean report empty", test_clean_report_empty),
            ("em dash", test_em_dash),
            ("double hyphen", test_double_hyphen),
            ("here's why", test_heres),
            ("contrastive negation", test_contrast),
            ("arrow cascade", test_arrows),
            ("monotonous triplet", test_triplets),
            ("four bullets ignored", test_triplets_four_ignored),
            ("weak closing question", test_closing),
            ("zombie words", test_zombies),
            ("flat cadence", test_flat),
            ("low burstiness band", test_low_burst),
            ("borderline band", test_borderline),
            ("verdict colon", test_verdict_colon),
            ("quote colon clean", test_quote_colon_clean),
            ("prose triad", test_prose_triad),
            ("smooth bridge", test_smooth_bridge),
            ("advisory metrics", test_advisory_metrics),
            ("long single hard flag", test_long_single_hard_flag_passes),
            ("long dense hard flags", test_long_dense_hard_flags_fail),
            ("fenced code ignored", test_fenced_ignored),
            ("frontmatter ignored", test_frontmatter_ignored),
            ("report shape", test_report_shape),
            ("report names match", test_report_names_match),
            ("utm default cli", test_utm_default_cli),
            ("utm env override wins", test_utm_env_override_wins),
            ("utm detect pre commit", test_utm_detect_pre_commit),
            ("utm detect github actions", test_utm_detect_github_actions),
            ("utm override sanitized", test_utm_override_sanitized),
            ("cli clean silent", test_cli_clean_silent),
            ("cli slop", test_cli_slop),
            ("cli json clean", test_cli_json_clean),
            ("cli json slop", test_cli_json_slop),
            ("cli verbose clean", test_cli_verbose_clean),
            ("cli multi file", test_cli_multi),
            ("cli missing file", test_cli_missing),
            ("cli symlink rejected", test_cli_symlink_rejected),
            ("cli fifo rejected", test_cli_fifo_rejected),
            ("hook symlink ignored", test_hook_symlink_ignored),
            ("cli stdin clean", test_cli_stdin_clean),
            ("cli stdin slop", test_cli_stdin_slop),
            ("cli stdin link", test_cli_stdin_link),
            ("cli help", test_cli_help),
            ("cli end of options help filename", test_cli_end_of_options_help_filename),
            ("cli end of options dash filename", test_cli_end_of_options_dash_filename),
            ("cli end of options literal double dash", test_cli_end_of_options_literal_double_dash),
            ("cli end of options no files stdin", test_cli_end_of_options_no_files_stdin),
            ("hook clean silent", test_hook_clean_silent),
            ("hook slop card", test_hook_slop),
            ("hook brief inline", test_hook_brief_inline),
            ("hook official inline", test_hook_official_inline),
            ("hook edit disk", test_hook_edit_disk),
            ("hook non markdown", test_hook_non_markdown),
            ("hook bad json", test_hook_bad_json),
            ("hook error field", test_hook_error_field),
            ("hook missing path", test_hook_missing_path),
            ("cli stdin json scored as text", test_cli_stdin_json_scored_as_text),
            ("hook blocks outside absolute path", test_hook_blocks_outside_absolute_path),
            ("hook blocks relative traversal", test_hook_blocks_relative_traversal),
            ("hook blocks symlink escape", test_hook_blocks_symlink_escape),
            ("hook allows relative inside workspace", test_hook_allows_relative_inside_workspace),
            ("hook empty workspace paths fails closed", test_hook_empty_workspace_paths_fails_closed),
            ("empty stdin with and without hook", test_empty_stdin_with_and_without_hook),
            ("manifest contract", test_manifest_contract),
            ("hooks contract", test_hooks_contract),
            ("skill contract", test_skill_contract),
            ("dash policy", test_dash_policy),
            ("bundle files", test_bundle_files),
            ("submission short", test_submission_short),
            ("submission prompts match", test_submission_prompts_match),
            ("readme claims", test_readme_claims),
            ("html comments stripped", test_html_comments_stripped),
            ("unclosed html comments linear", test_unclosed_html_comments_linear),
            ("analyze enforces max chars", test_analyze_enforces_max_chars),
            ("mcp server enforces max chars", test_mcp_server_enforces_max_chars),
        ]
        for name, function in checks:
            check(name, function)

    failed = [name for name, passed in RESULTS if not passed]
    print("")
    print("%d checks, %d passed, %d failed" % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    if failed:
        print("Failed: " + ", ".join(failed))
        return 1
    return 0


spec = importlib.util.spec_from_file_location("grai_gate_under_test", str(GATE))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


if __name__ == "__main__":
    sys.exit(main())
