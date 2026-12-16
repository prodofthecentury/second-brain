---
name: Resolve date filters in code, not with a small model
description: LongMemEval found a small model invented date windows for questions that had no time constraint, lowering recall.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Resolve date filters in code, not with a small model

## What the paper reports
- LongMemEval (Wu et al. 2025): temporal query expansion helped GPT-4o, but Llama-3.1-8B-Instruct generated date windows for questions without a time constraint and pruned out the right evidence; its Recall@5 fell from 0.421 to 0.384 (pp. 10, 28).

## Defensive implication
- When a question names a date or period, parse and apply the date window with deterministic code over stored timestamps.
- Do not ask a small local model to generate date filters.

Status: supported (paper paraphrase; not independently re-checked).
