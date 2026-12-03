# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q011-speed-coldwarm
- Author bot: Antigravity (queue worker, Q-011)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search speed_benchmark` -> L-0031, L-0032, L-0052, L-0056, L-0058 (`do_not_retry_unless` addressed because `Q-011` was explicitly merged to `origin/master:buildlog/QUEUE.md` pre-registering a median-based `COLD <= 0.10` comparison across `5` fresh worktrees x `5` consecutive runs, without gating raw `(max-min)/min` spread). Dead-ends checked: DE-14, DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
Across `5` fresh clean detached `origin/master` worktrees `<tmp>` x `5` consecutive runs of `python scripts/speed_benchmark.py` (`25` runs total), `COLD = |median(the 5 position-1 runs) - median(the 20 position-2-to-5 runs)| / median(the 20 position-2-to-5 runs)` stays `<= 0.10` (`10%`) on `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, and `claim_ms`.

## 2. Gates (copied verbatim from QUEUE.md Q-011 before any run; cannot be changed after code starts)
Write and commit the hypothesis card (buildlog/templates/hypothesis-card.md, as AGENTS.md requires) before any run. The card must copy, verbatim from this task, everything in this paragraph before any run, and none of it may be changed after a run. Do not choose or alter any key or threshold. Pre-registered keys: the JSON keys `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, and `claim_ms` (the same four keys as Q-006's card and Q-008). Pre-registered threshold, evaluated separately on each of those four keys: COLD = |median(the 5 position-1 runs) - median(the 20 position-2-to-5 runs)| / median(the 20 position-2-to-5 runs) is at or under 0.10. The 0.10 figure is on the scale of the 3-run spreads of Q-004's committed run files on master (4.7% to 10.7% on those four keys). "Supported" means COLD holds on all four keys, i.e. no cold-start penalty beyond 10%. The (max-min)/min spread over the 20 warm runs is reported for each key but is not gated. `uncached_double_embed_ms` is recorded but NOT gated (Q-004's three committed runs varied from 2.174 to 6.242 ms, a spread of about 187%, at values too small to gate). Invariant: `texts` is 200, `uncached_vectors` is 400, `jobs_enqueued` is 50 and `jobs_claimed` is 50 in every run; any deviation is a red gate recorded in STATUS and the PR, never a reason to drop the run. Exclusion rule, stated in the card before any run: no run may be excluded or replaced. If a run exits non-zero, prints anything other than the expected JSON object, or its worktree cannot be created clean, stop, write STATUS BLOCKED naming the run number, and report the runs so far as INCONCLUSIVE.

- Measure: `python scripts/speed_benchmark.py` (`5` worktrees x `5` consecutive runs = `25` runs inside `<tmp>`, zero extra arguments, `dataset_hash: NONE`).
- Sample-size note (`H5`): `n=5` cold runs vs `n=20` warm runs (`3/5` = `~60%` upper bound on per-worktree cold anomalies at 95% confidence).

## 3. Smallest change that tests it
Add this card, twenty-five provenance+stdout files `buildlog/measurements/speed-benchmark-2026-12-03-q011-w{1..5}-pos{1..5}.txt` (recording worktree number `1-5`, position `1-5`, SHORT sha, ISO start/end, `<tmp>` only), one ledger entry + `LEDGER.md`, and mark `Q-011 DONE <PR>` in `buildlog/QUEUE.md` (zero code or allowlist edits).

## 4. How it could fool us
- Running position 1 after another command inside `<tmp>`, spoiling cold state (prevented by running `python scripts/speed_benchmark.py` immediately as the first command inside each fresh detached worktree).
- Pooling data from prior tasks or running unlisted host commands (forbidden by `Q-011`).

## 5. Kill condition
Non-zero exit, unexpected stdout, or unclean worktree -> stop at once, write `STATUS BLOCKED` naming the run number, and report runs so far as `INCONCLUSIVE`.
