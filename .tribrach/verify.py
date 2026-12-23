"""Compare two pinned Strata revisions with one generated scenario set."""
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import tomllib

project = Path(".tribrach").resolve()
config = tomllib.loads((project / "tribrach.toml").read_text())
out = Path("evidence").resolve()
out.mkdir(exist_ok=True)
lean = ["lean", "+leanprover/lean4:v4.36.0", "--run", project / "specs/Repair.lean"]
cases = out / "scenarios.json"
with cases.open("w") as f:
    sp.run([*lean, "generate"], stdout=f, check=True)
print(cases.read_text(), flush=True)
changed = sp.check_output(["git", "diff", "--name-only", config["before"], config["after"]], text=True)
if changed.strip() != "terminal/strata_control/qwen4_mtp_repair.py":
    raise SystemExit("Expected only the repair module to change")
summary = ["## Qwen4 repair warning comparison", "", "| Revision | Native suite | Lean failures |", "|---|---|---|"]
observations = []
for label in ("before", "after"):
    sha = config[label]
    red = label == "before"
    trace = out / f"{label}.json"
    with tempfile.TemporaryDirectory() as tmp:
        with sp.Popen(["git", "archive", sha, "terminal"], stdout=sp.PIPE) as archive:
            sp.run(["tar", "-x", "-C", tmp], stdin=archive.stdout, check=True)
            if archive.wait():
                raise SystemExit("git archive failed")
        cwd = Path(tmp) / "terminal"
        native = sp.run(["python3", "-B", "-m", "unittest", "-v", "tools.test_qwen4_mtp_repair_load"],
                        cwd=cwd, stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        (out / f"{label}.log").write_text(native.stdout)
        print(label, sha, native.stdout, flush=True)
        with trace.open("w") as f:
            sp.run(["python3", "-B", project / "instruments/repair.py", cases], cwd=cwd, stdout=f, check=True)
    observations.append([(t["attempts"], t["argv"]) for t in json.loads(trace.read_text())])
    result = sp.run([*lean, trace], text=True, stdout=sp.PIPE)
    print(result.stdout, flush=True)
    (out / f"{label}.results").write_text(result.stdout)
    if native.returncode != int(red) or "Ran 15 tests" not in native.stdout or (
            "FAILED (failures=2)" if red else "OK") not in native.stdout.splitlines() or (
            red and native.stdout.count("AssertionError: 'starts without it' unexpectedly found") != 2):
        raise SystemExit("Unexpected native result")
    expected = ["FAIL repair.diagnostic error complete=true",
                "FAIL repair.diagnostic exhausted complete=true"] if red else []
    lines = result.stdout.splitlines()
    if result.returncode != (2 if red else 0) or len(lines) != 10 or [
            line for line in lines if not line.startswith("PASS ")] != expected:
        raise SystemExit("Unexpected contract result")
    summary.append(f"| {label} `{sha[:10]}` | {native.stdout.strip().splitlines()[-1]} | {len(expected)}/10 |")
if observations[0] != observations[1]:
    raise SystemExit("Engine arguments or retry counts changed")
summary.extend(["", "Five generated cases. Engine arguments and retry counts unchanged. Simulated hardware only."])
with open(os.getenv("GITHUB_STEP_SUMMARY", out / "summary.md"), "a") as f:
    f.write("\n".join(summary) + "\n")
