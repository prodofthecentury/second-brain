# Pack: research-papers-2026-12

A small knowledge pack summarising eight of the PDFs the owner supplied (the other three are covered by an existing synthesis document) and the papers in the Hugging Face collection `philschmid/llm-reasoning-papers`, written for a small local model (hermes3:3b on a CPU laptop). It is a reading aid with citations. It is not a source of facts about this system.

## Status of every chunk

- `claim_status: supported`. Each claim is a paraphrase with a paper, section where known, and PDF page. Nothing here is `verified`: no independent checker has re-validated anything.
- Imported with `scripts/skill_pack_importer.py`, every chunk becomes a quarantined atom with `review_status: pending`. The same import also stages 34 draft playbooks (`status: draft`) in `5-playbooks/`. The owner promotes or rejects chunks.
- The importer stamps `memory_type: procedural` and `contexts: ["coding"]` on every chunk. Those two fields are the importer's defaults and do not describe these chunks, which are descriptive. Reviewers should change them on promotion.

## Page convention

`p.N` is the PDF page index of the supplied file (page 1 is the first page of the PDF), not the printed page number. Printed numbers can differ by one or more. `§` numbers are the paper's own section labels where they were checked; many collection chunks give pages only.

## Quotes and numbers

- Verbatim quotes are at most 25 words, few, and each appears as a line starting with `>`.
- Every figure comes from the cited page. The only computed number is the 1.56 point difference in `mem0-reported-results`, marked as arithmetic.
- Numbers describe what each paper reports for its own models. They are not measurements of hermes3:3b.

## Index

See `research-papers-index.md`. Chunks cover: Mem0 memory operations and results; the Ajuzieogu taxonomy and why its numbers are unusable; Tsoukalas et al. formal proof search; the Raiyan survey; test-time compute and search papers; self-reflection and self-critique results; the Illusion of Thinking; and a single chunk listing training-only methods.

## Sources (supplied PDFs, sha256 of the file read)

| Short name | File | sha256 |
|---|---|---|
| Mem0 | mem0-2504.19413.pdf | bec870b657aa73405275a6d8fe27bcd4271799e028bc62986ab9c4cd27a3712d |
| Ajuzieogu | ajuzieogu-memory-architectures-long-term-agents-2025.pdf | 77b9ce88f757d325371fc0345238b5901dc7a58d8f2102f79394fd9e61788752 |
| Raiyan | raiyan-ai-math-reasoning-survey-2606.08728.pdf | 39121455d6c2b33116fb279c179c5c16644c234b91d2b949d34706fa8d43bc12 |
| Tsoukalas main | tsoukalas-ai-formal-proof-search.pdf | d71b78f1ea764ea0489b7fdec3c53d394cf99cd2ac2a22c1d61e744618e9573d |
| Tsoukalas supplement | tsoukalas-proof-search-science-supplement.pdf | d37b130883ce2e4aa55a839f416ee4cd493bcac4be54d079f7aef8cf29e83362 |
| Shojaee | shojaee-illusion-of-thinking-2506.06941.pdf | b114f0f23c664c7dcf72e4ec359a51f1443a81672c121bfa368c177e420dc82f |
| Zhao and Mahmoud | zhao-mahmoud-llm-vs-diffusion-reasoning-ieee-access-2025.pdf | e4dcf59794d803f842b16b92605081ac2d525b82709237fe2301ec1f28e2e4a4 |
| Putta (Agent Q) | putta-agent-q-2408.07199.pdf | 8ac387a04da4deff312ea6f72fc67ab36a15148141443420b82b8480f1b84dca |

Collection papers were read from arXiv PDFs downloaded by arXiv id (listed in the design memo, section 5). Vaswani, Ye et al. and Zhao et al. (brain-inspired) are not in this pack because `docs/learning-and-memory-design-synthesis.md` already covers them.

## Scope and review notes

- The subject (published AI research) is benign and defensive-neutral. The owner-pending subject list (OQ-8) does not yet name it; get the owner's approval before this pack is promoted.
- Manual, not a loop task. To import into a throwaway vault only: `BRAIN_VAULT_DIR=<temp dir> python scripts/skill_pack_importer.py import --name research-papers-2026-12 --path knowledge-packs/research-papers-2026-12`.
- `MANIFEST.json` lists the sha256 of each chunk file as committed.
