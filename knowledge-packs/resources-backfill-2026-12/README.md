# Pack: resources-backfill-2026-12

A small knowledge pack for resources that were shared with the brain and were **not** already covered by `knowledge-packs/research-papers-2026-12` (on `master` as of merge commit `236daad9`, from PR #36) or by `docs/learning-and-memory-design-synthesis.md`. It records licences, sizes, and a proposed use for three proposed text datasets (Stack Exchange, LibreTexts, Simple English Wikipedia) and one MIT UI skill, and it records why the other shared datasets and repositories should not enter the vault.

It is a reading aid with citations. It is not a source of facts about this system, and it does not contain the datasets themselves. No dataset was ingested into the brain by this pack: the datasets are recommendations only.

## Status of every chunk

- `claim_status: supported`. Each claim is a paraphrase of a dataset card, a Hub or GitHub API field, a repository file, or a short quoted line, with the source named. Nothing here is `verified`: no independent checker has re-validated anything, and nothing here is independently checkable by a deterministic checker in this repo. A claim that could not be re-opened is labelled `unchecked` in the text.
- Imported with `scripts/skill_pack_importer.py`, every chunk becomes a quarantined atom with `review_status: pending`. The same import also stages 8 draft playbooks (`status: draft`), one per chunk, in `5-playbooks/`. The owner promotes or rejects chunks.
- The importer stamps `memory_type: procedural` and `contexts: ["coding"]` on every chunk. Those two fields are the importer's defaults and do not describe these chunks, which are descriptive. Reviewers should change them on promotion.

## Quotes and numbers

- Verbatim quotes are at most 25 words, few, and each appears as a line starting with `>` or as a short quoted phrase with its source named.
- Every figure comes from the cited card, table, API field, or repository file, re-read on 3 December 2026 NZDT (see `docs/citation-notes-resources-backfill-2026-12.md`). Where two official figures disagree, both are named and only one is used, with the reason given, or neither is used.
- Sizes of different kinds (UTF-8 text, hosted files, in-memory) are never mixed; each figure says which kind it is.
- No dataset was downloaded in full. No repository was vendored.
- Numbers describe the upstream cards and files as of 3 December 2026, NZDT. They are not measurements of hermes3:3b.

## Index

See `resources-index.md`.

## Scope and review notes

- The subject (open-licensed reference text and public repository metadata) is benign. The owner-pending subject list (OQ-8) does not yet name these datasets; get the owner's named approval before this pack is promoted. AGENTS.md R4 (line 91) limits pack content to defensive security, nothing classified and no illegal how-to; it does not restrict packs to security subjects (Overseer ruling, pr40-1915265-review.md). The owner approved setting up a pilot pack from Stack Exchange, LibreTexts and Simple English Wikipedia (datasets chat, 3 Dec 2026 03:38 NZDT; checked by the Overseer). That is not approval to promote any chunk into the live vault, and it does not cover the UI/UX skill pack.
- Manual, not a loop task. To import into a throwaway vault only: `BRAIN_VAULT_DIR=<temp dir> python scripts/skill_pack_importer.py import --name resources-backfill-2026-12 --path knowledge-packs/resources-backfill-2026-12`.
- `MANIFEST.json` lists the sha256 of each chunk file as committed. `README.md` is not a chunk and is not listed, following the research-papers pack on `master`.
