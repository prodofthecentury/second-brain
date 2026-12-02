# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q012-speed-repro
- Author bot: Antigravity (queue worker, Q-012)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search speed_benchmark` -> L-0031, L-0032, L-0052, L-0056, L-0058 (`do_not_retry_unless` addressed because `Q-012` was explicitly merged to `origin/master:buildlog/QUEUE.md` pre-registering median-based cross-session reproduction `REPRO <= 0.20` against Q-004's three committed run files). Dead-ends checked: DE-14, DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
Across `20` fresh clean detached `origin/master` `<tmp>` runs of `python scripts/speed_benchmark.py`, `REPRO = |median(your 20 runs) - reference median| / reference median` stays `<= 0.20` (`20%`) on `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, and `claim_ms` relative to Q-004's three committed run medians (`2047.648`, `238.944`, `394.443`, `388.9`).

## 2. Gates (copied verbatim from QUEUE.md Q-012 before any run; cannot be changed after code starts)
Write and commit the hypothesis card (buildlog/templates/hypothesis-card.md, as AGENTS.md requires) before any run. The card must copy, verbatim from this task, everything in this paragraph before any run, and none of it may be changed after a run. Do not choose or alter any key or threshold. Pre-registered keys: the JSON keys `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, and `claim_ms` (the same four keys as Q-006's card and Q-008). Pre-registered reference values, the medians of the three Q-004 files as computed by the task author (cache_fill_and_read_ms 2047.648, cache_hit_ms 238.944, enqueue_ms 394.443, claim_ms 388.9); before any run, recompute them from the three files and, if any differs from these figures, stop with STATUS BLOCKED and do not run. Pre-registered threshold, evaluated separately on each key: REPRO = |median(your 20 runs) - reference median| / reference median is at or under 0.20 (Q-006's threshold). "Supported" means REPRO holds on all four keys. The min and max of your 20 runs against the min and max of the three Q-004 runs are reported but not gated. Q-004's session conditions (AC power, background apps) appear only in its STATUS lines, which are claims, not in its run files; state in the PR that these conditions cannot be matched. `uncached_double_embed_ms` is recorded but NOT gated (Q-004's three committed runs varied from 2.174 to 6.242 ms, a spread of about 187%, at values too small to gate). Invariant: `texts` is 200, `uncached_vectors` is 400, `jobs_enqueued` is 50 and `jobs_claimed` is 50 in every run; any deviation is a red gate recorded in STATUS and the PR, never a reason to drop the run. Exclusion rule, stated in the card before any run: no run may be excluded or replaced. If a run exits non-zero, prints anything other than the expected JSON object, or its worktree cannot be created clean, stop, write STATUS BLOCKED naming the run number, and report the runs so far as INCONCLUSIVE.

- Measure: `python scripts/speed_benchmark.py` (`20` runs in fresh clean detached `origin/master` `<tmp>` worktrees after verifying Q-004 medians inside `<tmp>` before Run 1; `dataset_hash`: Q-004 committed files `speed-benchmark-2026-12-03-run{1,2,3}.txt` on `origin/master`).
- Sample-size note (`H5`): `n=20` runs in one session compared against `n=3` runs from Q-004 (`3/20` = `~15%` per-run bound; cross-session sample is `2` sessions).

## 3. Smallest change that tests it
Add this card, twenty provenance+stdout files `buildlog/measurements/speed-benchmark-2026-12-03-q012-run{1..20}.txt` (`<tmp>` only, no paths or usernames), one ledger entry + `LEDGER.md`, and mark `Q-012 DONE <PR>` in `buildlog/QUEUE.md` (zero code or allowlist edits).

## 4. How it could fool us
- Skipping recomputation of Q-004 medians from `<tmp>` before Run 1, or pooling runs from Q-006/Q-008/Q-010/Q-011 (prevented by reading only the three Q-004 files inside `<tmp>` before Run 1).

## 5. Kill condition
Reference median mismatch, non-zero exit, unexpected stdout, or unclean worktree -> stop at once with `STATUS BLOCKED` and report runs so far as `INCONCLUSIVE`.
