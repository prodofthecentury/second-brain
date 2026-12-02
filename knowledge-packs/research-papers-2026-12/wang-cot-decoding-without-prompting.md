---
name: CoT-decoding: branch at the first token and pick by confidence
description: Wang and Zhou (2024) elicit chain-of-thought by exploring top-k first tokens and choosing the path with the highest answer confidence, no prompt needed.
claim_status: supported
pack: research-papers-2026-12
---

# CoT-decoding: branch at the first token and pick by confidence

## What it says
- Instead of greedy decoding, take the k-th most likely token at the first step, continue greedily, and favour paths where the model is confident in the answer (Wang, p.3).
- GSM8K with Mistral-7B pre-trained: greedy 9.9%, self-consistency without a CoT prompt 12.9%, CoT-decoding over 10 paths 25.1% (Table 3, p.5). PaLM-2 Large: 34.8%, 40.6%, 63.2% (same table).
- Experiments focus on pre-trained models, with some instruction-tuned runs (p.6).
- Limitation stated by the authors: exploring alternative paths costs extra compute; the confidence signal is less precise for open-ended answers (p.11).

## Caveats
- Needs access to token probabilities. Gains were measured mainly on pre-trained models; for an instruction-tuned 3B the gain is unmeasured.
- Ten paths means about ten generations; absolute CPU time for hermes3:3b is not measured anywhere in these papers.

Status: supported.
