---
name: Provenance, trust and scope metadata written by code
description: Similarity-only memory has no notion of source, trust or scope; defenses rely on metadata written by code and filtered before retrieval.
claim_status: supported
pack: ai-memory-failure-and-poisoning-2026-12
---

# Provenance, trust and scope metadata written by code

## What the sources report
- Mem0 vendor guide on memory poisoning (5-page guide, not peer reviewed): naive vector memory measures similarity only and has no trust, scope, correction or staleness dimension. It proposes typed records with source, scope, timestamps and tags, write-time checks, and separating preferences from facts (pp. 1-4).
- Wang et al. 2025 (privacy risks in agent memory): shared or unscoped memory pools let ordinary-looking queries recover stored private queries; records retrieved with edit-distance scoring leaked more than 30% of private user queries (pp. 5-9). Prompt-level bans did not prevent leakage (p. 15).
- Dabas et al. 2026 (memory-induced tool drift): casual personal preferences in memory shifted tool parameters toward degraded settings in all eight models tested, with degradation rates of 0.38 to 0.83 versus 0.05 to 0.12 for neutral memory; 608 of 6,062 real MCP tools (10.0%) were flagged as susceptible (abstract, pp. 3-8).
- Torres et al. 2026: defenses that record origin and trust at write time are part of the proposed admission controls (pp. 6-8).

## Defensive implication
- Store origin (owner-written, imported, model-written), project or topic scope, review status and dates as metadata written by deterministic code, not guessed by the model.
- Filter retrieval by scope and review status before building the prompt.
- Keep personal preferences out of prompts that configure consequential tool actions.
- Do not keep credentials or secrets in memory; strip them at intake.
- Enforce read and write permissions in code, not with prompt instructions.

Status: supported (source paraphrase; not independently re-checked).
