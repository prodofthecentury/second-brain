# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-deep-retrieve-claim-text
- Author bot: Cloud Agent (branch `cursor/deep-retrieve-claim-text-660b`)
- Area: reasoning
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search retrieve` (no rows), `search claim` (L-0001..L-0004, unrelated), `search front-matter` / `search frontmatter` (no rows), `search deep` (L-0068, bench run only). Dead-ends checked: DE-01, DE-03, DE-04, DE-06, DE-09. None covers how deep mode builds its memory block.

## 1. Hypothesis (one sentence)
If `scripts/reason_engine.py::retrieve_atoms` takes `claim` and `evidence` from the repo's existing atom parser (`scripts.memory_review.parse_atom_record_text`, the same parser recall already uses) instead of `content[:800]` of the raw atom file, then on a generated family of owner-approved atoms whose `## Claim` starts before, across and well after character 800, the claim text reaches the deep-mode model prompt in every case (master: fails whenever the claim starts past ~800 characters), and no front-matter key or value is presented as the claim, with nothing in the must-not-regress list getting worse.

Found by a practice-test dry run (box, hermes3:3b, Ollama local): deep mode (the default, `config/reasoning.json`) answered "no records" for a question an approved atom answers, while `--mode verified` quoted it exactly. The first 800 characters were front-matter ending at `## Claim\nRecord `.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  1. New generated family test in `scripts/reason_engine_tests.py` FAILS on master code (fail-first output saved to `buildlog/measurements/`) and PASSES after the fix, in both SymPy modes (natural and `_sympy_blocked()`).
  2. Must-fire: for every generated atom, the retrieved `claim` equals the parser's `## Claim` text and appears in the prompt `reason()` sends the model.
  3. Must-not-fire: no retrieved `claim` contains a front-matter key (`review_status:`, `evidence_sha256:` ...) or the `---` fence; pending, rejected/quarantined atoms and files under `notes/` are NOT retrieved; every `reason()` result in the family has `verified == False` (R1 untouched); front-matter digits (sha, importance) no longer count as "number in memory" for `unsupported_numbers`.
  4. Existing `python -m unittest scripts.reason_engine_tests` passes with and without SymPy; `uv run --frozen python scripts/test_all.py` is no worse than the same command on master `e2a0de64`; `python3 buildlog/tools/buildlog.py check` reports 0 problems.
  5. CI jobs on the pushed branch are green. The pinned `hard-failure-fingerprint` job only runs on a pull request; until a PR exists it is NOT MEASURED.
- Measure: the exact commands above, recorded with the head sha in `buildlog/measurements/deep-retrieve-claim-text-2026-12-09.txt`. Dataset: the generated family only (no corpus strings); no held-out data.
- Sample-size note: the family is a few dozen generated atoms on synthetic temp vaults. It shows the parse path is right for these shapes; it does not measure answer quality on the owner's vault or any benchmark accuracy.

## 3. Smallest change that tests it
- `scripts/reason_engine.py`: in `retrieve_atoms`, parse each result with `parse_atom_record_text` and use its `claim` / `evidence` (same 800-character cap as today). About 5 changed lines. No new parser, no keyword lists, no item-specific rule.
- `scripts/reason_engine_tests.py`: one generated family test plus a small approved-atom helper (pattern copied from `phase8_ecosystem_and_canvas_tests._write_approved_atom`).
- Harness declaration: `scripts/reason_engine.py` is the engine whose blob sha the fingerprint gate reads (`reason_bench.engine_blob_sha`). Any non-test `scripts/` change makes the pinned gate take its "engine surface changed" path, which requires 0 HARD tuples and the recall floor. No harness, scorer, `scripts/reason_bench*.py`, `PINNED_HARNESS_SHA`, suites, gates, QUEUE or allowlist file is edited.
- Out of scope (design choice, unchanged): deep mode retrieves only owner-approved atoms, not imported notes. A question answered only by a note still gets "no records" in deep mode.

## 4. How it could fool us
- The test could seed atoms whose front-matter is short enough that master also passes; the family must include claim starts past 800 and the fail-first file must show master failing.
- A test that only checks `retrieve_atoms` output could miss the prompt; must-fire checks the prompt text the model receives.
- Mocking `search_memory` would skip the approval filters; the family uses real approvals via `apply_review_transition` on temp vaults.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED (draft under `buildlog/ledger/drafts/`) and write a new card.
