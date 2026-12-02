---
name: AlphaProof Nexus: formal proof search agents
description: Tsoukalas et al. (Science 2026) run LLM agents that must pass the Lean compiler, and report 9 of 353 Erdos problems and 44 of 492 OEIS conjectures solved.
claim_status: supported
pack: research-papers-2026-12
---

# AlphaProof Nexus: formal proof search agents

## What it says
- Agents take a Lean file with the target theorem marked sorry, edit only regions between markers, and loop with feedback from the Lean compiler (Tsoukalas §2, p.2).
- The compiler checks every logical step; a proof counts only if no sorry remains (p.2).
- Reported: 9 of 353 open Erdos problems, at a few hundred dollars per problem, and 44 of 492 OEIS conjectures (abstract, p.1; §3, p.4).
- A basic loop of LLM generation plus Lean verification also solved all 9 Erdos problems the full agent solved, but cost more on the harder ones (p.2).

## Caveats
- Every model used is a frontier API model; domain is Lean and mathlib, where a deterministic proof checker exists.
- This is the kind of checker the repo calls an independent certificate. Most real questions have no such checker.

Status: supported.
