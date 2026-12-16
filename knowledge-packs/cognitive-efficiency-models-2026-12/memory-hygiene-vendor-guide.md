---
name: Memory hygiene from the Mem0 memory-poisoning guide
description: A vendor guide describes how long-lived memory with automatic write-back can keep bad data, and proposes typed, provenance-tagged records with quarantine and decay.
claim_status: supported
pack: cognitive-efficiency-models-2026-12
---

# Memory hygiene from the Mem0 memory-poisoning guide

## What the guide says
- Memory poisoning can arise when a system combines long-term state, automatic write-back from model output or raw messages, and later recall that treats retrieved memory as valid (p. 1).
- It lists five types: user preference poisoning (jokes or venting saved as preferences), shared knowledge poisoning across users, system prompt and tool poisoning, hallucination feedback loops, and adversarial poisoning (pp. 1-2).
- Plain logs, summaries and similarity-only vector stores have no trust, scope, correction or decay dimension (pp. 1-2).
- Proposed mitigations: separate preferences from facts, track source and trust, downweight or deprecate corrected entries, check and quarantine before writing, and decay or archive stale entries (p. 4).

## Limits
- This is a vendor engineering guide, not a peer-reviewed study.
- Its sample code uses a cloud model and a hosted Mem0 API with automatic model write-back. That conflicts with local-only memory and with the rule that small-model text is never citable. Use the taxonomy and guardrails, not the sample code.
- Related peer-reviewed memory studies are in the proposed pack ai-memory-failure-and-poisoning-2026-12. The Mem0 paper on memory operations is already covered in research-papers-2026-12.

Status: supported (guide paraphrase; not independently re-checked).
