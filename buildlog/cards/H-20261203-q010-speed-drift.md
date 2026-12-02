# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q010-speed-drift
- Author bot: Antigravity (queue worker, Q-010)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search speed_benchmark` -> L-0031, L-0032, L-0052, L-0056, L-0058 (`do_not_retry_unless` addressed because `Q-010` was explicitly merged to `origin/master:buildlog/QUEUE.md` as an independent 20-run back-to-back sequence pre-registering median-based `DRIFT <= 0.10` alongside `SPREAD <= 0.20`). Dead-ends checked: DE-14, DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
Over 20 back-to-back runs of `python scripts/speed_benchmark.py` (each in its own fresh clean detached `origin/master` worktree `<tmp>`), both `DRIFT = |median(runs 11-20) - median(runs 1-10)| / median(runs 1-10) <= 0.10` and `SPREAD = (max - min) / min <= 0.20` hold on all four SQLite benchmark keys (`cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, `claim_ms`).

## 2. Gates (copied verbatim from QUEUE.md Q-010 before any run; cannot be changed after code starts)
Write and commit the hypothesis card (buildlog/templates/hypothesis-card.md, as AGENTS.md requires) before any run. The card must copy, verbatim from this task, everything in this paragraph before any run, and none of it may be changed after a run. Do not choose or alter any key or threshold. Pre-registered keys: the JSON keys `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, and `claim_ms` (the same four keys as Q-006's card and Q-008). Pre-registered thresholds, each evaluated separately on each of those four keys: DRIFT = |median(runs 11-20) - median(runs 1-10)| / median(runs 1-10) is at or under 0.10; SPREAD = (max-min)/min over all 20 runs is at or under 0.20 (Q-006's threshold). The 0.10 drift figure is on the scale of the 3-run spreads of Q-004's committed run files on master (4.7% to 10.7% on those four keys). "Supported" means both DRIFT and SPREAD hold on all four keys. `uncached_double_embed_ms` is recorded but NOT gated (Q-004's three committed runs varied from 2.174 to 6.242 ms, a spread of about 187%, at values too small to gate). Invariant: `texts` is 200, `uncached_vectors` is 400, `jobs_enqueued` is 50 and `jobs_claimed` is 50 in every run; any deviation is a red gate recorded in STATUS and the PR, never a reason to drop the run. Exclusion rule, stated in the card before any run: no run may be excluded or replaced. If a run exits non-zero, prints anything other than the expected JSON object, or its worktree cannot be created clean, stop, write STATUS BLOCKED naming the run number, and report the runs so far as INCONCLUSIVE.

- Measure: `python scripts/speed_benchmark.py` (`20` back-to-back runs in fresh clean detached `origin/master` worktrees `<tmp>`, zero extra arguments, `dataset_hash: NONE`).
- Sample-size note (`H5`): `n=20` single-session runs (`10` early vs `10` late); `0` gate failures on `20` runs only bounds per-run failure to `~3/20` (`~15%`) at 95% confidence.

## 3. Smallest change that tests it
Add this card, twenty provenance+stdout files `buildlog/measurements/speed-benchmark-2026-12-03-q010-run{1..20}.txt` (referring to worktree only as `<tmp>`, no absolute paths or usernames), one ledger entry + `LEDGER.md`, and mark `Q-010 DONE <PR>` in `buildlog/QUEUE.md` (zero code or allowlist edits).

## 4. How it could fool us
- Pausing between runs and masking thermal/order drift (prevented by starting each run immediately after writing the previous run's file).
- Pooling data from prior queue tasks or running unlisted host commands (forbidden by `Q-010`).

## 5. Kill condition
Non-zero exit, unexpected stdout, or unclean worktree -> stop at once, write `STATUS BLOCKED` naming the run number, and report runs so far as `INCONCLUSIVE`.
