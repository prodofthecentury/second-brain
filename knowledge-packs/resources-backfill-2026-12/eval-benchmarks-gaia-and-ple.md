---
name: GAIA and PLE are eval sets, not vault knowledge
description: Licence, size, and constraints for two shared benchmarks, and why their answers must stay out of the brain.
claim_status: supported
pack: resources-backfill-2026-12
---

# GAIA and PLE are eval sets, not vault knowledge

## GAIA (`gaia-benchmark/GAIA`)
- The card describes GAIA as a benchmark for models with tools, prompting, or search, and says it is "made of more than 450 non-trivial question with an unambiguous answer", split into three levels, each with a public dev / validation set and a test set whose answers are private (GAIA dataset card). "more than 450" is the card's wording, not a counted total in this pack.
- The card is gated "to prevent bots from scraping the dataset" and asks readers not to reshare the validation or test set in a crawlable format.
- The Hub page's "Total file size" field showed 110 MB. API tags include arXiv:2311.12983 and size category `n<1K`. Neither the card text nor the API card data states a licence for GAIA.
- Use later, if at all, as a sealed evaluation, not as atoms in the vault. Copying answers into memory would make any later score meaningless. The tasks assume tooling that hermes3:3b on a CPU laptop may not have; whether a subset can run here is unmeasured.

## PLE (`google/physical-engineerings-last-exam`)
- The card describes a public development set of 29 tasks from an 85-task Physical-Engineering's Last Exam, built by licensed engineers in four disciplines. The discipline table lists benchmark / dev counts: structural 10 / 4, civil 18 / 9, electrical 27 / 9, mechanical 30 / 7. Those four pairs sum to 85 and 29, which matches the stated totals (arithmetic check only).
- Every task has a 6-hour agent time limit and no internet beyond model API calls, and is graded on a 0 to 1 scale. The card classifies the 29 dev tasks as 12 `checks`, 14 `rubric`, and 3 `checks-judge` (12 + 14 + 3 = 29).
- Licence on the card: Creative Commons Attribution 4.0 International (CC BY 4.0) for the dev tasks. The dataset is gated, and the access form asks requesters to agree not to train, fine-tune or distill any model on it, not to expose it to a model or agent while that model is being evaluated on PLE, and not to redistribute or publicly repost it (API `extra_gated_fields`). The Hub page's "Total file size" field showed 956 MB. Paper: arXiv:2610.30537.
- The leaderboard text says a model's score is its mean reward over the 29 dev tasks, and that the results they report average 3 runs. No leaderboard number is copied here.
- This is not a realistic run-now eval for hermes3:3b on a 16 GB CPU laptop (6-hour tasks, CAD/BIM or simulation workspaces). Do not ingest answers, workspaces, or rubrics into the vault. Keep it as a possible later sealed eval on a more capable machine.

## Shared rule
- Benchmark questions with published or hidden answers stay out of knowledge packs. That is a process rule for this repo, not a claim from either paper.

Status: supported (dataset cards as read on 3 Dec 2026 NZDT).
