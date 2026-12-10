# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261211-step3-controlled-laptop-rerun
- Author bot: Cursor cloud agent
- Area: laptop
- Measurement status: NOT MEASURED. This machine is not the owner's laptop. No vault was opened and no timing was taken. The result stays NOT MEASURED until the owner runs the three passes on the laptop.
- Patterns: PP-06 (this card is the whole change; gates stay fixed; two fix rounds, then a new card). PP-07 (a different bot recomputes every gated number from the saved raw lists before a claim can be REPRODUCED). Author numbers stay UNVERIFIED.
- Prior attempts checked: on origin/master `6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0`, `python3 buildlog/tools/buildlog.py check` printed `93 entries, 0 problems`. `search laptop`, `search measure_laptop` and `search drift` hit L-0037 (INCONCLUSIVE: two passes at `d3fec62`, drift over 20%, raw timing lists not saved; retry only after the safety fixes, with at least 3 controlled passes, raw arrays saved, and n large enough that p95 is not the max), L-0040 (INCONCLUSIVE: path fix; do not pin until an Overseer re-review and 3 laptop passes with raw arrays), and L-0045 (WORKED for the #24 tooling at `3bee0411` only; the baseline stays unmeasured and `measure_laptop_sha256` stays unpinned). Also L-0016 (DE-14) and L-0028 (DE-16, the Step 6 400 ms rule, which this card leaves as it stands). Dead-ends checked: DE-14, DE-16, DE-17, DE-21, DE-22, DE-23. `git show origin/master:buildlog/HALT` exited 128 (no HALT file). The L-0037 retry condition is met for the script (the safety fixes are on master, `with_raw` exists, trial counts are 30 and 40) and is unmet for the measurement (no new laptop files).

## 1. Hypothesis (one sentence)
If the owner runs the current `tools/measure_laptop.py` (the master copy that defines `with_raw`) three full times against one marked vault copy, then every gated p50 and p95 drifts by at most 20% between passes, each pass saves its raw lists, the original vault's content hash is the same before and after, and a failed bar fails the run.

## 2. Gates (fixed now, from PLAN.md Step 3 and L-0037's retry rule; cannot be changed after this card is committed)
PLAN Step 3's exit is laptop numbers in the ledger with machine=laptop. Those numbers do not exist yet. The 2 Dec files `buildlog/measurements/laptop-2026-12-02-run1.txt` and `run2.txt` (sha `d3fec62`) stay the inconclusive baseline: a search for `raw_ms` in run1 hits only the key `raw_api_ps_both_loaded`, and run2 has no `raw_ms` match. This card does not replace them.

Hard bars (any miss = the run is FAILED). Recording the miss and still calling the run a pass is the DE-14 failure (L-0016: BAR_MET false while the process exits OK). On the success path `main` writes the file and returns. There is no drift check. Exit 0 means a file was written. It is not a bar.

- Three complete passes, same marked copy, back to back. No pass is dropped, including a cold first pass.
- Vault copy only (DE-17). The copy is a directory outside the repo, not an ancestor of the repo, not the live vault, and it contains a `.sb-vault-copy` marker file. `resolve_vault_copy` already refuses the other cases. Pointing the script at the live vault, the repo, or an unmarked folder fails the run. The script is never pointed at the original vault.
- Raw lists saved in each of the three files:
  - `hermes3_3b.warm_tokens_per_sec_raw` and `hermes3_3b.warm_load_ms_raw`: length 30 (`N_TRIALS`).
  - Under both `idle_benchmarks` and `while_generating_benchmarks`: `nomic_embed_ms.raw_ms`, `bm25_atoms_fts5_ms.raw_ms`, `bm25_notes_fts5_ms.raw_ms`, `interaction_cross_encoder_ms.raw_ms`: length 30.
  - `onnx_cross_encoder_12docs_ms.raw_ms` in both blocks: length 40 (`N_ONNX_TRIALS`). The string `NOT_INSTALLED` fails this bar.
  - Each block's `n` equals that length. p95 is the sorted value at index `ceil(0.95*n)-1` (28 when n=30, 37 when n=40), which is below n-1, so p95 is not defined as the maximum. A list of length 5 fails. That is the L-0037 warm-load case (n=5, p95 index 4, which is the max).
- Drift at most 20% between passes, using L-0037's formula. For every pair of passes, and for p50 and p95 of each series above, drift = `|a-b|/max(a,b)`. Both zero counts as 0. One zero and one non-zero counts as 1 and fails. Recompute from the saved list: p50 is `statistics.median` (even length: the mean of the two central values), then rounded to 3 decimals; p95 is the sorted index above, rounded to 3 decimals. A printed stat that disagrees with that recompute fails the run.
- Original vault unchanged. Before the copy is made, and again after pass 3, the owner computes the digest `load_vault_copy_corpus` already uses (master `6ab91f7`, lines 495-509): sha256 over the sorted relative `.md` paths, each line `rel:lf_sha256`. The two digests must be equal. Write only the two hex strings. This card records no hash shell command. The measurement script refuses a live path, and no other hash command was run here (DE-21, DE-22, DE-23). A missing pair, or a pair that differs, fails the run.
- The three files carry the same `vault_copy_dataset.vault_copy_lf_sha256` (one copy, unchanged across the passes).

Recorded, and not drift bars: RAM, `cold_load_ms`, `cold_tokens_per_sec`, `fts5_index_rebuild_ms`, ping-pong load times, and `co_residency_max_loaded_2`. L-0037 named `OLLAMA_MAX_LOADED_MODELS=2`. The current script does not set that variable (it only names `OLLAMA_URL`). This card adds no environment assignment. The Step 6 idle 12-doc p95 ≤ 400 ms rule (DE-16, L-0028) stays unmet and is not a bar of this baseline. Concurrent p95 is saved so a later card can read it.

Commands actually run on this box at master `6ab91f7` (this PR does not change the script bytes):
- `python3 tools/measure_laptop.py --help` exited 0. Usage is `measure_laptop.py [-h] --vault-copy VAULT_COPY`. The only `add_argument` is `--vault-copy`, required. There is no `--out`. `command -v python` printed nothing here, so this card does not record a `python` line or a PATH prefix (DE-22).
- `sha256sum tools/measure_laptop.py` printed `765afac2c489fd2869a4f6c7837488f8962771052376b2f0f9c2b04e80a4394d`. That is the file hash, and it matches the allowlist's import-closure line for this file. It is not a pin. UNVERIFIED until another bot re-runs the command.

When the owner runs a pass, it is that same program with only `--vault-copy` and the copy directory. The script names its own output: `buildlog/measurements/laptop-<YYYY-MM-DDTHHMMSS>.txt`. The owner uses a clean detached checkout of origin/master (allowlist line 26). Each file's `git_sha` must equal that tip. `git_dirty` stays null; the detached worktree is the clean-tree proof. Before anything is committed, replace any absolute path, drive letter, or username with a redaction token, and commit the three files plus the two original-vault hex strings only.

Sample-size note (H5): three passes can show whether these timings stayed within 20% on this laptop on this day. Zero missed bars on n=3 only bounds a per-pass failure rate below about 3/3 at 95%, which says nothing about a later day. The trial counts (30 and 40) are what keep p95 off the maximum rank. They do not show an error rate under 1% (that needs 299 clean items).

## 3. Smallest change that tests it
This file only. No script change, no allowlist edit, no QUEUE edit, no ledger row, no L-number. The owner runs the existing script later. No family test: this card adds no engine rule.

Queuing is blocked. `buildlog/loop-allowlist.txt` line 9 says `laptop-measure: Q-001 only`. Q-001 is already DONE, and that DONE is the tooling merge, not a baseline (the QUEUE note, and L-0047). A new task id is not Q-001, so the loop writes STATUS BLOCKED "not on allowlist" (R4). Line 14 says `measure_laptop_sha256: NOT PINNED YET (the script is not on master)`. The parenthetical is stale: the script is on master (L-0045), and the file hash above is not the text `NOT PINNED YET`. The long-term rule (lines 10-13) refuses a hash mismatch against that pin line. The interim rule (lines 15-18) allows only a copy that Q-001's laptop agent wrote itself in that same session, never a copy fetched from master. Line 20 allows the one invocation "exactly twice", so a third pass sits outside that line too. Open PRs #48 (holds `buildlog/QUEUE.md` and `buildlog/loop-allowlist.txt`), #61 (holds `buildlog/loop-allowlist.txt`) and #96 (holds `buildlog/QUEUE.md`) already have those files. This PR leaves them untouched.

What has to land before a queue item can run this: a later PR, after #48, #61 and #96 are merged or rebased. Widening the allowlist is a Risk-Gate item. The Overseer rules WORKED on that later head's exact sha, and the Risk Gate answers GO or GO-WITH-CHANGES. Silence is WAIT. The Ledger Keeper records that verdict as a new ledger entry. That later PR would name one new task id under laptop-measure (Q-001 stays DONE), replace the `NOT PINNED YET` line with `measure_laptop_sha256:` plus the sha256 of `git show origin/master:tools/measure_laptop.py` at the sha the Overseer reviews, and allow three passes of the same single flag, still a marked copy only, still with no `--out` and still with no live vault. This card does not make that edit.

## 4. How it could fool us
Saving p50/p95 again with no raw list (the 2 Dec files). Dropping the pass that breaks 20%. Hashing the copy and calling that hash the original. Pointing `--vault-copy` at the live vault. Treating exit 0 as a pass. Queuing the run under Q-001 while the pin line still says NOT PINNED YET. A box or a cloud agent substituting its own timings for the laptop.

## 5. Kill condition
After 2 fix rounds that still fail a bar, stop. Log FAILED and write a new card. Do not edit this card after it is committed, and do not loosen 20%, the three passes, or the raw lengths. A completed laptop run that misses a bar is FAILED. Until the owner runs it, the measurement is NOT MEASURED.
