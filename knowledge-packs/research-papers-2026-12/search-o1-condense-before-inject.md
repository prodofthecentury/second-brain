---
name: Search-o1: retrieve on uncertainty, condense before injecting
description: Li et al. (2025) let a reasoning model trigger search mid-thought and run a separate module that condenses retrieved documents before they enter the reasoning chain.
claim_status: supported
pack: research-papers-2026-12
---

# Search-o1: retrieve on uncertainty, condense before injecting

## What it says
- The reasoning model emits search queries during its chain of thought; retrieved text goes through a separate Reason-in-Documents module that analyses it before injection, to cut noise and keep the chain coherent (Search-o1 abstract, p.1).
- Motivation: uncertain words such as perhaps appear often in QwQ-32B-Preview traces on hard science questions (Fig. 1, p.2).
- Tested on science, maths and coding tasks and six open-domain QA benchmarks (p.1).

## Caveats
- Uses a 32B reasoning model whose hedging words are the trigger; a non-reasoning 3B model has no validated trigger.
- The condensing step is another LLM call; for a trust-sensitive memory it would have to stay extractive.

Status: supported (abstract and Fig. 1 level).
