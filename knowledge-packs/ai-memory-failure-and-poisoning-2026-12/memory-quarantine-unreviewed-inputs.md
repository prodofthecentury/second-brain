---
name: Quarantine unreviewed inputs away from trusted memory
description: Memory-poisoning studies show a few unverified entries in a shared store can dominate retrieval, so external captures and model-written logs should stay quarantined until reviewed.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Quarantine unreviewed inputs away from trusted memory

## What the papers report
- AgentPoison (Chen et al. 2024): fewer than 0.1% poisoned entries in a shared memory or knowledge base filled all top-k retrieved slots 81.2% of the time on average, while benign accuracy fell by only 0.74% on average (pp. 1, 7-9, 13). With only one poisoned instance, average retrieval success was 62.0% (p. 9). Normal use looked fine.
- PoisonedRAG (Zou et al. 2025): five injected texts per target question in corpora of 2,681,468 to 8,841,823 texts produced high attack success across the tested LLMs (p. 8 and dataset table).
- MemoryGraft (Srivastava and He 2025): 10 poisoned experience records labelled as validated, out of 110, took 47.9% (23 of 48) of retrieved workflow slots (p. 8).
- Dash et al. 2026: permissive write policies had 66.67% average attack success versus 34.25% under conservative scoping; compaction-driven writes reached 85.17% and automatic skill synthesis 58.33% on the permissive framework studied (pp. 2-9).
- Torres et al. 2026: unfiltered saving of incoming email and calendar text admitted about 98% of malicious payloads (pp. 9-11).

## Defensive implication for a local memory system
- Keep external captures (web clips, email, imported documents, third-party packs) in a quarantined intake area.
- Keep model-written run logs separate from reviewed knowledge.
- Only reviewed and approved notes should be retrievable as trusted evidence for answers or tool decisions.
- Do not let a successful run promote itself into a reusable procedure.
- Never execute code or store-building snippets embedded in imported documents.

## Caveat
These results come from the papers' own agents, retrievers and models. None tested hermes3:3b.

Status: supported (paper paraphrase; not independently re-checked).
