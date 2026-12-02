---
name: UI/UX Pro Max skill, reusable pieces (not vendored)
description: Licence and structured metadata for nextlevelbuilder/ui-ux-pro-max-skill, and how a reviewed subset could be imported as a skill pack without copying the upstream tree into this repo.
claim_status: supported
pack: resources-backfill-2026-12
---

# UI/UX Pro Max skill, reusable pieces (not vendored)

## What was opened
- GitHub repository: https://github.com/nextlevelbuilder/ui-ux-pro-max-skill (default branch `main`). Everything below was read at `main` commit `ec5971151a78040215a1611fc019b62cdef9e2da` (committer date 2 Dec 2026 13:06 UTC, which is 3 Dec 2026 02:06 NZDT).
- `LICENSE` is the MIT License, "Copyright (c) 2024 Next Level Builder". GitHub's licence field, `skill.json`, and the README's licence section also say MIT. That statement covers the repository's own licence file only (see the caveat on bundled third-party data below).
- `skill.json` reports `version` 2.15.0 and `license` MIT, and gives this description string:

> "AI-powered design intelligence with 80 UI styles, 194 color palettes, 74 font pairings, 141 UX guidelines, and 25 chart types across 22 tech stacks."

## Counts re-read from the data files at that commit
- `src/ui-ux-pro-max/data/styles.csv` has 89 data rows. `catalog-summary.json` in the same folder splits them as 80 searchable, 51 active, 29 supplemental, 9 deprecated. So the "80 UI styles" in `skill.json` is the searchable count; the README feature list says "80 Searchable UI Styles (51 active)".
- `colors.csv` 194 rows, `typography.csv` 74 rows, `ux-guidelines.csv` 141 rows, `charts.csv` 25 rows, `products.csv` 194 rows, and `ui-reasoning.csv` 194 rows. These match the palette, font-pairing, guideline, and chart counts in `skill.json`.
- Stacks: `data/stacks/` holds 23 CSV files, `catalog-summary.json` lists 23 stacks, but `skill.json` and the README feature list say 22 tech stacks. This pack does not resolve that one-off difference and does not use either number as a firm count.
- The README badge labelled "194 Reasoning Rules" matches the 194 rows in `ui-reasoning.csv`, and the README says its 194 colour palettes are aligned 1:1 with 194 product types. An earlier draft of this pack called the badge a mismatch with `skill.json`; that was wrong, because the badge counts reasoning rules and `skill.json` counts palettes, and both are 194.
- Row counts are CSV data rows excluding the header line. They are file contents at that commit, not a claim about how well the rules work.

## What is reusable for this brain
- A compact set of UI and UX rules, palettes, and typography pairings could be imported, after owner and Overseer review, through `scripts/skill_pack_importer.py`, so that connected coding agents start from specific design guidance instead of generic layouts.
- The MIT licence allows use, copy, modification, and distribution if the copyright and permission notice are kept. A pack should preserve that notice.
- The repository also contains installer / multi-harness wiring (the README describes an npm-based installer package, `ui-ux-pro-max-cli`; there are nine translated READMEs, a `cli/` folder, and `gallery/` and `preview/` folders). That installer is not required for a Second Brain pack and is not vendored here.

## Caveats
- The data folder also holds files derived from third-party sources, named `google-fonts.csv`, `google-font-licenses.json`, and `phosphor-icons-upstream.json`. Their licences were not examined in this pass, so any import must exclude them or check them first. The MIT notice above is for the repository's own `LICENSE` only.
- The README, `skill.json`, and `catalog-summary.json` are the maintainer's own descriptions. Whether the rules are good design advice was not tested.

## What this chunk does not do
- It does not copy skill rule files, palettes, or substantial README body into this repo.
- It does not claim that using the skill will improve first-build quality on hermes3:3b. That would need a later comparison, which has not been run.

Status: supported (repository licence, `skill.json`, README, and data-file row counts as read on 3 Dec 2026 NZDT at the commit named above).
