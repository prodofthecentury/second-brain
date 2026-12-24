# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261224-working-context-content-hash-dedupe
- Author bot: Grok Build cloud agent (audit-and-prototype request, not a queue task)
- Area: memory
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> ledger OK. `search dedup` -> L-0021 (cosine similarity for dedup FAILED; DE-08: never use cosine for dedup; the Jaccard-on-tokens `suggest_duplicate_atoms` is unchanged by this card). `search working context` -> no entries. `search bounded` -> no entries. `search sha` -> L-0018 (sealed hash commit-after-freeze slip; unrelated). Dead-ends checked: DE-08 (cosine dedup forbidden; this card does not use cosine or any similarity score for dedup — it uses raw byte sha256 equality), DE-03 (word-overlap is not evidence; this card is not an evidence or verification step), DE-05 (same-user isolation for the harness; not touched), DE-17 (do not run evaluate_retrieval.py; this card does not run it or any vault reader). Not a queue task.

## 1. Hypothesis (one sentence)
If `assemble_bounded_working_context` deduplicates retrieved notes by raw sha256 of their verified content (in addition to the existing filename dedupe), then two RecallResult items with identical bytes under different filenames are included only once, the second is recorded in `deferred_atom_ids` with the ordering preserved, the char/atom budget accounting is unchanged for distinct content, and no existing caller API field changes.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - Deterministic unit tests in `scripts/recall_dedup_tests.py` pass with `PYTHONDONTWRITEBYTECODE=1` and `BRAIN_VAULT_DIR` pointing at a nonexistent temp path; the test file never touches a real vault, never imports chromadb/ollama/onnxruntime/mcp, and uses `tempfile.TemporaryDirectory` (no hardcoded `/tmp`).
  - The existing `ContextFitnessAndBoundedWorkingContextTests.test_fitness_boost_...` assertions on the bundle (included_atom_ids = ("backup-windows.md",), deferred_atom_ids = ("backup-linux.md",), used_chars ≤ budget, 64-char sha) are not weakened: the distinct-content case still yields the same bundle fields.
  - `WorkingContextBundle` dataclass fields are unchanged (no new required field, no removed field).
  - Counted lines (additions + deletions in `git diff --numstat master...HEAD` excluding `buildlog/cards/` and `buildlog/ledger/`) are strictly ≤ 250.
  - `evaluate_retrieval.py` and `smoke_test.py` are NOT executed. No vault reader runs at any point. Hypothesis-card commit precedes the code commit on the branch.
- Measure: the unit tests in `scripts/recall_dedup_tests.py`, invoked as `python3 -m unittest scripts.recall_dedup_tests -v` from the repo root with `PYTHONDONTWRITEBYTECODE=1 BRAIN_VAULT_DIR=<fresh tempdir>`; also runnable via `python3 scripts/test_all.py --only recall_dedup`.
- Sample-size note: unit tests only; no claim is made about recall@k on any owner or held-out dataset.

## 3. Smallest change that tests it
- `scripts/recall.py`: inside `assemble_bounded_working_context`, compute `item_sha` once per candidate and skip (record in `deferred_atom_ids`) when that sha256 has already been included. Dedup is byte-exact — no cosine, no Jaccard, no stem overlap. No change to the `RecallResult`/`WorkingContextBundle` dataclasses or to any other function.
- `scripts/recall_dedup_tests.py`: new deterministic unit-test file that constructs `RecallResult` instances in memory and asserts the content-hash dedupe, filename dedupe, budget accounting, and sha map invariants without touching a real vault.
- `scripts/test_all.py`: add one SUITES entry for `recall_dedup`.
- No new rules, keyword lists, corpus strings, or item-specific thresholds. The new rule is "equal bytes -> one copy"; its generated family test is the parametrised triples case in the unit tests (duplicate pair + distinct singleton + a duplicate neighbour with different filename-order inputs). No gate, frozen id, harness, scorer, pin, or sealed data is touched.

## 4. How it could fool us
- Two retrieval sources returning two different serializations of the "same" claim (e.g. trailing newline difference) would NOT be deduped by this card, because the sha differs. That is correct (safe, deterministic) and intentional — fuzzy dedup is DE-08 territory. The audit note that follows the prototype calls this out so no future PR quietly loosens it into whitespace normalisation.
- The `deferred_atom_ids` list grows by one per duplicate, which could change downstream consumers that re-fetch deferred items. Mitigated: the existing consumer `executive_planner.py` reads only `bundle.included_results`, so the deferred list shape is observed only in tests and telemetry.
- A caller that passes a non-deterministic input order would get different `included` picks. Mitigated: the test fixes a deterministic input order and asserts byte-equal outputs over two repeated invocations.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. No force-push; no PR; leave the work on the branch.
