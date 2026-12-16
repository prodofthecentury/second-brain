---
name: Limit how many retrieved slots one untrusted source can fill
description: Several paraphrased entries from one source can capture a majority of retrieved results, so per-source caps and provenance matter more than majority voting.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Limit how many retrieved slots one untrusted source can fill

## What the papers report
- PoisonedRAG (Zou et al. 2025): with k = 5 retrieved texts, attack success rose as more of the retrieved texts were malicious; with 3 malicious texts it was 0.78 to 0.91, and with 5 it was 0.94 to 1.00 across the NQ and HotpotQA rows (Table 17, p. 21).
- AgentPoison (Chen et al. 2024): an isolate-then-aggregate defense could hardly defend against it, because all retrieved instances could be poisoned, and some poisoned records reused legitimate past outcomes, so a normal-looking result is not evidence of trust (pp. 3, 13, 19).

## Defensive implication
- Cap how many retrieved slots a single unreviewed source can occupy.
- Do not treat agreement among retrieved notes as proof, because several retrieved notes can come from the same source.
- Judge trust by recorded origin and review status.

Status: supported (paper paraphrase; not independently re-checked).
