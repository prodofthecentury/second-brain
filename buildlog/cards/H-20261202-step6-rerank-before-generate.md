# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261202-step6-rerank-before-generate
- Author bot: Cursor cloud agent
- Area: memory
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 27 entries, 0 problems. `search rerank` -> no entries. `search cross-encoder` -> no entries. `search cross encoder` -> no entries. `search latency` -> no entries. `search p95` -> no entries. `search laptop` -> L-0010 (held-out hashing, not rerank), L-0016 (PR #8 memory capture, INCONCLUSIVE; retry only with an enforced bar on a sealed set, on the laptop), L-0026 and L-0027 (the word laptop appears in the loop-safety text). Dead-ends checked: DE-07, DE-10, DE-14. None of them is concurrent cross-encoder rerank. This card does not retry L-0016.

## 1. Hypothesis (one sentence)
If PLAN.md Step 6 records the Brain Overseer's PR #14 ruling — cross-encoder rerank finishes strictly before any Ollama generation, the idle 12-doc p95 ≤ 400 ms gate stays unmet until three controlled laptop re-runs, and a later implementation must refuse to start a rerank while a generation is active — then a future rerank PR has that gate fixed before its code, and concurrent rerank on the laptop stays a dead end.

## 2. Gates (fixed now, copied from the Overseer's PR #14 review, Step 6 ≤400 ms; cannot be changed after the plan text is written)
- Hard gates (any failure = FAILED):
  - PLAN.md Step 6 states all four points: rerank strictly before generation; idle cross-encoder 12-doc p95 ≤ 400 ms on the owner's laptop from the controlled PR #14 re-runs (3 runs, n ≥ 20 trials per metric, raw arrays saved, run-to-run drift ≤ 20%), and unmet until those re-runs exist; future code must enforce that no rerank starts while an Ollama generation is active, with the test still to come and no engine code in this PR; if the idle p95 is still over 400 ms, fewer docs or a smaller cross-encoder, chosen by measurement on the laptop.
  - known-dead-ends.md records concurrent cross-encoder rerank with hermes3:3b generation on the laptop, citing only the review's p95 figures (785.585 ms run 1, 469.462 ms run 2, both over 400 ms; idle 228.926 / 204.841 ms), git sha d3fec62, n=30, raw arrays not saved, claim status UNVERIFIED/REPRODUCED as the review states, without claiming a laptop re-run.
  - Docs only. No edits to tools/measure_laptop.py, buildlog/loop-allowlist.txt, gates, the harness, the scorer, sealed data, engine code, or existing ledger entries.
  - `python3 buildlog/tools/buildlog.py check` exits 0 after the new entry is appended with `add`.
- Measure: `python3 buildlog/tools/buildlog.py check` on this branch. The 400 ms timings are NOT MEASURED on this machine. They are cited from the Overseer's review of PR #14 (head f0c8be3579b8281738e8d7cb8328b9ffb51c8d36) of laptop runs at git sha d3fec62b0f76869bec094c0c26e95c848b2643ac.
- Sample-size note: the cited runs are two passes at n=30. Two runs cannot show the 3-run drift cap. This card claims no error rate.

## 3. Smallest change that tests it
Files: this card, `buildlog/PLAN.md` (Step 6 only), `buildlog/known-dead-ends.md` (one new row), and one new ledger entry via `buildlog.py add` then `render`. Expected size well under 300 changed lines. No keyword lists, no corpus strings, no engine code. The enforcement test is named as future work.

## 4. How it could fool us
- Treating idle p95 228.926 / 204.841 ms as a passed gate. Those two runs are not the required 3 controlled re-runs, and the cross-encoder raw trial arrays were not saved.
- Reading the Overseer's REPRODUCED label as a laptop re-run. The review recomputed numbers the committed files contained. The cross-encoder p95 figures were trusted from stats_summary.
- Writing the rule in PLAN.md while a later implementation can still start a rerank during generation. DE-14: a failed bar must fail the run. The test is still to come, so this PR does not claim the bar is enforced in code.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
