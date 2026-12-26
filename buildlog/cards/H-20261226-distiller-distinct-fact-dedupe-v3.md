# Hypothesis card: distiller distinct-fact dedupe v3

- Card id: H-20261226-distiller-distinct-fact-dedupe-v3
- Author bot: Specialist 4 (Refinery Distinct-Fact Dedupe Engineer)
- Area: distiller
- Base: master 4fcd36122bd21ea0945cb3d940243adec37293dd. Branch cursor/distiller-distinct-fact-dedupe-7197. This card is committed alone, before any code.
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 108 entries, 0 problems. Search "distiller": L-0014 FAILED (lexical claim check; Never), L-0015 WORKED (copy-only), L-0017 FAILED (giant spec), L-0018 FAILED (over-merge G2), L-0023 FAILED (many parallel builders). Search "dedupe": L-0021 FAILED (cosine never for dedupe). Search "NFC" and "refinery": no entries. Dead ends: DE-04, DE-08, DE-09, DE-12. Patterns: PP-04, PP-06. PLAN.md Step 7: dedupe by identity, never cosine; Step 8 distiller family tests. No v1/v2 card of this id is on master. Gates below are this card's, not invented PLAN gates.

## 1. Hypothesis (one sentence)
If both distiller dedupe helpers (`_normalized_claim_key` and `_claims_are_near_duplicates`) NFC-normalize first, and near-duplicate / `_same_fact` merges refuse when number signatures, negation polarity, or two-sided distinctive tokens differ, then generated distinct numerical, entity, and negation pairs stay unmerged, NFC/NFD copies of one fact still collapse, the existing backup paraphrase still collapses, and `scripts/fifth_pass_tests.py` stays green.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  1. `uv run --frozen python scripts/fifth_pass_tests.py` exits 0, including the new generated family tests and must-not-fire neighbours.
  2. NFC and NFD forms of the same claim produce equal `_normalized_claim_key` values, and `_claims_are_near_duplicates` is true for that pair.
  3. Generated distinct-fact family (number substitution, entity substitution, negation flip): 0 merges by `_claims_are_near_duplicates` and 0 by `_same_fact`. Must-not-fire neighbours: same-fact NFC/NFD, trailing extra-clause paraphrase, and identical digit facts still merge.
  4. Existing `test_near_duplicate_atoms_collapse_but_different_sizes_remain` still keeps 8B and 70B and collapses the 02:00 paraphrase.
  5. `python3 buildlog/tools/buildlog.py check` exits 0 with 0 problems.
  6. Counted lines `git --no-replace-objects diff --numstat origin/master...HEAD` added+deleted, excluding `buildlog/cards/`, `buildlog/ledger/entries.jsonl`, and `buildlog/LEDGER.md`, are <= 300.
  7. Tests use only a fake temp vault (`tempfile` / `BRAIN_VAULT_DIR`); no live vault. Tests are Windows-safe (`pathlib`, UTF-8, no POSIX-only paths).
- Measure: the two commands in gates 1 and 5, on the final commit sha. Dataset: the fifth_pass suite plus the generated family in that file. No cosine. No item-specific engine strings copied from the family.
- Sample-size note: 0 errors on n generated pairs only shows the error rate is below ~3/n (95%). The family n is recorded in the test output, not treated as a sealed holdout.

## 3. Smallest change that tests it
Files: `scripts/ollama_refinery.py`, `scripts/fifth_pass_tests.py`. Expected size under 300 counted lines. Shared NFC fold in both helpers; `_norm_quote` uses the same fold so evidence keys stay consistent. Distinct-fact guards: digit and closed-class number-word signatures, closed-class negation polarity, and two-sided distinctive-token mismatch. `_same_fact` applies those guards before evidence-quote or stem-coverage merge. Generated family test with must-not-fire neighbours (PP-04). No keyword list of family names in the engine.

## 4. How it could fool us
A test that only checks helper return values while `draft_memory_atoms` still drops distinct atoms. A family whose names appear in the engine. Tuning thresholds on the family after seeing failures. Declaring WORKED from author-only runs. Touching the live vault. Counting card lines toward the 300 cap, or omitting test lines from it.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## Baseline at 4fcd3612 (probes, UNVERIFIED)
- `uv run --frozen python scripts/fifth_pass_tests.py`: rc 0, Ran 43, OK. Fake `BRAIN_VAULT_DIR` temp dir. uv 0.13.13, Python 3.11.18.
- NFC vs NFD "Café is open on Monday.": claim keys unequal; `_norm_quote` yields `caf is open on monday` vs `cafe is open on monday`.
- `_claims_are_near_duplicates` true (over-merge) for encrypted/not encrypted, Alice/Bob desk-drawer, three/four spare blades. Wellington/Auckland: near false, `_same_fact` true. Same evidence + Alice vs Bob claims: `_same_fact` true.
- True paraphrase "Daily backups run at 02:00 from the vault." / "... each night." still near-duplicates (must not regress).
