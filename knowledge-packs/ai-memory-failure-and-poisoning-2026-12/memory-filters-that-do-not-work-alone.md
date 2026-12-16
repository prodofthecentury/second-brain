---
name: Text filters and small-model judges are not enough on their own
description: Perplexity filters, exact-hash deduplication, injection classifiers and small-model admission judges missed many poisoned or leaked memories in the studied systems.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Text filters and small-model judges are not enough on their own

## What the papers report
- PoisonedRAG (Zou et al. 2025): injected texts were fluent, so perplexity detection was weak (AUC at most about 0.63), and SHA-256 exact deduplication gave no reduction; raising retrieval to k = 50 still left substantial attack success (pp. 13-14; Figures 7-8, p. 23).
- AgentPoison (Chen et al. 2024): perplexity filtering lowered benign accuracy on Agent-Driver (91.6 without attack to 74.0 under the filter) while leaving 47.2% to 61.2% attack success (ASR-t); rephrasing left 50.0% to 62.0% on Agent-Driver and ReAct-StrategyQA, and 17.0% on EHRAgent (Tables 1 and 4, pp. 7, 9; Table 6, p. 16).
- Torres et al. 2026: polite descriptive payloads were detected 0% of the time by DataFilter and 6% by PromptArmor; a local Llama-3.1-8B (Q4_K_M) running a strict 7-point admission checklist failed on 77% of malicious payloads and also over-blocked valid notes (pp. 11-13).
- MINJA (Dong et al. 2025): a general LLM safety judge falsely flagged 68% of benign medical queries (p. 10).
- Dash et al. 2026: even retrained prompt-injection detectors missed more than half of weak-signal memory writes (pp. 8-9).

## Defensive implication
- Gate memory writes by who wrote or reviewed the record (provenance and review), not by how the text looks.
- Do not make a small local model the judge of whether a note is safe to store.
- Use filters only as extra signals, never as the only control.

Status: supported (paper paraphrase; not independently re-checked).
