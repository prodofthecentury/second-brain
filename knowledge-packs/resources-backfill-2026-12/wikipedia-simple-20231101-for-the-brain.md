---
name: Simple English Wikipedia (20231101.simple), for a later laptop pack
description: Size and licence tags for the Simple English Wikipedia config of wikimedia/wikipedia, and why only that config is a candidate pack for this laptop.
claim_status: supported
pack: resources-backfill-2026-12
---

# Simple English Wikipedia (20231101.simple), for a later laptop pack

## What the dataset card and API state
- Hugging Face dataset: `wikimedia/wikipedia`. Language dumps are separate configs named by dump date and language code. The Simple English Wikipedia config in `cardData.dataset_info` is `20231101.simple`.
- For `20231101.simple`, `dataset_info` reports a single `train` split with 241,787 examples, `download_size` 156,885,218 bytes, and `dataset_size` 291,254,232 bytes (API read 3 Dec 2026 NZDT). Those are the config totals, not a hand count of articles on simple.wikipedia.org today.
- For comparison, the same API object reports `20231101.en` at 6,407,814 examples, `download_size` 11,630,929,031 bytes, and `dataset_size` 20,200,062,385 bytes. The card's visualization text says "6.4 million samples in the `20231101.en` split", which matches 6,407,814 when rounded to one decimal place in millions. That English dump is not a candidate for this laptop pack.
- Fields are `id`, `url`, `title`, and `text`. The card's example instance uses a `simple.wikipedia.org` URL.
- API `cardData.license` lists `cc-by-sa-3.0` and `gfdl`. The card section headed "Licensing Information" says that all original textual content is licensed under the GNU Free Documentation License (GFDL) and the Creative Commons Attribution-Share-Alike 3.0 License; that some text may be available only under the Creative Commons licence; that text by some authors may be released under additional licences or into the public domain; and it points to the Wikimedia dumps legal page. This chunk does not compare that with Wikimedia's current site footer.

## How this brain could use it
- As a third, smaller reference pack (Simple English only), after Stack Exchange and LibreTexts, if those pilots improve grounded answers.
- Keep `title` and `url` on every atom so attribution is possible under a share-alike licence.
- Do not ingest `20231101.en` or other large language dumps onto the 16 GB laptop as a first step.

## Caveats
- Dump date is 1 November 2023 in the config name; the live Simple English Wikipedia will have moved on.
- Licence tags and current Wikimedia terms may differ; that is unresolved here.
- Nothing here is a measurement of hermes3:3b.

Status: supported (Hugging Face dataset API `dataset_info` and card, 3 Dec 2026 NZDT).
