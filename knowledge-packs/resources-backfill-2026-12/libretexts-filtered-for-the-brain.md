---
name: Common Pile LibreTexts (filtered), for a later laptop pack
description: Licence, size, and a proposed use of the filtered LibreTexts textbook dump as vault knowledge after a Stack Exchange pilot.
claim_status: supported
pack: resources-backfill-2026-12
---

# Common Pile LibreTexts (filtered), for a later laptop pack

## What the dataset card states
- Hugging Face dataset: `common-pile/libretexts_filtered`. The card describes this as the filtered Common Pile variant of LibreTexts; a raw variant is pointed to separately.
- The Description says LibreTexts is a catalogue of over 3,000 open-access textbooks, and that the collectors kept sections whose licence statement was public domain, CC BY, CC BY-SA, or the GNU Free Documentation License, then extracted plaintext from the hosted HTML. "over 3,000" is the card's figure for the catalogue, not the number of rows in this dump.
- Per-document licence information is in `metadata.license`. The first viewer row (author `Illustrative Mathematics`, title "1.1.2: Corresponding Parts and Scale Factors") carried a CC BY 4.0 URL; that is one example, not a licence for the whole set.
- Dataset Statistics table: 40,049 documents and 3.6 UTF-8 GB. The Hub page's "Number of rows" field also showed 40,049 (same as the table) and its "Total file size" field showed 115 MB.
- The card cites the same Common Pile paper, arXiv:2506.05209, and repeats the licence-labelling caveat.

> "We extract plaintext from these textbook sections directly from the HTML pages hosted on the LibreTexts website."

## How this brain could use it
- As a second knowledge pack, after a Stack Exchange pilot, if that pilot actually improves grounded answers. Import into a laptop or throwaway vault, not into the public git tree.
- Keep title, URL, author, and `metadata.license` on each atom. Prefer science, maths, and engineering bookshelves that match the owner's work; a subject filter is still to be designed and is unmeasured.
- This is retrieval knowledge, not a fine-tuning set.

## Caveats
- The card's 3.6 UTF-8 GB and the Hub's own size fields do not agree. The Hub dataset-viewer size endpoint (read 3 Dec 2026 NZDT, not partial) reports 115,037,937 bytes of original files and 386,771,581 bytes in memory for this dataset. This pack does not resolve that gap, so the real text size is unmeasured until a download is measured; do not assume it is either small or large for a 16 GB machine.
- The 115 MB figure is the Hub page's "Total file size" (hosted files), not the card's UTF-8 text total (3.6 GB). Do not treat those as the same quantity.
- A subject filter should be decided before import regardless.
- Nothing here is a measurement of hermes3:3b.

Status: supported (dataset card and Hub metadata only).
