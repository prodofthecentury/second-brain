# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q026-speed-fill-adjacency
- Author bot: Antigravity (laptop queue worker)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search cache_fill_and_read_ms` -> L-0052, L-0056, L-0058, L-0059, L-0060, L-0061, L-0063, L-0064 (independent of Q-026; no data reused or pooled); dead-ends checked: DE-17.

## 1. Hypothesis (one sentence)
Across 24 fresh clean detached `origin/master` `<tmp>` runs of `python scripts/speed_benchmark.py` (when pre-flight passes), adjacent above-median `cache_fill_and_read_ms` runs show no strong clumping (`excess_num < 72`, which at `n=24` detects only strong clumping and does not prove adjacent runs are independent draws).

## 2. Gates (fixed now, copied verbatim from Q-026; cannot be changed after a run)
Stop rule: If the pre-flight does not pass, write STATUS BLOCKED not-run, do zero runs, and do not mark the task FAILED. Do not retry the pre-flight on the global interpreter. If wall-clock from the ISO start of run 1 reaches 55 minutes, finish the run already started and do not start another. If a run exits non-zero, prints anything other than one JSON object, or its worktree cannot be created clean, stop, write STATUS BLOCKED naming the run number, keep that run's file, and report the runs so far as INCONCLUSIVE.

No-replace rule: No run may be excluded or replaced. Failures are kept. Do not drop a failed run and start again. Do not change PATH and replace the sequence.

## 3. Smallest change that tests it
Commit this card (`buildlog/cards/H-20261203-q026-speed-fill-adjacency.md`) before pre-flight, then (if pre-flight passes) `buildlog/measurements/speed-benchmark-2026-12-03-q026-run{1..24}.txt` and `buildlog/measurements/speed-benchmark-2026-12-03-q026-summary.txt` (or zero runs and `STATUS BLOCKED` `not-run` if pre-flight blocks), plus ledger entry. Zero source code edits.

## 4. How it could fool us
Running without allowlisted `.venv` PATH-pin prose for `python scripts/speed_benchmark.py`, falling back to global `python`, over-interpreting `n=24` power as independence, or pooling prior queue runs.
