# Design addendum: unused resources backfill (December 2026)

Status: DRAFT. Nothing in this addendum is a measured result of this repo. Every test below is a proposal. No code, gate, allowlist, or ledger entry is changed by this file. It extends, and does not repeat, `docs/research-papers-design-memo-2026-12.md` (on `master` as of merge commit `236daad9`, from PR #36) and `docs/learning-and-memory-design-synthesis.md`.

The brain runs hermes3:3b on a CPU laptop with 16 GB RAM. Training, frontier APIs, 6-hour agent benches, and offensive material are out of scope.

Companion pack: `knowledge-packs/resources-backfill-2026-12/`. Figures used below are sourced in `docs/citation-notes-resources-backfill-2026-12.md`.

## Ideas

### I-B1 Site-filtered Stack Exchange pack, laptop vault only

- Sources: `common-pile/stackexchange` dataset card (Dataset Statistics: 33,415,400 documents, 103.7 UTF-8 GB; hosted "Total file size" 39.2 GB; per-document `metadata.license`); Hub sibling listing with per-site shards. The owner approved setting up a pilot pack from Stack Exchange, LibreTexts and Simple English Wikipedia (datasets chat, 3 Dec 2026 03:38 NZDT; checked by the Overseer). That is not approval to promote any chunk into the live vault, and it does not cover the UI/UX skill pack.
- Mechanism: download only chosen site directories (electronics, mechanics, DIY, engineering, Arduino, robotics, materials; no meta sites, no `reverseengineering`), keep URL, authors, and licence on each record, convert accepted or high-vote answers into short atoms, and import into a throwaway or laptop vault with `scripts/skill_pack_importer.py`. The public git repo stores the importer notes, not the dump.
- Maps to: `scripts/skill_pack_importer.py`; owner subject list (OQ-8); `buildlog/PLAN.md` knowledge-pack step (a pack is gated on a later brain-vs-no-brain comparison). No change to the reasoning engine.
- Laptop cost: the site-filtered hosted size is 568,802,285 B for the seven named sites, or 574,042,500 B with their `.meta` files (Hub tree API; sibling listings have no sizes). The full dump is 39.2 GB hosted / 103.7 UTF-8 GB, which is too large to ingest whole. Retrieval latency after import is unmeasured.
- Risk: licence labels can be wrong (stated on the card). Low-quality or outdated answers can be retrieved as if they were current. A pack that is too large will crowd the 16 GB machine. Ingesting answers from sites used later as evals would spoil those evals (not an issue for these general Q&A sites, but the rule still holds).
- Hypothesis: on a fixed set of owner-written fabricator questions that a no-pack hermes3:3b run cannot ground in the vault, a pack-enabled run cites pack atoms for a majority of answerable items, and those citations still match the source excerpt.
- Test: throwaway vault copy only. Same questions, pack off then pack on. Report grounded-citation rate and any ungrounded answers. Record inference-budget fields if I-6 has landed; otherwise record model, date, and that tok/s is unmeasured.
- Kill condition: if pack-on answers are less grounded, or the import cannot finish on the laptop, do not promote the pack to the live vault.

### I-B2 LibreTexts filtered, then Simple English Wikipedia, only if I-B1 pays off

- Sources: `common-pile/libretexts_filtered` card (40,049 documents, 3.6 UTF-8 GB, 115 MB total file size); `wikimedia/wikipedia` config `20231101.simple` (`dataset_info`: 241,787 examples, download_size 156,885,218 bytes, dataset_size 291,254,232 bytes). The owner approved setting up a pilot pack from Stack Exchange, LibreTexts and Simple English Wikipedia (datasets chat, 3 Dec 2026 03:38 NZDT; checked by the Overseer). That is not approval to promote any chunk into the live vault, and it does not cover the UI/UX skill pack.
- Mechanism: same importer path. LibreTexts first (textbook structure, and a card that carries per-document licences), Simple English Wikipedia second. The two cards report different kinds of size, so they are not compared here: LibreTexts shows 115 MB of hosted files and a card figure of 3.6 UTF-8 GB, while Simple English reports a 156,885,218-byte download and a 291,254,232-byte dataset size. Do not import `20231101.en` (6,407,814 examples, download_size 11,630,929,031 bytes) as a first step.
- Maps to: the same importer and subject-list gate.
- Laptop cost: sizes as above; RAM and recall latency after import are unmeasured. The LibreTexts card's 3.6 UTF-8 GB disagrees with the Hub's own size fields (about 0.39 GB in memory), so the real text size is unmeasured; measure it, then decide whether a subject filter is needed.
- Risk: share-alike attribution left off an atom; outdated 2023 Wikipedia dump treated as current; textbook exercises mistaken for facts.
- Hypothesis: adding LibreTexts (and later Simple English) raises grounded-citation rate on textbook-style questions relative to the I-B1 pack alone, without lowering it on the I-B1 question set.
- Test: same protocol as I-B1, with an extra question slice aimed at textbook explanations. Kill if grounding falls or the laptop cannot hold the index.

### I-B3 Reviewed import of a UI/UX skill subset

- Sources: `nextlevelbuilder/ui-ux-pro-max-skill`, MIT License; `skill.json` version 2.15.0 description (80 UI styles, 194 colour palettes, 74 font pairings, 141 UX guidelines, 25 chart types, 22 tech stacks). Row counts in the data files at commit `ec597115` match all of these except two: 80 is the searchable subset of 89 style rows (51 active), and `data/stacks/` holds 23 files, not 22.
- Mechanism: do not vendor the upstream tree. Copy a short, attributed subset of rules into a Second Brain skill pack, keep the MIT notice, import through `scripts/skill_pack_importer.py`, and leave the atoms pending owner review.
- Maps to: the existing skill-pack importer and Stage 4 executable skills only if the owner later promotes them; until then they stay quarantined descriptive atoms.
- Laptop cost: unmeasured; the subset should be small compared with I-B1.
- Risk: a large style catalogue will push a 3B model into generic checklists. The bundled data folder also holds files derived from third-party sources (Google Fonts and Phosphor icon metadata) whose licences were not examined; exclude them or check them before any import.
- Hypothesis: on a small set of UI-build prompts, pack-on outputs name a specific palette or layout pattern from an imported atom, and a pack-off control does not. This is a presence test, not a beauty test.
- Test: throwaway vault, two runs of the same prompts, human owner scores only "cites a pack rule" vs "generic". Kill if the pack does not get cited or if answers get worse by the owner's judgement.

### I-B4 Keep GAIA and PLE out of the vault

- Sources: GAIA and PLE dataset cards (see pack chunk `eval-benchmarks-gaia-and-ple.md`).
- Mechanism: process rule. Benchmark items and answers are not imported as knowledge. If either set is ever used, it stays sealed, with answers held out.
- Maps to: evaluation-dataset practice already in `scripts/evaluation_dataset.py` (a `holdout` split, and agent-drafted labels kept provisional rather than presented as owner decisions). No engine change.
- Laptop cost: none if not run. A full PLE dev task is specified as a 6-hour agent run and is not proposed on hermes3:3b.
- Risk: a well-meaning pack that "adds the questions for study" leaks answers into retrieval.
- Hypothesis: not a performance hypothesis. The check is that neither dataset appears in vault atoms after this pack is imported.
- Test: after import of *this* backfill pack only (which must not contain the questions), search the throwaway vault for distinctive GAIA or PLE task identifiers and find none. Kill this addendum's pack if they appear.

## Ideas considered and not taken up here

- UltraTerminal, Fable traces, Three.js / HABI / PhysicalAI, and the cyber-security dump: wrong use or wrong policy; see the skip chunks.
- Importing superpowers or ralphex whole, or enabling unattended multi-hour loops: conflicts with project rules.
- OpenVINO or Firecrawl as code changes: tools, unmeasured, and Firecrawl is AGPL-3.0; they need their own later PRs if anyone wants them.
- Fine-tuning hermes3:3b on any of these sets: out of scope for a retrieval brain on this laptop.
