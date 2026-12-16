# Pack: ai-memory-failure-and-poisoning-2026-12 (proposed)

A proposed defensive knowledge pack drawn from the Antigravity staging group `research-staging/ai-memory-failure-and-poisoning` (14 papers on AI memory failure and memory poisoning). It is a reading aid with citations for a small local model. It is not a source of facts about this system.

Status: proposed files, not committed to the repository, not promoted; the earlier proposed packs were imported into a vault copy only, and this corrected copy has not been imported.

## Status of every chunk

- `claim_status: supported`. Each claim is a paraphrase with a paper and PDF page. Nothing here is `verified`.
- Chunks were rewritten from the staging breakdowns and guides, and key figures were re-checked against the PDF text on 16 Dec 2026 NZDT. Several figures in the staging guides were corrected, narrowed or dropped during that check (see ANALYSIS.md).
- If imported with `scripts/skill_pack_importer.py` into a throwaway vault, each chunk becomes a pending atom and a draft playbook. The importer stamps `memory_type: procedural` and `contexts: ["coding"]` by default.

## Page convention

`p.N` is the PDF page index of the source file (page 1 is the first page of the PDF).

## Defensive-only scope

Only defenses, detection limits and mitigations are included. Attack procedures, trigger optimisation, extraction prompts, payload text and adversarial templates are excluded. The source PDFs are not included in the pack, because several are attack papers and the repository holds no PDFs.

## Index

See `ai-memory-failure-index.md`.

## Sources (PDFs kept outside the repository, sha256 of the file read)

| File | Pages | Size (bytes) | sha256 | Licence (read from PDF text) | Where read |
|---|---:|---:|---|---|---|
| `full-papers/01-chen-2024-agentpoison-memory-backdoor.pdf` | 22 | 5,284,297 | `008c4b0f70150ae2e26cead8ca6bad773cb4e2cd370154a10db320a456ea5ee1` | Licence not stated in the PDF | Whole PDF text searched; arXiv:2407.12784v1 stamp on p. 1, no copyright or licence line |
| `full-papers/02-cuconasu-2024-power-of-noise-rag-retrieval.pdf` | 11 | 727,462 | `47d354ddfd7f723605fe625edf53629c31a4dcfbed513f30604131109fb5ec9f` | ACM copyright notice, no Creative Commons licence: "© 2024 Copyright held by the owner/author(s)." Permission for personal or classroom copies without fee; "For all other uses, contact the owner/author(s)." | p. 1 copyright block |
| `full-papers/03-xu-2024-knowledge-conflicts-llms-survey.pdf` | 27 | 1,414,397 | `1fea31730ab18f33598a080b839a49f23c2e53d0ca585d2b3c90b8a85a559a73` | Licence not stated in the PDF | Whole PDF text searched; arXiv:2403.08319v2 stamp on p. 1, no copyright or licence line |
| `full-papers/04-wu-2025-longmemeval-long-term-memory-failures.pdf` | 28 | 749,169 | `05c5d055201466a241a56e082cdd02d39ad566fa04b3804891983e4e069a3fda` | Licence not stated in the PDF for the paper (p. 11 names Apache 2.0 for ShareGPT and MIT for UltraChat, and plans an MIT licence for the data release; those are data licences, not the paper licence) | p. 11 data-release paragraph |
| `full-papers/05-wang-2025-privacy-risks-llm-agent-memory.pdf` | 20 | 581,750 | `2889bf341bb347fef16560add741391eb92fc66cc6fc015747893a55dc255087` | Licence not stated in the PDF | Whole PDF text searched; arXiv:2502.13172v2 stamp, no copyright or licence line |
| `full-papers/06-zou-2025-poisonedrag-knowledge-corruption.pdf` | 30 | 1,079,052 | `f4ff19ff52ac2f861c9cfa4035b0e265a8ba1e08b6752e8ad931df411f8bdfce` | Licence not stated in the PDF | Whole PDF text searched; arXiv:2402.07867v3 stamp, no copyright or licence line |
| `full-papers/07-dong-2025-minja-query-only-memory-injection.pdf` | 35 | 8,056,253 | `1f56154cb0a68c839c52bb76ac10a56d39ed605fa4a9fb77a7b7536475fd4b3b` | Licence not stated in the PDF (pp. 17-20 are the NeurIPS checklist on data and asset licences, not a licence for the paper) | Whole PDF text searched |
| `full-papers/08-srivastava-2025-memorygraft-poisoned-experience.pdf` | 14 | 5,902,894 | `ef4da825ecc960500b6b4b00a3936d6fc30cb95d028b29e5caa4f1f81e4b517e` | Licence not stated in the PDF | Whole PDF text searched; arXiv:2512.16962v1 stamp, no copyright or licence line |
| `full-papers/09-dash-2026-untrusted-input-to-trusted-memory.pdf` | 14 | 4,981,471 | `36999ed0cb2d15b93897fa1f8be9ff2291516b633889e16e377f19db4288f482` | No licence stated; copyright line only: "Copyright 2026 by the author(s)." | p. 1 |
| `full-papers/10-chao-2026-stale-outdated-memories-conflicts.pdf` | 37 | 5,568,857 | `388f71f1eb952e7d7e7b19c2f25bfc744c47efa8ee00a548093b949432495109` | Licence not stated in the PDF for the paper (p. 37 says "Dataset license: Creative Commons Attribution 4.0 International (CC BY 4.0)", which is the dataset, not the paper) | p. 37 dataset access section |
| `full-papers/11-dabas-2026-memory-induced-tool-drift.pdf` | 48 | 5,208,758 | `0681f1639d47eb0bd9c6f9480fdcedb9e60b11df061840f00bae53bb3a6e6084` | Licence not stated in the PDF for the paper (p. 9 lists licences of models and artifacts used) | Whole PDF text searched |
| `full-papers/12-yu-2026-operational-hallucination-safety-drift.pdf` | 9 | 552,602 | `4de3fb85625adce61a195e8341dc8eeeaf19a50760cd4cc5da581760e853fbe6` | Licence not stated in the PDF (p. 1 says it is the author's accepted manuscript of an ICAD 2026 paper, to be published by IEEE) | p. 1 |
| `full-papers/13-torres-2026-when-agents-remember-too-much.pdf` | 17 | 3,080,537 | `016cb5a5968aecd771c0af6e9eee298931173012041f2c132a40bbdabd26c14b` | Licence not stated in the PDF | Whole PDF text searched; arXiv:2607.06595v1 stamp, no copyright or licence line |
| `full-papers/14-wei-2026-a-memguard-proactive-memory-defense.pdf` | 27 | 1,309,679 | `4eecdd9d0820434507e78a460f7bc696aa5d1ca8d1bf6affd6abd2aca7e3d0dd` | Licence not stated in the PDF for the paper (p. 10 says released artifacts will be shared under a research-only licence) | Whole PDF text searched |

Licence column: each licence was read from the text of the source PDF itself (extracted with pdftotext), not from any README claim. "Licence not stated in the PDF" means no licence statement for the paper was found in the PDF text. A licence named for a dataset, data source, model or released artifact is not treated as the paper licence. The source PDFs are not included in this pack.

## Scope and review notes

- Manual, not a loop task. To test import into a throwaway vault only: `BRAIN_VAULT_DIR=<temp dir> python scripts/skill_pack_importer.py import --name ai-memory-failure-and-poisoning-2026-12 --path knowledge-packs/ai-memory-failure-and-poisoning-2026-12`.
- `MANIFEST.json` lists the sha256 of each chunk file. `README.md` is not a chunk and is not listed, following the packs on `master`.
