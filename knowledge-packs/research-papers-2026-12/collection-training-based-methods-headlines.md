---
name: Training-based reasoning methods: headline claims and why they do not transfer
description: Quiet-STaR, V-STaR, SCoRe, OmegaPRM, rStar-Math, SoS, Coconut and similar methods need training and report gains on large or mid-sized models.
claim_status: supported
pack: research-papers-2026-12
---

# Training-based reasoning methods: headline claims and why they do not transfer

## Reported headline numbers (abstract of each paper, p.1)
- OmegaPRM: Gemini Pro 51% to 69.4% on MATH500 and 86.4% to 93.6% on GSM8K; Gemma2 27B 42.3% to 58.2% and 74.0% to 92.2%, using automated process supervision plus weighted self-consistency.
- SCoRe: absolute gain in self-correction, the change from attempt 1 to attempt 2, relative to the base Gemini models: 15.6% MATH, 9.1% HumanEval, by reinforcement learning on the model's own correction traces.
- rStar-Math: reported MATH gains for small models (Qwen2.5-Math-7B and Phi3-mini) via four rounds of self-evolution. p.4's 4×40GB A100 is only an example; the actual runs used 15 nodes of 4×40GB A100 (p.18).
- LLaMA-Berry: Monte Carlo tree search with self-refine, a pairwise preference reward model trained with RLHF, and Borda-count aggregation.
- V-STaR, Quiet-STaR, SoS, Coconut, Meta-CoT, Learn-Beyond-the-Answer: training a verifier, continued pre-training for rationales, pre-training on search traces, latent-space reasoning, a roadmap, and reflective data augmentation respectively.

## Why none transfer to a laptop 3B
Each needs fine-tuning, reinforcement learning, a trained reward model or custom pre-training, or a GPU cluster for data generation. The repo's rule is no training of the local model in the reasoning engine.

Status: supported (headline-level; see the memo's table for the per-paper verdict).
