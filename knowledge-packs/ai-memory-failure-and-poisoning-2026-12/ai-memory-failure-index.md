---
name: AI memory failure and poisoning index
description: Index of the defensive chunks drawn from the 14-paper AI memory failure and poisoning staging group.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# AI memory failure and poisoning index

Defensive reading aid. Attack procedures, trigger strings, extraction prompts and payload examples are not included.

| Chunk | What it covers | Main sources |
|---|---|---|
| `memory-quarantine-unreviewed-inputs.md` | Keep unreviewed captures and model logs away from trusted memory | 01, 06, 08, 09, 13 |
| `memory-provenance-and-scope-metadata.md` | Origin, trust and scope metadata written by code | 05, 11, 13, Mem0 guide |
| `memory-keep-verbatim-notes.md` | Keep notes verbatim; add search keys | 04 |
| `memory-staleness-and-conflicts.md` | Retire outdated memories; surface conflicts | 03, 10 |
| `memory-filters-that-do-not-work-alone.md` | Limits of text filters and small-model judges | 01, 06, 07, 09, 13 |
| `memory-per-source-caps.md` | Limit retrieved slots per untrusted source | 01, 06 |
| `memory-small-retrieval-budget.md` | Small top-k, hybrid search, evidence placement | 02, 04, 08 |
| `memory-deterministic-date-filters.md` | Date filters resolved in code | 04 |
| `memory-tool-action-guards.md` | Tool checks and loop limits outside the model | 11, 12 |
| `memory-read-time-screening-and-lessons.md` | Read-time screening, bounded lessons, selective consensus | 13, 14 |

Source numbers refer to the staging README inventory (01-14).

Status: supported (index only).
