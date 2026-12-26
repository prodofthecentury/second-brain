# Hypothesis card: follow-up expansion guard v2

- Card id: H-20261225-followup-expansion-guard-v2
- Author bot: Specialist 7 (Retrieval Follow-Up Guard Engineer), Cursor cloud agent
- Area: memory
- Base: master `4fcd36122bd21ea0945cb3d940243adec37293dd`. Branch `cursor/followup-expansion-guard-cf40`. This card is committed alone, before any code.
- Note: the named card file was absent on master 4fcd3612 (`buildlog/cards/` listing and GitHub contents 404). This card is written from the assigned task text and `templates/hypothesis-card.md` before code.
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` → `108 entries, 0 problems`. Searches `followup`, `expansion`, `retrieval chat`, `coreference`, `chat threads` → no ledger rows. Dead ends: DE-01, DE-02, DE-04 (no keyword/item lists; generated family + must-not-fire neighbours). Patterns: PP-01, PP-04, PP-06, PP-09. PLAN.md Step 6 is the memory read path; this card does not invent or loosen a PLAN gate. Frozen reasoning suites must not regress.

## 1. Hypothesis (one sentence)
If `resolve_followup_query` expands only unresolved anaphora or underspecified ellipsis, and leaves self-contained or topic-switch queries unchanged, then on a seeded generated family the false-positive pollution count goes from the master baseline to 0, genuine follow-ups still expand, and existing chat follow-up tests stay green.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  1. `python3 -m unittest scripts.followup_expansion_guard_tests -q` exits 0.
  2. Generated must-expand family: 0 false negatives (query unchanged, or prior topic token missing from the expanded query).
  3. Generated must-not-fire family: 0 false positives (expanded, or prior topic token injected).
  4. Neighbour pairs: same generated topic; anaphoric form expands; self-contained/topic-switch form does not.
  5. Existing checks still pass: v040 `"What epoch does it enforce?"` still expands and contains `shard_005`; reason_engine `"what about it?"` still expands and contains `pens`.
  6. Both SymPy modes: the new suite run with SymPy importable and with SymPy blocked in-process produce the same pass/fail and the same expansion decisions.
  7. Counted lines `git --no-replace-objects diff --numstat origin/master...HEAD`, added+deleted, excluding `buildlog/cards/`, `buildlog/ledger/entries.jsonl`, and `buildlog/LEDGER.md`, are ≤ 300.
  8. `python3 buildlog/tools/buildlog.py check` exits 0.
  9. Tests use a fake temp vault only; no live vault path; Windows-safe (`tempfile`, `pathlib`, no POSIX-only calls).
- Measure: the unittest command above, plus the two existing suites named in gate 5. Dataset: generated in the test module from seed `20261225` (hash recorded after the test file exists). Baseline below is a pre-code probe on master, UNVERIFIED.
- Sample-size note: 0 errors on n items only shows the error rate is below ~3/n (95%). The generated family is a unit gate, not an owner held-out retrieval score.

### Baseline probe on master 4fcd3612 (UNVERIFIED)
Current `resolve_followup_query` expands when a pronoun regex hits, an ellipsis/WH prefix hits, or content terms ≤ 2. Probe: 40 synthetic topics × 8 must-expand forms = 320, × 10 must-not forms = 400. Result: FN 0/320, FP 280/400. Typical false positives: `How does weld000x work on alum000x?`, `Why does alum000x rust?`, `What about weld000x on alum000x?`, `weld000x temperatures?`, each rewritten with the prior `shard000x` anchors. Probe dataset sha256 `36bebc13ff1318e625bc1524055da7b66fa9584ba347ba35c76e528d77e2e915`. `scripts/chat_threads.py` sha256 `b75379c2e939e2b7a84634e1be67a9a9e7093dffef9fb68c0e11fe702ef58673`.

## 3. Smallest change that tests it
- `scripts/chat_threads.py`: guard expansion so unresolved anaphora (`it`/`they`/…, non-determiner `that`/`this`, selection forms such as `that one` / `the second`) and underspecified ellipsis still expand; self-contained WH questions, dummy-`it` clauses, determiner `this`/`that` + noun, and topic-switch queries with their own content terms do not.
- New `scripts/followup_expansion_guard_tests.py`: deterministic generated family, must-not-fire neighbours, fake temp vault only if a vault is needed.
- Wire the suite into `scripts/test_all.py` and the suite pin in `scripts/system_safety_tests.py`.
- Expected size: under 300 counted lines. No keyword lists copied from a corpus; no item-specific rules. Each rule ships with the generated family and neighbours.

## 4. How it could fool us
- Tuning the guard to the generated tokens instead of the linguistic class.
- Counting a pass because expansion still fires on everything (FN stays 0 while FP stays high).
- Editing the card gates after seeing code results.
- Using the live vault, or a POSIX-only temp path that fails on Windows CI.
- Declaring WORKED from this author's run (H2: UNVERIFIED until another bot re-runs).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
