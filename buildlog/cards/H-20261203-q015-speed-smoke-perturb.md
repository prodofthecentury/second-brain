# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q015-speed-smoke-perturb
- Author bot: Antigravity (laptop queue worker)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search speed_benchmark` -> L-0031, L-0032, L-0052, L-0056, L-0058, L-0059, L-0060, L-0061 (independent of Q-015; no data reused or pooled); dead-ends checked: DE-17 (never run against live vault), DE-18 (resolve symlinks/junctions on both sides before comparing paths).

## 1. Hypothesis (one sentence)
Across 5 fresh clean detached `origin/master` worktrees `<tmp>`, running `python scripts/smoke_test.py` on a fresh link-free temporary vault copy between warm `python scripts/speed_benchmark.py` runs (positions 2–3 before vs positions 4–6 after) passes 5 of 5 smoke runs and perturbs median SQLite latency by `LOAD <= 0.10` on all four pre-registered keys (`cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, `claim_ms`).

## 2. Gates (fixed now, copied verbatim from Q-015; cannot be changed after any run)
Write and commit the hypothesis card (buildlog/templates/hypothesis-card.md, as AGENTS.md requires) before any run. The card must copy, verbatim from this task, everything in this paragraph before any run, and none of it may be changed after a run. Do not choose or alter any key or threshold. Pre-registered keys: the JSON keys `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, and `claim_ms` (the same four keys as Q-006's card and Q-008). Pre-registered threshold, evaluated separately on each of those four keys: LOAD = |median(the 15 position-4-to-6 runs) - median(the 10 position-2-to-3 runs)| / median(the 10 position-2-to-3 runs) is at or under 0.10 (on the scale of the 3-run spreads of Q-004's committed run files on master, 4.7% to 10.7% on those four keys). Pre-registered smoke gate: each of the 5 smoke runs has exit code 0, `SMOKE_TEST_OK` printed, and copy_cleanup DELETED_VERIFIED. "Supported" means LOAD holds on all four keys and 5 of 5 smoke runs pass. `uncached_double_embed_ms` is recorded but NOT gated (Q-004's three committed runs varied from 2.174 to 6.242 ms, a spread of about 187%, at values too small to gate). Invariant: `texts` is 200, `uncached_vectors` is 400, `jobs_enqueued` is 50 and `jobs_claimed` is 50 in every run; any deviation is a red gate recorded in STATUS and the PR, never a reason to drop the run. Exclusion rule, stated in the card before any run: no run may be excluded or replaced. If a run exits non-zero, prints anything other than the expected JSON object, or its worktree cannot be created clean, stop, write STATUS BLOCKED naming the run number, and report the runs so far as INCONCLUSIVE. A failed smoke run is kept and reported (exit code and failure kind only, no traceback text, no paths); it makes the outcome Not supported, and the remaining runs continue.

- Exact commands: `python scripts/speed_benchmark.py` (positions 1–3 and 4–6 in `<tmp>`, no vault copy, `BRAIN_VAULT_DIR` unset) and `python scripts/smoke_test.py` (between positions 3 and 4 in `<tmp>`, with `BRAIN_VAULT_DIR` set only to a fresh link-free temporary vault copy deleted before position 4).
- Dataset hash: `NONE` (synthetic TemporaryDirectory SQLite benchmark + 5 fresh link-free temporary vault copies; `sha256sum`/`certutil`/`Get-FileHash` not on allowlist).
- Sample-size note: `n = 10` warm pre-smoke speed runs (positions 2–3), `n = 15` post-smoke speed runs (positions 4–6), `n = 5` cold position-1 runs (recorded, not gated), and `n = 5` smoke runs (`5/5` passes only bounds per-run smoke failure below `~3/5 = 60%` at 95% confidence).

## 3. Smallest change that tests it
Commit this card (`buildlog/cards/H-20261203-q015-speed-smoke-perturb.md`), then 30 speed run files `buildlog/measurements/speed-benchmark-2026-12-03-q015-w{1..5}-pos{1..6}.txt` and counts-only smoke summary `buildlog/measurements/smoke-test-q015-2026-12-03.txt`, plus ledger entry and `buildlog/QUEUE.md` mark. Zero source code edits.

## 4. How it could fool us
Leaving `BRAIN_VAULT_DIR` set or leaving the temporary vault copy on disk during positions 4–6 (prevented by unsetting `BRAIN_VAULT_DIR` and verifying `DELETED_VERIFIED` before position 4); pooling cold position-1 runs into the pre-smoke baseline (prevented by comparing positions 2–3 vs 4–6 only).

## 5. Kill condition
Zero exclusions or replacements; any non-zero speed exit, invalid JSON, dirty worktree, source link/reparse/hardlink, or refused path/cleanup guard halts immediately with `STATUS BLOCKED` and `INCONCLUSIVE`. At most 2 fix rounds for wrapper setup errors before logging `FAILED`.
