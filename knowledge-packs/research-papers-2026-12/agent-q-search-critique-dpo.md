---
name: Agent Q: MCTS, self-critique ranking, then DPO
description: Putta et al. (2024) combine Monte Carlo tree search over web actions with a prompted critic and DPO training, on WebShop and OpenTable.
claim_status: supported
pack: research-papers-2026-12
---

# Agent Q: MCTS, self-critique ranking, then DPO

## What it says
- At each node the policy proposes K actions; the critic, initialised as the same base LLM, ranks them; the ranking guides node selection and builds preference pairs for training (Putta, p.10).
- Reported: on OpenTable LLaMA-3-70B went from 18.6% to 81.7% after one day of data collection and to 95.4% with search at inference (abstract, p.1).
- WebShop (p.12): MCTS on the base model is 48.4%; Agent Q plus MCTS reaches 50.5%, against a 50.0% average-human figure. Agent Q without search is +0.9% over the base DPO model, not above MCTS alone.
- OpenTable ablations: RFT 67.2%, outcome-only DPO 71.8%, MCTS with outcome-only values 75.2%, RFT plus MCTS 84.3%, and xLAM-v0.1-r 0.0% (p.14-15).
- The authors say the base model's reasoning strength was required for the task to work (p.13) and list weak reasoning, a frozen critic and unsafe irreversible actions as open problems (p.15).

## Caveats
- Needs a 70B model, many rollouts and DPO fine-tuning; none fits a CPU laptop.
- The critic is the same model ranking its own proposals; the paper does not show that works for small models.

Status: supported.
