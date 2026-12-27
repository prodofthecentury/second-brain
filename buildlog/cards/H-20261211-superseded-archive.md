# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261211-superseded-archive
- Author bot: Cursor cloud agent
- Area: memory
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on master 6ab91f7 (93 entries, 0 problems). `python3 buildlog/tools/buildlog.py search superseded archive fact note` hit only L-0078 (unrelated docs note). `search cosine dedupe` hit L-0021 (FAILED; never dedupe or drop by cosine). `search supersession history archive` hit nothing. OQ-2 default is always ask (11 Dec 2026 owner decision: superseded facts and notes move to a compressed history layer and are never deleted). Dead-ends checked: DE-08, DE-20. `scripts/archive_manifest_canary.py` is the refinery capture canary and is not used. No HALT file.

## 1. Hypothesis (one sentence)
If a verbatim fact span or a whole note version moves only when `owner_approved is True` into a deflated zip with a sidecar manifest, and retrieval skips that directory unless `include_history is True`, then on the generated 8-note family the kept span and the must-not-fire neighbour stay byte-for-byte, the archived bytes restore equal to their sha256, and a missing approval changes nothing.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - G1. `owner_approved` must be exactly `True`. `False`, `None`, `"yes"` and `1` raise `ArchiveError`, leave the note bytes unchanged, and create no archive directory.
  - G2. Fact archive is a byte span (PP-03). On the n=8 family only that span leaves the note. The kept span and the neighbour stay. The neighbour shares the drop's `D{token}` prefix and must not move (DE-08: no cosine, no similarity).
  - G3. Browse reads the manifest only (zip constructor not called) and each row has `path`, `original_hash`, `date_moved`, `superseded_by`. Members use ZIP_DEFLATED.
  - G4. `restore_bytes` equals the original span or note-version bytes, and sha256 matches. A `café` span is restored as those UTF-8 bytes.
  - G5. Default search and `filter_retrieval_paths` skip `superseded-archive`. `include_history=True` returns the archived bytes. The query text `history` does not open the zip. Any other `include_history` value raises.
  - G6. No delete/remove/purge/discard/unlink function. A note-version move drops that path from the main tree only after the zip readback matches; a sibling note stays; restore still returns the original bytes.
  - G7. The same family summary in SymPy mode `natural` and with `sympy` import blocked (`off`). Source has no sympy, cosine, or embed use.
  - G8. A root that resolves to `vault-path.txt`, or a parent of that path, raises and writes nothing. Tests use `TemporaryDirectory` only.
  - G9. If `os.replace` fails, `ArchiveError` is raised and the note bytes stay. The span is still in the zip (no loss). PP-10: a failed check stops the move.
  - G10. `scripts/superseded_archive.py` plus `scripts/superseded_archive_tests.py` are at most 300 lines together (DE-20 cap, fixed here).
- Measure: `python3 -m unittest scripts.superseded_archive_tests -v`
- Dataset: seed `20261211`, i=0..7, `token = sha256("20261211:{i}")[:8]`, body = `K{token} current {i}\n` + `D{token} outdated {i}\n` + `D{token} current {i}\n`. sha256 `a8d928ee9f6097966ce68075151055377da878294ec53dc904c83328da0ae415` (488 bytes).
- Sample-size note: 0 errors on n=8 only shows the error rate is below about 3/8 (37.5%) at 95%. Not a vault-wide rate. No live vault is measured.
- Not a gate: registration in `scripts/test_all.py`. That list is pinned by `scripts/system_safety_tests.py`. This card does not edit it, and does not claim CI runs this file (DE-23: the command above is the measure; it is not a CI path). No mutant command is recorded, because none is run on this card.
- Known limit, not a proof: a crash after the manifest append and before the note rewrite leaves the span in both places. Resolving `vault-path.txt` lstats that path. Zero-touch strace is not a gate.

## 3. Smallest change that tests it
New `scripts/superseded_archive.py` and `scripts/superseded_archive_tests.py`. No edit to `scripts/lexical_store.py` or `scripts/archive_manifest_canary.py`. No ledger row. The family above is the generated test, with the shared-prefix neighbour as the must-not-fire case, run in both SymPy modes.

## 4. How it could fool us
- Dropping the neighbour and only checking the archived hash.
- Treating a truthy approval string as approval.
- Reading the manifest text and calling that a history search.
- Naming the function something other than delete while discarding bytes that are not in the zip.
- Running on the real vault. The pointer guard is a refusal, not permission to move real files.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. This PR does not add a ledger row.

## 6. Question for the Overseer
When, if ever, may the shipped brain move files in the real vault? This code refuses a path that resolves to `vault-path.txt` (or a parent of it) and will not move anything unless the caller passes `owner_approved=True`. OQ-2 stays "always ask". This PR does not answer that the real vault is in scope, and it does not move any real-vault file.
