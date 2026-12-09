# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-unified-mmap-memory
- Author bot: Cursor cloud agent
- Area: memory
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` (75 entries, 0 problems). `search memory`, `search vector`, `search mmap`, `search ssd`. No mmap or SSD entry. Memory hits that bind this card: L-0003 (never call a memory answer verified; verbatim span only, at most supported), L-0021 / DE-08 (cosine may rank candidates, never dedupe or drop), L-0020 / DE-07 (do not call the 3B as a judge), DE-17 (no live vault). Plasticity Magnitude (the memory project) was not in the ledger.

## 1. Hypothesis (one sentence)
If fake notes live in one file on disk and the laptop path reads that file through mmap (the default) while a second path keeps a RAM index only when asked, then a generated family round-trips each note's exact text, the stored vector finds that same note, a lookalike vector does not fire a different note, two notes with the same vector are both kept, and neither path opens a socket.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - Default backend is `mmap` when `BRAIN_MEMORY_BACKEND` is unset. `server` is opt-in. Any other value fails closed.
  - Generated family (seeded geometry, not a keyword list): get-by-id text equals the stored text byte for byte; querying that note's vector returns that id and text; a near vector on the same axis returns that id; a flat vector and a reversed vector return no hit; a second id with the same vector is kept.
  - mmap path: file starts with the store magic, the file is mapped, and the returned text is bytes in that map. Server path: vectors are held in a RAM index (bucket count > 0) and the file is not mapped. Family hit lists match across the two paths.
  - Returned label is `supported` only. No `verified` flag comes back, even if a caller tries to store one.
  - Temp directory only. No live vault, no network, no online model, no new dependency.
- Measure: `python3 scripts/unified_memory_tests.py` (dataset hash: sha256 printed by that command; synthetic rows only).
- Sample-size note: the family proves those constructed rows only. It is not recall@5 on the owner's notes and it is not a Step 6 exit (H5, H6).
- Not a SymPy routing change. Both SymPy modes are not a gate for this card.

## 3. Smallest change that tests it
One new store module, one generated family test, this card. The old chroma/json recall path stays as it is. Aim under ~300 changed lines besides the ledger append. No keyword lists, no corpus strings, no item-specific rules.

## 4. How it could fool us
- Passing a hand-picked example and calling it a family (the family is generated from a seed and axis geometry).
- Treating cosine rank as a reason to drop a note (the duplicate-vector case must keep both).
- Calling the RAM index "a server" while it dials the network (a socket opened during the run fails the gate).
- Pointing the test at the real vault, or flipping everyday recall onto this file without a measured copy of the owner's notes.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
