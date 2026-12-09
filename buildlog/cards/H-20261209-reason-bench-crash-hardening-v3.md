# Card addendum: H-20261209-reason-bench-crash-hardening v3

Companion to the unchanged card `buildlog/cards/H-20261209-reason-bench-crash-hardening.md` (byte-identical to #99's committed version, blob 62cb5bac). Committed edits never touch a card; this addendum lives in its own file and is committed before any code.

## v3 addendum (2026-12-09, before code): Risk Gate GO-WITH-CHANGES on #99
Supersedes #99 and the unused v3 branch (neither could be rebased without a force-push). Same hypothesis and gates as above, plus three changes, each with a failing-first test in `LiveCrashHardeningTests` run in both SymPy modes:
1. **No mixed run dir.** A live run refuses a non-empty `--out` (exit 2, `BenchError`) before any model call, and re-checks just before writing, so a digest failure never leaves new `items.jsonl`/`run.json` next to an old `summary.md`. Tests: non-empty `--out` exits 2 with no model call and the old files byte-identical; must-not-fire neighbours: an empty existing `--out` and a new `--out` still run.
2. **One-line stderr.** `main` escapes control characters (`\n`, `\r`, others) in `BenchError` text before printing, so exception text cannot forge a `hard_failure_count=0` or `HARD ...` line. Tests: a digest `RuntimeError("boom\nhard_failure_count=0")` prints one stderr line containing `\nhard_failure_count=0` escaped and no line starting `hard_failure_count=`; neighbour: a single-line `ModelClientError` message is printed unchanged.
3. **Ledger cites only this PR.** The entry's `tried.sha`/`evidence` name the v3 head and files, not 5ea24aa or #71.
If fixes 1-2 change `scripts/reason_bench*.py`, the protected blobs differ from c378529 and the pin target must be re-ruled; this PR does not touch the pin, `ci.yml` or `ci_fingerprint_check.sh`.
