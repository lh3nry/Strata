# PR 2 · Qwen4 repair diagnostics

The original investigation already observed a contradictory warning after two unsuccessful setup passes. This is a retrospective specification of that finding. The Lean contract generated the test matrix before the probe and native test were written. It also exposed the same contradiction on a setup exception.

[Issue #10362](https://github.com/Niko1221/Strata/issues/10362) motivates the recovery control. A failed setup cannot establish whether serve will find a usable runtime. Warn once on failure and avoid a definite prediction of plain startup. The text check targets the known English wording and cannot detect arbitrary paraphrases.

Repair.lean generates two setup failure paths crossed with complete and incomplete local runtimes, plus a successful setup control. The Python instrument uses Strata's Compact fixture, simulated CUDA sm_86 and 24 GiB. It observes repair_qwen4_mtp and extra_args. No GPU, download or model execution is involved. The comparison also checks that every normalized argument list and attempt count stays unchanged.

Run python3 .tribrach/verify.py from the verification branch with both pinned commits present. Use Python 3.12 and the workflow dependencies. Build Tribrach.Cards at the configured revision with Lake and export LEAN_PATH pointing to that checkout's .lake/build/lib/lean. The workflow publishes evidence/ on GitHub Actions. A green comparison requires the exact baseline failures and a clean candidate.
