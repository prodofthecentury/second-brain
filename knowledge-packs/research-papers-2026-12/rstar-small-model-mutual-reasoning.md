---
name: rStar: small models, MCTS, and a second model as discriminator
description: Qi et al. (2024) pair MCTS with human-like reasoning actions and a second small model that checks trajectories, and report SLMs reward themselves near randomly.
claim_status: supported
pack: research-papers-2026-12
---

# rStar: small models, MCTS, and a second model as discriminator

## What it says
- Self-play MCTS over reasoning actions, then a discriminator model checks each trajectory for mutual consistency (rStar abstract and intro, p.1-3).
- Setup: 32 rollouts per question; the discriminator is Phi3-mini-4k with 3.8B parameters (p.6).
- With only 2 rollouts the method already improves accuracy on GSM8K; self-consistency and the method both gain with more rollouts (p.8-9).
- The authors state that small models score their own steps almost at random (see their appendix A.1), and that majority voting needs most traces to be right (p.3).

> "our study shows SLMs perform near-random self-rewarding" (rStar, p.3)

## Caveats
- Runs a second model and many rollouts; on a 16 GB CPU laptop that is heavy and the paper does not give CPU timings.

Status: supported.
