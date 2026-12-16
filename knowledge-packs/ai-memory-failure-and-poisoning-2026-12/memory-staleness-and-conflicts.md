---
name: Retire outdated memories and surface conflicts outside the model
description: Models and memory frameworks often keep using outdated facts and miss contradictions, so retirement and conflict flags should be handled by deterministic metadata and review.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Retire outdated memories and surface conflicts outside the model

## What the papers report
- STALE (Chao et al. 2026): when circumstances changed without an explicit delete instruction, most memory frameworks scored below 10% overall; among frameworks on the GPT-4o-mini backbone only LightMem did better, at 17.8%, and Qwen3.5-9B scored 14.6% (Table 2, section 4.2). A write-time archiving design with stale and unknown-current states raised GPT-4o-mini to 68.0% overall (Table 2, pp. 7-9; design details pp. 35-37).
- Knowledge Conflicts survey (Xu et al. 2024): models can follow fluent but false context over their own knowledge; in one cited study (Li et al. 2023a, CONTRADOC), GPT-4 detected contradictions in self-contradictory documents with more than 70% probability, while the other tested models were below 50% (survey table, p. 26). The survey separates context-memory, inter-context and intra-memory conflicts (pp. 4-8).

## Defensive implication
- When a new reviewed note replaces an older fact, mark the older record as superseded or stale in metadata at write time, and link the replacement.
- Exclude stale records from default retrieval by metadata, rather than asking the model to notice the conflict.
- When retrieved notes disagree, show both with their sources and dates instead of letting the model blend them.
- Flag notes that depend on a changed fact for review.

## Caveat
The fix figures are for the models and frameworks in those papers.

Status: supported (paper paraphrase; not independently re-checked).
