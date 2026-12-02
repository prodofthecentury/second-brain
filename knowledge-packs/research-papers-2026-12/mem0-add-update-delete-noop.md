---
name: Mem0: the four memory operations
description: Mem0 lets the LLM pick ADD, UPDATE, DELETE or NOOP for each candidate fact after retrieving the s most similar stored memories.
claim_status: supported
pack: research-papers-2026-12
---

# Mem0: the four memory operations

## What it says
- For each candidate fact the system retrieves the top s memories by embedding similarity, shows them plus the candidate to the LLM through a function call, and the LLM chooses one of four operations (Mem0 §2.1, p.4).
- ADD: no semantically equivalent memory exists. UPDATE: augment an existing memory with complementary information. DELETE: remove a memory contradicted by new information. NOOP: no change (p.4).
- Paper's own framing: no separate classifier; the LLM's reasoning picks the operation (p.4).
- The same logic is written out as Algorithm 1 in Appendix B (p.21).

> "The LLM itself determines which of four distinct operations to execute" (Mem0 §2.1, p.4)

## Caveats
- I found no accuracy for the operation choice on its own, so how often the LLM picks the wrong operation is not measured in the pages that mention operations (pp.4, 5, 7, 14, 21, 22).
- In the base variant DELETE removes a memory; the graph variant instead marks relations invalid (see mem0-graph-variant).

Status: supported.
