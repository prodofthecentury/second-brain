# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q016-speed-spike-15runs
- Author bot: Antigravity (laptop queue worker)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search L-0058` -> L-0058 (PR #41; `do_not_retry_unless` respected because Q-016 does not retry `(max-min)/min <= 0.20`, does not edit `scripts/speed_benchmark.py`, and does not treat median, p90, or the spike rule as an Overseer-approved replacement gate; independent of Q-010, Q-011, Q-012, Q-015 with zero data reuse or pooling); dead-ends checked: DE-17.

## 1. Hypothesis (one sentence)
Across 15 fresh clean detached `origin/master` `<tmp>` runs of `python scripts/speed_benchmark.py` (within the 60-minute cap), recording median, nearest-rank `p90`, `(max-min)/min` spread, and `> 1.20 * median` spike count (`>= 2` = real spike, `1` = single outlier) characterizes whether spikes on `cache_hit_ms`, `enqueue_ms`, `claim_ms`, and `cache_fill_and_read_ms` recur (`>= 2` runs) or remain single outliers without altering or resolving `L-0058`.

## 2. Gates (fixed now, copied verbatim from Q-016; cannot be changed after any run)
Write and commit the hypothesis card (buildlog/templates/hypothesis-card.md, as AGENTS.md requires) before any run. The card must copy, verbatim from this task, everything in this paragraph before any run, and none of it may be changed after a run. Do not choose or alter any key, rank or threshold. Target n is 15. If wall-clock from the ISO start of run 1 reaches 60 minutes, finish the run already started and do not start another. Let n be the number of completed runs that printed one JSON object and exited 0. If n < 11, the task is INCONCLUSIVE and the statistics below are not reported as a result. For each of `cache_hit_ms`, `enqueue_ms` and `claim_ms`, and also for `cache_fill_and_read_ms`, sort the n values ascending and number them v1..vn. Median is v[(n+1)/2] when n is odd, and (v[n/2] + v[n/2+1]) / 2 when n is even (1-based indexes). p90 is v[rank] where rank = ceil(0.90 * n) (nearest-rank, 1-based). For the target n of 15 those are the 8th value and the 14th value. Spread is (max - min) / min when min > 0, else spread is undefined. A run is a spike on a key when its value is greater than 1.20 times that key's median. The spike counts as real on that key only when at least 2 runs are spikes; exactly one spike run is a single outlier and does not count as real. Spread is reported and is not a gate. `uncached_double_embed_ms` is recorded and is not classified. Invariant: `texts` is 200, `uncached_vectors` is 400, `jobs_enqueued` is 50 and `jobs_claimed` is 50 in every run; any deviation is a red gate recorded in STATUS and the PR, never a reason to drop the run. Exclusion rule, stated in the card before any run: no run may be excluded or replaced. If a run exits non-zero, prints anything other than the expected JSON object, or its worktree cannot be created clean, stop, write STATUS BLOCKED naming the run number, and report the runs so far as INCONCLUSIVE.

- Exact command: `python scripts/speed_benchmark.py` (no extra arguments, no vault copy, `BRAIN_VAULT_DIR` unset, fresh clean detached `<tmp>` worktree per run).
- Dataset hash: `NONE` (synthetic TemporaryDirectory SQLite benchmark; `sha256sum`/`certutil`/`Get-FileHash`/`python -c` not on allowlist).
- Sample-size note: target `n = 15` (`8th` sorted value = median, `14th` sorted value = `p90`); `0` spikes in `15` runs only bounds per-run spike frequency below `~3/15 = 20%` at 95% confidence. Neither real nor non-real spike classification resolves `L-0058`.

## 3. Smallest change that tests it
Commit this card (`buildlog/cards/H-20261203-q016-speed-spike-15runs.md`), then `buildlog/measurements/speed-benchmark-2026-12-03-q016-run{1..15}.txt` and `buildlog/measurements/speed-benchmark-2026-12-03-q016-summary.txt`, plus ledger entry and `buildlog/QUEUE.md` mark. Zero source code edits.

## 4. How it could fool us
Using an interpolation percentile instead of nearest-rank `ceil(0.90 * n)` (`v14` at `n = 15`), dropping an outlier run, or claiming a non-real spike resolves `L-0058` (all prevented by the verbatim pre-registered rules above).

## 5. Kill condition
Zero exclusions or replacements; `n < 11` reports `INCONCLUSIVE` without summary statistics; any non-zero exit, invalid JSON, or dirty worktree halts immediately with `STATUS BLOCKED` and `INCONCLUSIVE`. At most 2 fix rounds for wrapper setup errors before logging `FAILED`.
