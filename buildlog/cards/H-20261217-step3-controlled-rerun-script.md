# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261217-step3-controlled-rerun-script
- Author bot: Cursor cloud agent
- Area: laptop
- Measurement status: NOT MEASURED. This machine is not the owner's laptop. No vault was opened and no timing was taken. Laptop numbers stay NOT MEASURED until the owner runs the script on the laptop.
- Patterns: PP-06 (this card is committed before the script; gates stay fixed; two fix rounds, then a new card). PP-07 (a different bot recomputes every gated number from the saved raw lists). Author numbers stay UNVERIFIED.
- Prior attempts checked: on `6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0`, `python3 buildlog/tools/buildlog.py check` printed `93 entries, 0 problems`. `search laptop`, `search measure_laptop` and `search drift` hit L-0037 (INCONCLUSIVE; retry only after the safety fixes, at least 3 controlled passes, raw arrays saved, n large enough that p95 is not the max), L-0040 (do not pin until an Overseer re-review and 3 laptop passes with raw arrays) and L-0045 (WORKED for the #24 tooling at `3bee0411` only; the baseline stays unmeasured). Also L-0016 (DE-14) and L-0028 (DE-16). Dead-ends checked: DE-14, DE-16, DE-17, DE-21, DE-22, DE-23. `test ! -e buildlog/HALT` printed `NO_HALT`. Open PR #140 (head `34d3593317257842a01b03b1759861aaa9011f24`) already freezes these gates and stops at the card. That card is not edited. This card adds the one script #140 does not contain.
- Commands run here (no vault, no timings): `sha256sum tools/measure_laptop.py` printed `765afac2c489fd2869a4f6c7837488f8962771052376b2f0f9c2b04e80a4394d` (not a pin; UNVERIFIED until another bot re-runs it). `python3 tools/measure_laptop.py --help` exited 0; the only flag is `--vault-copy`. In `buildlog/measurements/laptop-2026-12-02-run1.txt` and `run2.txt` (sha `d3fec62b0f76869bec094c0c26e95c848b2643ac`) the string `raw_ms` occurs 0 times, and both warm raw lists have length 5 with p95 equal to max. This card records no new millisecond value and does not replace those files.

## 1. Hypothesis (one sentence)
If the owner runs `tools/run_step3_controlled_rerun.py` once on the laptop, it hashes the original vault, makes one marked copy, runs master `tools/measure_laptop.py` (the copy that defines `with_raw`) three times against that copy only, and exits 0 only when every gate below holds.

## 2. Gates (fixed now, copied from PLAN.md Step 3, L-0037 and PR #140; not loosened)
PLAN Step 3's exit is laptop numbers in the ledger with machine=laptop. Those numbers do not exist yet. Hard bars (any miss = FAILED). Exit 0 only when every bar holds. A failed bar fails the run (DE-14). `measure_laptop.py` exiting 0 is not a bar.

- Three complete passes, same marked copy, back to back. No pass is dropped and no fourth pass is started.
- The copy is a new directory outside the detached worktree and outside this script's checkout, not an ancestor of either, not the original vault, and it contains a regular `.sb-vault-copy` file. `measure_laptop.py` is called with only `--vault-copy` and that copy. It is never pointed at the original vault (DE-17).
- Raw lists in each file, and each block's `n` equals that length: `hermes3_3b.warm_tokens_per_sec_raw` and `warm_load_ms_raw` length 30; under both `idle_benchmarks` and `while_generating_benchmarks`, `nomic_embed_ms.raw_ms`, `bm25_atoms_fts5_ms.raw_ms`, `bm25_notes_fts5_ms.raw_ms` and `interaction_cross_encoder_ms.raw_ms` length 30; `onnx_cross_encoder_12docs_ms.raw_ms` length 40. `NOT_INSTALLED` fails. p95 is the sorted value at `ceil(0.95*n)-1`, and that index is below `n-1`. A length of 5 fails.
- Drift at most 20% between every pair of passes, on the recomputed p50 and p95 of each series above. drift = `|a-b|/max(a,b)`. Both zero is 0. One zero and one non-zero is 1 and fails. p50 is `statistics.median` then rounded to 3 decimals; p95 is that index, rounded to 3 decimals. A printed `n`, `p50` or `p95` that disagrees fails.
- The three files carry the same `vault_copy_dataset.vault_copy_lf_sha256`, and that hex matches a fresh digest of the copy after pass 3.
- Original vault unchanged. The digest is `load_vault_copy_corpus` (master `6ab91f7`, lines 495-509), before the copy and after pass 3. The script writes only those two hex strings, before then after, to `buildlog/measurements/step3-original-vault-sha256.txt` in the worktree. A missing pair, or a pair that differs, fails.
- Each file's `git_sha` equals the detached worktree HEAD, and that HEAD equals the `origin/master` ref read from the git directory. `git_dirty` is null.

Not bars: RAM, cold load, cold tokens, index rebuild, ping-pong times, co-residency, and the Step 6 idle 12-doc p95 ≤ 400 ms rule (DE-16, L-0028). The script sets no environment variable.

Checker command, not run in this card commit (DE-23): `python3 tools/run_step3_controlled_rerun.py --self-check`. Synthetic lists only. It is not a laptop measurement. The laptop command is not run here, so no laptop rc is recorded (DE-21, DE-22).

Sample-size note (H5): three passes can show whether these timings stayed within 20% on this laptop on this day. Zero missed bars on n=3 only bounds a per-pass failure rate below about 3/3 at 95%. Trial counts 30 and 40 keep p95 off the maximum rank. They do not show an error rate under 1%.

## 3. Smallest change that tests it
One new file: `tools/run_step3_controlled_rerun.py`. No edit to `tools/measure_laptop.py`, the allowlist, QUEUE or the ledger. No engine rule, so no engine family test. `--self-check` is the must-fail set for these bars (clean trio, 20% boundary, one-zero, `NOT_INSTALLED`, length 5, printed-stat mismatch, two files, hash mismatch, `git_dirty` not null).

The owner runs that one script by hand on the laptop, against a clean detached `origin/master` worktree. The laptop loop is not given it. PR #140 records why a queue item still cannot run the measurement (`laptop-measure: Q-001 only`, `measure_laptop_sha256: NOT PINNED YET`, exactly twice). This PR does not change those lines.

## 4. How it could fool us
Dropping the pass that breaks 20%. Treating `measure_laptop.py` exit 0 as a pass. Hashing the copy and calling that the original. Pointing `--vault-copy` at the live vault. Saving p50/p95 with no raw list. A cloud box substituting its own timings.

## 5. Kill condition
After 2 fix rounds that still fail a bar, stop. Log FAILED and write a new card. Do not edit this card after it is committed, and do not loosen 20%, the three passes, or the raw lengths. Until the owner runs it on the laptop, the measurement is NOT MEASURED.
