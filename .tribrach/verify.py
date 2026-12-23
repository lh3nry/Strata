"""Replay the pinned PR 1 comparison. Run from the verification checkout root."""
import os
from pathlib import Path
import subprocess as sp
import tempfile
import tomllib

project = Path(".tribrach").resolve()
config = tomllib.loads((project / "tribrach.toml").read_text())
out = Path("evidence").resolve()
out.mkdir(exist_ok=True)
test = "tests.terminal.test_qwen4_launch.Sidecars.test_main_runtime_recovery_respects_explicit_off"
changed = sp.check_output(["git", "diff", "--name-only", config["before"], config["after"]], text=True)
if changed.strip() != "terminal/strata_cli/launch/runner.py":
    raise SystemExit("Expected a launcher-only change between test and fix commits")
summary = ["## Qwen4 explicit Off · simulated HIP", "", "| Revision | Native test | Lean verdicts |", "|---|---|---|"]
for label in ("before", "after"):
    sha = config[label]
    with tempfile.TemporaryDirectory() as tmp:
        with sp.Popen(["git", "archive", sha, "terminal"], stdout=sp.PIPE) as archive:
            sp.run(["tar", "-x", "-C", tmp], stdin=archive.stdout, check=True)
            if archive.wait():
                raise SystemExit("git archive failed")
        cwd = Path(tmp) / "terminal"
        native = sp.run(["python3", "-B", "-m", "unittest", "-v", test], cwd=cwd,
                        stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        (out / f"{label}.log").write_text(native.stdout)
        print(label, sha, native.stdout, flush=True)
        trace = out / f"{label}.json"
        with trace.open("w") as f:
            sp.run(["python3", "-B", project / "instruments/drafting.py"], cwd=cwd, stdout=f, check=True)
        lean = sp.run(["lean", "+leanprover/lean4:v4.36.0", "--run", project / "specs/DraftingIntent.lean",
                       trace], stdout=sp.PIPE, text=True)
        print(lean.stdout, flush=True)
        (out / f"{label}.results").write_text(lean.stdout)
        red = label == "before"
        verdict = "FAIL" if red else "PASS"
        if native.returncode != int(red) or (red and native.stdout.count("AssertionError: '--mtp' unexpectedly found") != 2) or (
                "FAILED (failures=2)" if red else "OK") not in native.stdout.splitlines():
            raise SystemExit("Unexpected native result")
        if lean.returncode != (2 if red else 0) or lean.stdout.splitlines() != [
                "PASS hip.recover recover", f"{verdict} hip.off draftingOff",
                f"{verdict} hip.off mtpOff", "PASS hip.recover resume"]:
            raise SystemExit("Unexpected contract result")
        summary.append(f"| {label} `{sha[:10]}` | {verdict} | " + "<br>".join(lean.stdout.splitlines()) + " |")
summary.extend(["", "Expected failures reproduced before the fix. No GPU or model inference."])
with open(os.getenv("GITHUB_STEP_SUMMARY", out / "summary.md"), "a") as f:
    f.write("\n".join(summary) + "\n")
