---
name: Agent design comparison (A, B, D) and baselines
description: On the 9 solved Erdos problems the basic agent matched the full agent; smaller Gemini models solved none; Codex solved 7 of 9.
claim_status: supported
pack: research-papers-2026-12
---

# Agent design comparison (A, B, D) and baselines

## What it says (Tsoukalas §5, p.10)
- Agents A (basic) and B (adds AlphaProof) were within error on four of six problems compared.
- Agent D (full, evolutionary plus AlphaProof) saved 2x to 5x cost on problems 138 and 125, and was roughly half as cost-efficient on the rest.
- Standalone AlphaProof tree search and agent A built on smaller models (Gemini 3.0 Flash, Gemini 3.1 Flash-Lite) solved none of the problems.
- Codex (GPT-5.5) solved 7 of 9; the authors could not get Claude Code (Opus 4.7) to solve any (p.10).
- Per-problem costs vary a lot between runs; AlphaProof alone cost about 27.5 TPU hours (about $60) per problem (p.10).
- The supplement notes that simple loops often beat evolutionary methods and says this observation came from parallel work (Supplement p.1 correction).

## Caveat for small models
The smallest models tested are still API-class. No model near 3B parameters was tried, so zero evidence for or against it.

Status: supported.
