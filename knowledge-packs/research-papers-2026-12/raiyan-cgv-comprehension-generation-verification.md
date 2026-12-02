---
name: Comprehension, generation, verification (CGV) triad
description: The survey organises LLM math reasoning into comprehension, generation and verification, and promotes verification to a co-equal component.
claim_status: supported
pack: research-papers-2026-12
---

# Comprehension, generation, verification (CGV) triad

## What it says
- Three competences: parse the problem (comprehension), produce a candidate path (generation), certify that the path is valid (verification) (Raiyan §IV intro, p.12; Table VIII, p.12).
- Verification is promoted from an optional post-hoc filter to a component that acts at inference and during training (p.12).
- A fluent derivation is not automatically a valid one; the shift of 2024-2026 is verification through executable programs, PRMs, symbolic solvers and proof kernels (§IV.A, p.12).
- Long chain-of-thought helps only if search is coupled to a reliable selector (§IV.A, p.12-13).

## Caveat
The survey does not claim a small model can fill all three roles. Using the same weak model as its own verifier is the case the repo has measured as unreliable.

Status: supported.
