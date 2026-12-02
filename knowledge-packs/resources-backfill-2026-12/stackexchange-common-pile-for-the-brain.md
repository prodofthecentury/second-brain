---
name: Common Pile Stack Exchange, for a later laptop pack
description: How the Common Pile Stack Exchange dump is licensed and sized, and how a site-filtered pilot could be used as vault knowledge without ingesting the full corpus or any benchmark answers.
claim_status: supported
pack: resources-backfill-2026-12
---

# Common Pile Stack Exchange, for a later laptop pack

## What the dataset card states
- Hugging Face dataset: `common-pile/stackexchange` (the "raw" Common Pile Stack Exchange dump). A filtered training-oriented variant exists separately as `common-pile/stackexchange_filtered`; this chunk is about the raw card.
- Each example is one question together with its comments, answers, and comments on answers. Answers are ordered by vote, except that an accepted answer is placed first (dataset card, Description).
- Per-document licence text is stored in the `license` entry of each example's `metadata` field (dataset card, Description). The first rows shown in the dataset viewer (from `3dprinting.meta.stackexchange.com`) carried Creative Commons Attribution-ShareAlike 3.0 and 4.0 URLs; that is a sample, not a count of licences. The card's "License Issues" section warns that licence labels can be wrong.
- Dataset Statistics table on the card: 33,415,400 documents and 103.7 UTF-8 GB. The Hub page's "Total file size" field showed 39.2 GB (hosted files, a different quantity from the UTF-8 total). The page also showed other row counts that do not match the table (an estimate of about 30.4 million rows, and 1,258,633 rows in a first-5 GB viewer); those are recorded in `docs/citation-notes-resources-backfill-2026-12.md` and are not used as the document count here.
- The card cites Kandpal et al., arXiv:2506.05209 (*The Common Pile v0.1*).
- Files on the Hub are sharded by Stack Exchange site (top-level directories such as `electronics.stackexchange.com/documents/`). A listing of the dataset siblings (835 file entries) on 3 Dec 2026 NZDT included separate directories for `electronics`, `mechanics`, `diy`, `engineering`, `arduino`, `robotics`, and `materials` (and also `reverseengineering`, which should stay out of a defensive pack). The sibling API entries had no file sizes. The Hub tree API gives 568,802,285 B for the seven named site directories, or 574,042,500 B with their `.meta` directories (sum of per-directory sizes).

> "Per-document license information is available in the `license` entry of the `metadata` field of each example."

## How this brain could use it
- As a knowledge pack of a chosen set of sites (electronics, mechanics, DIY, engineering, Arduino, robotics, materials), imported into a throwaway or laptop vault with `scripts/skill_pack_importer.py`, not copied wholesale into the public repo.
- Keep authors, URLs, and the per-document licence on every atom so attribution and share-alike obligations can be met.
- Do not put this text into training of hermes3:3b. It is retrieval knowledge, after owner review.
- Do not include meta-sites, off-topic sites, or `reverseengineering.stackexchange.com` in the first pilot.

## Caveats
- The full dump is far larger than a 16 GB laptop should hold in working memory; a site filter is required. The hosted size of the seven named sites is 568,802,285 B (574,042,500 B with `.meta` files) from the Hub tree API; the size after conversion to atoms is unmeasured.
- Licence laundering is a stated limitation of the Common Pile cards. A pack importer should carry the metadata licence through and drop rows with missing or NC/ND licences if any appear.
- Nothing here is a measurement of hermes3:3b.

Status: supported (claims are about the dataset card and a Hub file listing, not about this repo's runtime).
