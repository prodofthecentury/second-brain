# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q006-speed-provenance
- Author bot: Antigravity (queue worker, Q-006)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search speed_benchmark` -> L-0031, L-0032, L-0052 (Q-004 3-run capture on `ef54a66`; `(max-min)/min` spreads on the 4 SQLite keys were 4.7%-10.7%, without provenance headers or a pre-registered spread gate). Dead-ends checked: DE-14, DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
If we run `python scripts/speed_benchmark.py` with no extra arguments 5 times inside fresh clean detached checkouts of `origin/master` (short sha `a9035ba`) and record an allowlist-compliant provenance header above verbatim stdout in each file, then the `(max - min) / min` spread across all 5 runs stays `<= 0.20` (`20%`) on each of the four SQLite benchmark keys (`cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, `claim_ms`).

## 2. Gates (fixed now, copied from QUEUE.md Q-006 and loop-allowlist.txt; cannot be changed after code starts)
- Pre-registered spread threshold (fixed before any run):
  - `(max - min) / min <= 0.20` (`20%`) on all four SQLite latency keys: `cache_fill_and_read_ms`, `cache_hit_ms`, `enqueue_ms`, and `claim_ms` across `n=5` runs. (`uncached_double_embed_ms` is a few-millisecond in-memory hash loop reported for completeness, not part of the SQLite threshold.)
- Hard execution & allowlist gates (`Q-006`, `R2`-`R7`):
  - Each of the 5 runs executes inside a freshly created clean detached worktree (`git fetch origin master`, `git worktree add --detach <tmp> origin/master`, `python scripts/speed_benchmark.py` with zero extra arguments, `git worktree remove <tmp>`); refuse if worktree creation is not clean; do not widen `buildlog/loop-allowlist.txt`.
  - Save each run to `buildlog/measurements/speed-benchmark-2026-12-03-q006-run{1..5}.txt` with a short provenance header above verbatim JSON stdout recording the short `origin/master` sha exactly as printed by `git fetch` / `git worktree add --detach` (labeled as a short sha — do not run `git rev-parse` or `git log`) and an ISO timestamp; omit host OS/CPU, Python version, AC power, and background apps rather than running any unlisted command (`uname`, `systeminfo`, `python --version`, `wmic`, `Get-ComputerInfo`, `Get-Process`, `powercfg`, etc.), and state that omission in `STATUS.md`.
  - Result stays `INCONCLUSIVE` / `UNVERIFIED` until a second reader matches `STATUS.md` lines to committed run files (`OQ-18`) and confirms the `(max - min) / min <= 0.20` gate holds.
- Measure: `python scripts/speed_benchmark.py` (`5` runs inside clean detached `origin/master` worktrees at short sha `a9035ba`; synthetic internal benchmark, `dataset_hash: NONE`).
- Sample-size note (`H5`): `n=5` runs (`200` strings and `50` jobs per run) bound run-level failure only coarsely (`3/5` rule = ~`60%` upper bound at 95% confidence) and test single-session repeatability under the `<= 0.20` spread gate.

## 3. Smallest change that tests it
Add this card, five provenance+stdout files `buildlog/measurements/speed-benchmark-2026-12-03-q006-run{1..5}.txt`, one ledger entry + `LEDGER.md`, and mark `Q-006 DONE <PR>` in `buildlog/QUEUE.md` (<150 lines total, zero code or allowlist edits).

## 4. How it could fool us
- Running unlisted OS/hardware/hash commands to populate header metadata, violating `R4` / `Q-006` allowlist discipline (prevented by omitting unlisted fields and stating why).
- Moving or re-picking the spread threshold or gated keys after seeing run outputs (prevented by committing this card before Run 1).

## 5. Kill condition
If any worktree cannot be created clean or after 2 fix rounds on an execution error, stop and log FAILED/BLOCKED. If `(max - min) / min > 0.20` on any of the 4 named keys, report the red gate first (`H3`) and keep verdict `INCONCLUSIVE` / `FAILED` honestly without changing the threshold.
