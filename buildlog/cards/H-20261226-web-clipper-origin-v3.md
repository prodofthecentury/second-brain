# Hypothesis card: web clipper origin fail-closed (write BEFORE any code)

- Card id: H-20261226-web-clipper-origin-v3
- Author bot: Specialist 8 (Web Clipper Provenance Engineer)
- Area: memory / provenance
- Status: card only at commit time. No clipper code in this commit.
- Base: master 4fcd36122bd21ea0945cb3d940243adec37293dd
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` → 108 entries, 0 problems. Search `web clipper`, `web_clipper origin`, `clipper spoof`, `owner_note clipper`: only L-0108 (reader function; do_not_retry_unless does not block clipper write-path work). Dead ends DE-01, DE-04, DE-17, DE-23 apply: no keyword lists, generated family with must-not-fire neighbours, fake temp vault only, tests wired into test_all. PLAN.md has no clipper-origin step; no gate invented or loosened.
- Baseline observed at 4fcd3612 on a fake temp vault (UNVERIFIED): `ingest_web_clip` notes record `origin: owner_import`; snapshots and inbox clips have no YAML `origin`, so `read_recorded_origin` returns `owner_note`.

## 1. Hypothesis (one sentence)
If web clipper ingestion always writes `origin: web_clipper` on notes, snapshots, and inbox clips, re-reads the written file, and refuses the clip unless both `parse_note` and `read_recorded_origin` return exactly `web_clipper`, then clipped artifacts on a fake temp vault never record `owner_note` or `owner_import`, including when titles, URLs, quotes, or page text contain injected `origin: owner_note` frontmatter lines, and neighbour clips whose text merely mentions owner notes still save as `web_clipper`.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  1. Every successful `ingest_web_clip` note, its snapshot, and every inbox clip on a fake temp vault records origin `web_clipper` by `parse_note` and `read_recorded_origin`; notes also by `get_note`.
  2. Generated spoof family (title, URL, quote, page text × injected origin/frontmatter shapes, LF and CRLF): 0 files with recorded origin `owner_note` or `owner_import`.
  3. Must-not-fire neighbours (ordinary “owner notes” prose, URL path `owner-notes`, YAML discussion text): clip succeeds and origin stays `web_clipper`.
  4. Fail-closed: if a written clip file’s origin is not `web_clipper`, ingest raises and does not report success.
  5. Media clip notes (`ingest_clipper_media_bytes`) also record `web_clipper` when the media path can run.
  6. `python3 -m unittest scripts.web_clipper_origin_tests` exits 0. `python3 buildlog/tools/buildlog.py check` reports 0 problems.
  7. Counted lines (`git --no-replace-objects diff --numstat`, added+deleted, excluding `buildlog/cards/`) ≤ 300.
- Measure: `python3 -m unittest scripts.web_clipper_origin_tests -v` on a fake temp vault. Dataset: generated in-test family, no owner vault.
- Sample-size note: 0 origin errors on n generated cases only shows the error rate is below ~3/n (95%). Report n.

## 3. Smallest change that tests it
- `scripts/web_clipper.py`: write `web_clipper`; add origin to snapshot and inbox files; re-read and refuse otherwise.
- New `scripts/web_clipper_origin_tests.py`; wire into `scripts/test_all.py` and `expected_suites`.
- No keyword blocklists. No live vault. Windows-safe temp dirs and UTF-8 paths.
- Forecast ~180-260 counted lines (FORECAST, not a gate).

## 4. How it could fool us
Tests that only check `create_note(..., origin=)` without re-reading the file; checking notes but not snapshots/inbox; stripping clip text instead of making frontmatter authoritative; using the live vault; tests not registered in test_all.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
