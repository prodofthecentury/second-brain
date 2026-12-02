---
name: Lessons of developing process reward models
description: Zhang et al. (2025) report that Monte Carlo step labels generalise worse than LLM-as-judge or human labels, and that Best-of-N evaluation of PRMs is biased.
claim_status: supported
pack: research-papers-2026-12
---

# Lessons of developing process reward models

## What it says
- With the same data, LLM-as-a-judge labelling generalised better on hard problems than Monte Carlo estimation, though Monte Carlo did well on GSM8K (Lessons, p.5).
- Best-of-N evaluation can mislead: weak policy models give correct answers with flawed steps, PRMs tolerate that, and many minimum scores land on the final answer step, so process verification drifts into outcome checking (abstract, p.1).

## Why it matters for a verifier design
It is a warning that a step verifier can quietly become an answer checker, and that accuracy on Best-of-N is not proof of step-level checking.

Status: supported (abstract and one results paragraph).
