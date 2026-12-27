# Hypothesis card: opt-in `buildlog.py search --packs` over knowledge packs (v4)

- Card id: H-20261226-buildlog-search-packs-v4
- Author bot: Specialist 6 (Buildlog Search Packs Engineer)
- Area: packs
- Base: master `4fcd36122bd21ea0945cb3d940243adec37293dd`. This card is committed alone, before any code.
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` → `108 entries, 0 problems`. `search packs` / `search pack` / `search buildlog search` found no ledger row that adds `--packs` to `buildlog.py search`. An unmerged branch `cursor/packs-opt-in-search-8492` (card H-20261224-packs-opt-in-search) walked packs with `rglob`, followed links, and tested against committed pack strings; that design is not on master. Dead-ends: DE-04, DE-18, DE-21, DE-22, DE-23. Patterns: PP-04, PP-06, PP-10. PLAN.md Step 9 needs pack retrieval labelled never `verified`; this card does not invent or loosen a PLAN gate.

## 1. Hypothesis (one sentence)
If `buildlog.py search` gains an opt-in `--packs` flag that searches only the repo `knowledge-packs/` tree, refuses path traversal and symlinks/junctions, ranks hits deterministically, and leaves default `search` (flag omitted) byte-identical, then a dedicated fake-temp suite passes with 0 leaked outside-root reads, 0 default-search diffs, and clean CLI exit codes, and `buildlog.py check` stays at 0 problems.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard: default `search` with `--packs` omitted keeps stdout, stderr and rc identical to master 4fcd3612 for `ledger`, `packs`, `pack`, a no-hit token, and bare `search` (usage rc 2).
- Hard: `search --packs WORD...` prints ledger hits first (same as default), then pack hits ranked by score desc, then posix relative path asc. Score = sum of case-insensitive occurrence counts of each query word. Every pack line is labelled as a pack reference, never a ledger verdict.
- Hard: `--packs` with no query words → rc 2. Missing, non-directory, symlink/junction packs root, any symlink/junction under the root, or any resolved path outside the packs root → rc 1, no pack file contents printed. Query words are never opened as paths.
- Hard: new suite `scripts/buildlog_packs_search_tests.py` uses only fake trees under `tempfile` (no real vault, no committed pack corpus strings as oracles). Generated family: random tokens, must-fire pack files, must-not-fire neighbours (wrong suffix, token only in ledger, token only outside root). Windows-safe: `pathlib`/`tempfile`, UTF-8, symlink or NTFS junction fallback. Suite wired into `scripts/test_all.py` and the suite-id pin.
- Hard: `python3 buildlog/tools/buildlog.py check` rc 0. Counted lines = `git diff --numstat` added+deleted excluding `buildlog/cards/` ≤ 300.
- Measure: `python3 -m unittest scripts.buildlog_packs_search_tests -v` and `python3 buildlog/tools/buildlog.py check`. Sample-size: 0 failures on n generated cases only shows the miss rate is below ~3/n (95%). Windows CI is NOT MEASURED until it runs.

## 3. Smallest change that tests it
`buildlog/tools/buildlog.py` (flag parse, safe walk, rank, exit codes). New `scripts/buildlog_packs_search_tests.py`. Tiny `test_all.py` + suite-pin lines. No keyword lists. No env override of the packs root (tests copy the tool into a fake repo tree).

## 4. How it could fool us
A suite that reads real `knowledge-packs/` would pass without proving isolation. Tests therefore build packs only in temp dirs. Following `rglob` would hide symlink escapes (DE-18). Ranking by filesystem order would flake on Windows. Treating query words as paths would re-open traversal.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
