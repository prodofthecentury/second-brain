# Hypothesis card: citation span narrowing v6 (PR-A)

- Card id: H-20261226-citation-span-narrowing-v6
- Author bot: Specialist 5 (Reasoning Citation Span Engineer)
- Area: reasoning
- Base: master 4fcd36122bd21ea0945cb3d940243adec37293dd
- Note: this path was named in the launch brief and was absent on that master. This card is written from that brief so AGENTS.md card-before-code can be followed. No v1-v5 card for this idea is on master.
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 108 entries, 0 problems. Search "citation span", "citation narrowing": no entries. Search "quoted evidence": L-0081, L-0083 (smoke-test vault refusal; unrelated). Dead ends checked: DE-01, DE-03, DE-04, DE-12. Patterns: PP-03, PP-04, PP-06, PP-09. PLAN.md has no citation-span step; no gate is invented or loosened.

## 1. Hypothesis (one sentence)
If `reason_engine` narrows a quoted evidence span to the supporting sentence or clause, then on a generated family the leaked-neighbour count goes from the current `_citation` baseline (claim copied whole, so neighbour sentences stay in `detail`) to 0, returned text is a verbatim slice of the source, Unicode/punctuation and left-edge Cf stay intact, and existing `reason_engine_tests` do not regress.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED): generated family leaked-neighbour count = 0; every returned span is a verbatim source slice; must-not-fire neighbours (decimal/version dots, already-narrow quotes, CJK terminators, curly quotes, CRLF, left-edge Cf that is not a terminator) stay intact; existing `uv run --frozen python -m unittest scripts.reason_engine_tests -q` stays OK in SymPy-on mode; `python3 buildlog/tools/buildlog.py check` stays 0 problems; counted lines (`git diff --numstat origin/master...HEAD`, excluding this card, ledger jsonl and LEDGER.md) <= 300.
- Measure: `uv run --frozen python -m unittest scripts.reason_engine_tests.CitationSpanNarrowingTests -q` plus the full suite command above. Dataset: generated in-test family, hash recorded after the code commit. Fake temp vault only if a vault path is needed; unit tests of the span helper need no vault.
- Sample-size note: 0 leaks on n generated items only shows the leak rate is below ~3/n (95%). The family n is printed by the test.
- SymPy-off re-run is required after code (PP-09). Windows CI is NOT MEASURED here.

## 3. Smallest change that tests it
PR-A only: add `narrow_citation_span(source, quote)` in `scripts/reason_engine.py`; use it from `_citation` (and event citations when a quote/excerpt is present); generated family tests in `scripts/reason_engine_tests.py`. No keyword lists, no corpus strings, no item-specific rules. PR-B (retrieve choosing a sentence from the question; chat/answer_policy wiring) is out of scope.

## 4. How it could fool us
A helper that always returns the quote would pass leak checks and fail verbatim-sentence binding. A helper that returns the whole source would pass verbatim checks and fail leak checks. Tests therefore assert both: neighbours absent, and the supporting sentence/clause present as a source slice. Left-edge Cf must not be treated as a terminator or stripped by a custom Cf strip.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
