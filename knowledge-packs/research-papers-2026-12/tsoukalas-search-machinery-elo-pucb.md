---
name: Evolutionary agent: Elo ratings and P-UCB sampling
description: The evolutionary agent ranks candidate sketches with LLM raters, converts rankings to Elo scores, and samples parents with a P-UCB rule.
claim_status: supported
pack: research-papers-2026-12
---

# Evolutionary agent: Elo ratings and P-UCB sampling

## What it says
- Formal proof evaluation is binary, so a pool of cheaper LLM raters ranks sketches for plausibility, clarity and novelty (Tsoukalas §2, p.4).
- Rankings are aggregated into Elo ratings, and parents are sampled using P-UCB (p.4, p.21).
- A goal cache keyed on the exact state avoids redoing the same subgoal (p.22). AlphaProof calls are capped near 400 simulations with a hard timeout (p.22).
- The supplement's parameter table lists the search settings (Supplement Table S1, p.6).

## Does this suit a 3B model?
No on the rating step: it relies on LLM raters judging quality, and the repo has already recorded that its own 3B model is unreliable as a judge. The cache and budget caps are model-free and transfer in spirit.

Status: supported.
