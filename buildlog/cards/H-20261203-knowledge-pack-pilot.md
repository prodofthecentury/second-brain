# Hypothesis card (one page max; written BEFORE any code)

- Card id: H-20261203-knowledge-pack-pilot
- Author bot: secondbrain datasets (Grok Bot executor), on the owner's 3 Dec 2026 approval of the pilot (answers OQ-8)
- Area: packs (PLAN Step 9, first slice: ingestion only)
- Prior attempts checked: `python buildlog/tools/buildlog.py search pack` and `search import` -> no knowledge-pack or dataset-import entries (hits are L-0012, L-0034, L-0039, unrelated). Dead-ends checked: DE-03 (word overlap is never verification), DE-08 (no cosine dedupe), DE-10, DE-14.

## Owner decision recorded here (OQ-8)
Subject list: electronics / batteries / motor control; mechanical and fabrication; DIY and workshop; engineering; physics and maths; general knowledge.
Sources approved for the pilot: `common-pile/stackexchange` (electronics, diy, mechanics, engineering, robotics, arduino, 3dprinting, materials, woodworking, sustainability, chemistry; physics deferred, 337 MB gz), `common-pile/libretexts_filtered`, `wikimedia/wikipedia` config `20231101.simple`. Pinned revisions, file sha256s and licences: `knowledge-packs/sources.json`.

## 1. Hypothesis (one sentence)
If we add a manifest-pinned, sha256-checked, quarantine-only importer (`scripts/knowledge_pack_importer.py`), then every chunk it writes into `<vault>/sources/knowledge-packs/<pack>/` is a byte-exact span of its source document carrying licence, URL, authors and HF revision, with 0 writes outside that folder, 0 chunks marked verified/accepted, and 0 dataset text in the repo.

## 2. Gates (fixed now; these are PR gates for the ingestion slice. The PLAN Step 9 exit gates stay as written and are NOT claimed by this card)
- G1 verbatim: for 100% of written chunks, `source_text[start:end] == chunk_body` (offsets in frontmatter). Any mismatch = FAILED.
- G2 provenance: 0 chunks missing `license`, `url`, `dataset`, `revision`, `file`, `doc_id`.
- G3 fail closed: a sha256 mismatch on a full-file import aborts with a non-zero exit and writes 0 files (unit test).
- G4 containment: 0 files written outside `<vault>/sources/knowledge-packs/<pack>/` (unit test); refuses a symlinked target.
- G5 quarantine: 100% of chunks `review_status: "quarantined"`, `trust: "supported-max"`; 0 `verified`.
- G6 idempotent: a second identical run writes 0 new files.
- G7 no bulk text in git: `git diff --stat master...HEAD` touches no `brain/` path and no file > 30 KB.
- Measure: `python -m unittest scripts/knowledge_pack_importer_tests.py` and the box sample run `python scripts/knowledge_pack_importer.py --vault <tmp-copy> --sample 200` (dataset hash = the pinned sha256s in `knowledge-packs/sources.json`).
- Sample-size note (H5): a sample of n chunks with 0 G1 failures only bounds the per-chunk error below ~3/n. Sample mode streams partial files and CANNOT verify sha256; its output is labelled `sha256_verified: false`. Full-file runs verify first.
- NOT MEASURED here (H7): retrieval recall on an owner-approved pack question set, laptop latency, Red-team sign-off. Those are the Step 9 exit gates and need the owner question set and the laptop.

## 3. Smallest change that tests it
PR A (this card, `knowledge-packs/sources.json`, `knowledge-packs/ATTRIBUTION.md`, README). PR B: `scripts/knowledge_pack_importer.py` (stdlib only; Wikipedia parquet needs optional `pyarrow`), `scripts/knowledge_pack_importer_tests.py`, one `scripts/test_all.py` suite row, a ledger entry. Filtering is generic (min/max length, paragraph chunking); no keyword lists, no topic rules.

## 4. How it could fool us
A sample run passing G1 while full files differ (sample is unhashed: label it); offsets computed on normalised text instead of raw (G1 compares raw); writing outside the pack folder via a crafted doc id (ids are slugged + hashed; G4 test); "supported" leaking into "verified" downstream (G5 only covers this importer).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
