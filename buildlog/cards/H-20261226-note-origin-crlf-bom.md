# Hypothesis card: preserve CRLF and UTF-8 BOM on note-origin read/write

- Card id: H-20261226-note-origin-crlf-bom
- Author bot: Specialist 3 (Note-Origin CRLF & UTF-8 BOM Preservation Engineer)
- Area: memory
- Base: master 4fcd36122bd21ea0945cb3d940243adec37293dd
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 108 entries, 0 problems. Search "CRLF BOM notes", "note origin", "notes_store", "line ending": L-0108 covers the inert reader, not on-disk encoding. Dead-ends DE-01, DE-04, DE-22, DE-23 apply: no keyword lists, generated family with must-not-fire neighbours, no host PATH in commands, commands actually run. PLAN.md has no encoding step; no gate is invented or loosened. Open PR #198 (A1a-2a) wires the reader; this card does not wire it and does not edit A1a-2a.

## 1. Hypothesis
If notes_store strips a leading UTF-8 BOM only for parse/origin reading, and `update_note` rewrites with the original file's BOM presence and newline style (`\r\n` vs `\n`), then on a generated fake-vault family every Windows CRLF note and UTF-8 BOM note keeps those exact bytes after update, frontmatter title/origin stay intact, and LF notes without a BOM stay LF without a BOM.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard: generated family `{BOM, no BOM} x {LF, CRLF} x {owner_note, owner_import, agent_capture, web_clipper}` (n=16): `get_note` origin equals the planted origin; after `update_note`, on-disk bytes keep the original leading BOM (present iff it was present) and the original newline style (CRLF iff the original contained `\r\n`); planted origin and title still parse from the updated bytes.
- Hard: must-not-fire neighbours: a new `create_note` file is LF with no BOM; an LF note with no BOM stays that way after update; a BOM that appears only in the body does not add a leading file BOM; `read_recorded_origin("\ufeffowner_note")` stays unknown (BOM inside a value is not a file BOM).
- Hard: `parse_note` and `read_recorded_origin` return the planted origin on BOM and CRLF frontmatter notes (today BOM notes fail `split_frontmatter` because U+FEFF is not whitespace).
- Hard: T06 neighbour for `bom_owner_note` is updated so a hidden `agent_capture` line reads `agent_capture` once the reader strips a leading file BOM; other reader tests stay green.
- Hard: counted lines (`git --no-replace-objects diff --numstat master...HEAD`, added+deleted, excluding `buildlog/cards/`) <= 300.
- Measure: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest scripts.note_origin_encoding_tests scripts.note_origin_reader_tests -v` and `python3 buildlog/tools/buildlog.py check`. Fake temp vaults only; `BRAIN_VAULT_DIR` set to that temp vault. Windows-safe names (no `:`); `Path.resolve()`.
- Sample-size note: 0 errors on n=16 family rows only shows the error rate is below ~3/16 (~19%) at 95%. Neighbours are extra, not a larger family.

## 3. Smallest change that tests it
- `scripts/notes_store.py`: leading-BOM strip for `parse_note` / `read_recorded_origin`; decode with `utf-8-sig` at note byte reads; `render_note(..., newline=)`; `update_note` preserves original BOM and newline. `create_note` stays LF, no BOM.
- `scripts/note_origin_encoding_tests.py`: new dedicated tests.
- `scripts/note_origin_reader_tests.py`: T06 `bom_owner_note` neighbour only.
- `scripts/test_all.py` and `scripts/system_safety_tests.py`: register the new suite so CI runs it.
- No keyword lists, no corpus strings, no item-specific rules. Do not call `read_recorded_origin` from product code (A1a-1 T07).

## 4. How it could fool us
Tests that only check decoded text would miss a dropped BOM or CRLF->LF rewrite. Tests that rewrite with the same helper they assert would hide a mismatch. Live-vault reads would not be this family. Passing reader tests without the T06 neighbour change would hide a BOM-strip that never ran.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
