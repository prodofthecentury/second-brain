# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261202-laptop-baseline
- Author bot: Antigravity (queue worker, Q-001)
- Area: laptop
- Prior attempts checked: `buildlog.py search laptop` -> L-0010 (Windows CRLF hash gotcha), L-0016 (PR #8 laptop retest INCONCLUSIVE, unenforced bar); `search latency` -> none; `search hermes3` -> L-0016, L-0020; `search nomic` -> L-0021. Dead-ends checked: DE-07, DE-08, DE-10, DE-14.

## 1. Hypothesis (one sentence)
If we run a deterministic standalone measurement script against an isolated temp copy of the owner's vault on this Windows laptop (with `OLLAMA_MAX_LOADED_MODELS=2`), then all PLAN Step 3 / Q-001 hardware, `hermes3:3b`, `nomic-embed-text`, BM25 lexical, Cross-Encoder, and model co-residency metrics can be recorded across two runs within <=20% drift without touching the original vault.

## 2. Gates (fixed now, copied from PLAN.md and ANTIGRAVITY-GOAL-STEP3.md; cannot be changed after code starts)
- Hard gates (any failure = FAILED or INCONCLUSIVE per Step 5):
  - Original vault untouched (`R2`): `file_count` and `newest_mtime_ns` of the original vault identical before copying and after both runs.
  - Privacy (`R3`): zero vault note contents, filenames, titles, or secrets emitted to `buildlog/measurements/` or git.
  - Completeness (Step 4 & PLAN Step 3): records total/free RAM, CPU model, Python & Ollama versions, `/api/ps` output, loaded models, effective `num_ctx`, `keep_alive`, `hermes3:3b` tok/s and `load_ms` (cold load + 5 runs reporting p50/p95), `nomic-embed-text` embed latency p50/p95 for `n=100` notes, BM25 lexical search (`lexical_store` & `notes_store`) and Cross-Encoder (`OnnxCrossEncoder` & `InteractionCrossEncoder`) p50/p95 on the vault copy, and `hermes3:3b` + `nomic-embed-text` co-residency (`OLLAMA_MAX_LOADED_MODELS=2`) without swapping — measured both idle and while Ollama is generating.
  - Repeatability (Step 5): two full runs saved to `buildlog/measurements/laptop-2026-12-02-run1.txt` and `laptop-2026-12-02-run2.txt`; if steady-state runs differ by >20%, mark `INCONCLUSIVE` and explain why (per `H2`, author claims remain `claim_status: UNVERIFIED` / `INCONCLUSIVE` until reproduced by Overseer).
- Measure: `.\.venv\Scripts\python.exe tools/measure_laptop.py --vault-copy <TEMP_VAULT_COPY> --out buildlog/measurements/laptop-2026-12-02-run<1|2>.txt` (vault copy canonical LF SHA-256 digest recorded in output).
- Sample-size note (`H5`): `n=5` generation runs mean p95 equals the 5-run maximum and 0 errors only bounds failure below ~60% (`3/5`); `n=100` embed notes bounds error rate below ~3% (`3/100`), and `n=30` search/rerank queries bounds error rate below ~10% (`3/30`) at 95% confidence.

## 3. Smallest change that tests it
Add `tools/measure_laptop.py` (<300 lines), two raw output files under `buildlog/measurements/`, and one ledger entry (`L-0025`). Do not touch the reasoning engine, harness, scorer, sandbox, or pinned environment.

## 4. How it could fool us
- Pair-score memoization (`_ONNX_PAIR_SCORE_MEMO` in `scripts/cross_encoder.py`) making repeated Cross-Encoder calls look near-zero latency; avoided by clearing memo state and testing distinct queries.
- Measuring `hermes3:3b` `load_ms` only when already warm in RAM and hiding cold disk load; avoided by recording explicit cold load after `keep_alive=0` unload plus 5 warm runs.
- Background Windows/CPU contention skewing a single pass; caught by two separate full runs and the >20% drift check.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
