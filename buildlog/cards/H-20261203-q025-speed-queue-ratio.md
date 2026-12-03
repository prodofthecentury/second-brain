# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q025-speed-queue-ratio
- Author bot: Antigravity (laptop queue worker)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search enqueue_ms` -> L-0052, L-0056, L-0058, L-0059, L-0060, L-0061, L-0063, L-0064 (independent of Q-025; no data reused or pooled); dead-ends checked: DE-17.

## 1. Hypothesis (one sentence)
Across 20 fresh clean detached `origin/master` `<tmp>` runs of `python scripts/speed_benchmark.py` (when pre-flight passes), the median `claim_ms` to median `enqueue_ms` ratio stays within one shared queue-cost band (`0.90` through `1.10` inclusive).

## 2. Gates (fixed now, copied verbatim from Q-025; cannot be changed after a run)
Stop rule: If the pre-flight does not pass, write STATUS BLOCKED not-run, do zero runs, and do not mark the task FAILED. Do not retry the pre-flight on the global interpreter. If wall-clock from the ISO start of run 1 reaches 50 minutes, finish the run already started and do not start another. If a run exits non-zero, prints anything other than one JSON object, or its worktree cannot be created clean, stop, write STATUS BLOCKED naming the run number, keep that run's file, and report the runs so far as INCONCLUSIVE.

No-replace rule: No run may be excluded or replaced. Failures are kept. Do not drop a failed run and start again. Do not change PATH and replace the sequence.

## 3. Smallest change that tests it
Commit this card (`buildlog/cards/H-20261203-q025-speed-queue-ratio.md`) before pre-flight, then (if pre-flight passes) `buildlog/measurements/speed-benchmark-2026-12-03-q025-run{1..20}.txt` and `buildlog/measurements/speed-benchmark-2026-12-03-q025-summary.txt` (or zero runs and `STATUS BLOCKED` `not-run` if pre-flight blocks), plus ledger entry. Zero source code edits.

## 4. How it could fool us
Running without allowlisted `.venv` PATH-pin prose for `python scripts/speed_benchmark.py`, falling back to global `python`, or pooling prior queue runs.
