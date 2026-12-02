# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q004-speed-benchmark
- Author bot: Antigravity (queue worker, Q-004)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search Q-004` and `search speed_benchmark` -> L-0031, L-0032 (Overseer confirmed `speed_benchmark.py` prints numeric JSON to stdout and writes only inside `TemporaryDirectory`). Dead-ends checked: DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
If we run `python scripts/speed_benchmark.py` with no extra arguments 3 times inside a clean detached checkout of `origin/master` on the Windows laptop, then the local SQLite embedding-cache (`200` items) and job-queue (`50` jobs) baseline timings are captured without touching any vault or widening `loop-allowlist.txt`.

## 2. Gates (fixed now, copied from QUEUE.md Q-004 and loop-allowlist.txt; cannot be changed after code starts)
- Hard gates:
  - Detached clean checkout (`R4`): run only inside `git worktree add --detach <tmp> origin/master` after verifying clean worktree status, then `git worktree remove <tmp>`; refuse if not clean.
  - Exact command (`R4`): `python scripts/speed_benchmark.py` with zero extra arguments; capture stdout JSON verbatim to `buildlog/measurements/speed-benchmark-2026-12-03-run{1,2,3}.txt`; do not edit `buildlog/loop-allowlist.txt`.
  - Per-run telemetry (`Q-004` / `OQ-18`): push a `STATUS.md` update for each of the 3 runs recording AC power status (on/off), active background app process names, and run output metrics/hash; mark ledger entry `INCONCLUSIVE` / `UNVERIFIED` until a second reader matches `STATUS.md` to committed files.
  - Safety (`R2`, `R6`, `R7`): `buildlog/HALT` absent before every step; zero secrets, tokens, or vault paths in `STATUS.md` or commits; push only to `antigravity/*`.
- Measure: `python scripts/speed_benchmark.py` inside detached `origin/master` (`ef54a666571d...`); synthetic internal workload (`200` strings, `50` queued jobs, `dataset_hash: NONE`).
- Sample-size note (`H5`): `n=3` runs (`200` synthetic strings and `50` jobs per run) only measure single-session local SQLite timing spread on this laptop (3 runs on one machine are not enough to call the timings steady); `3` runs cannot bound rare tail spikes (`3/3` rule) and remain `UNVERIFIED` until `OQ-18` second-reader verification.

## 3. Smallest change that tests it
Add this card, three stdout files `buildlog/measurements/speed-benchmark-2026-12-03-run{1,2,3}.txt`, one ledger entry + rendered `LEDGER.md`, and mark `Q-004 DONE <PR>` in `buildlog/QUEUE.md` (<120 lines total, zero code edits).

## 4. How it could fool us
- Running from the working tree instead of a clean detached `origin/master` worktree (`R4` prevents this).
- Battery power-saving mode or background CPU/disk load inflating SQLite commit latency on one run (mitigated by recording AC power state and active background apps per run in `STATUS.md`).

## 5. Kill condition
After 2 fix rounds that fail a gate, or if the detached `origin/master` worktree is not clean, stop and log FAILED/BLOCKED.
