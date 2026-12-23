# Qwen4 explicit Off · PR 1 comparison

This fork-only experiment compares two fixed revisions in tribrach.toml. The first adds the native regression test. The second changes only the launcher. The same project-local Tribrach Cards rules and instrument run against both. The workflow passes only when both original Off failures reproduce, the repair passes and the recovery controls stay green. This is a historical comparison, not a gate for arbitrary future changes.

The simulated HIP fixture exercises configuration derivation and engine argument construction. It cannot verify GPU execution or inference performance. See scenarios/drafting.json for launch choices and specs/DraftingIntent.lean for expected behavior. The Lean theorem concerns predicate exclusivity only.

To replay from this branch with Python 3.12, install the Python dependencies in the workflow. Build the configured Tribrach revision with lake build Tribrach.Cards in its checkout. Export LEAN_PATH pointing to that checkout's .lake/build/lib/lean and run python3 .tribrach/verify.py from the Strata root. The runner requires both commits locally and writes traces, native logs and verdicts under evidence/.
