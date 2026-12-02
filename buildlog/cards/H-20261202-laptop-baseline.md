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
  - Completeness (Step 4 & PLAN Step 3): records total/free RAM, CPU model, Python & Ollama versions, `/api/ps` output, loaded models, effective `num_ctx`, `keep_alive`, `hermes3:3b` tok/s and `load_ms` (cold load + fixed `N_TRIALS` warm runs, raw arrays, p50, p95, and max), `nomic-embed-text` embed latency, BM25 lexical search (`lexical_store` & `notes_store`) and the interaction cross-encoder on the vault copy, each with raw arrays of length `N_TRIALS` (>= 30). The 12-doc ONNX cross-encoder that feeds the 400 ms gate uses `N_ONNX_TRIALS` (>= 40). Also records `hermes3:3b` + `nomic-embed-text` co-residency (`OLLAMA_MAX_LOADED_MODELS=2`) without swapping — measured both idle and while Ollama is generating.
  - Repeatability (Step 5): two full runs saved to `buildlog/measurements/laptop-2026-12-02-run1.txt` and `laptop-2026-12-02-run2.txt`; if steady-state runs differ by >20%, mark `INCONCLUSIVE` and explain why (per `H2`, author claims remain `claim_status: UNVERIFIED` / `INCONCLUSIVE` until reproduced by Overseer).
- Measure: `.\.venv\Scripts\python.exe tools/measure_laptop.py --vault-copy <TEMP_VAULT_COPY>` where the copy is outside the repo, is not the persisted live vault, and contains a `.sb-vault-copy` marker. The script derives the output path under `buildlog/measurements/` (no `--out`).
- Sample-size note (`H5`): timed trials use fixed constants, not flags. `N_TRIALS = 30` for warm load, embed, BM25, and the interaction cross-encoder. `N_ONNX_TRIALS = 40` for the 12-doc ONNX cross-encoder (the 400 ms gate). Raw arrays are saved, and max is reported next to p95. At n=30, p95 is not the single maximum; 0 errors on 30 trials only bounds the failure rate below about 10% (`3/30`) at 95% confidence.

## 3. Smallest change that tests it
The measurement script is `tools/measure_laptop.py`. The original aim was under 300 lines; the safety fixes made it longer than that, and it has to be read as a whole. The two raw runs stay under `buildlog/measurements/`. After master gained L-0028 (#15), L-0029 (#18), L-0030 and L-0031 (#21), this branch's measurement entry is L-0032. Do not touch the reasoning engine, harness, scorer, sandbox, or pinned environment.

## 4. How it could fool us
- Pair-score memoization (`_ONNX_PAIR_SCORE_MEMO` in `scripts/cross_encoder.py`) making repeated Cross-Encoder calls look near-zero latency; avoided by clearing memo state and testing distinct queries.
- Measuring `hermes3:3b` `load_ms` only when already warm in RAM and hiding cold disk load; avoided by recording explicit cold load after `keep_alive=0` unload plus `N_TRIALS` warm runs.
- Background Windows/CPU contention skewing a single pass; caught by two separate full runs and the >20% drift check.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
