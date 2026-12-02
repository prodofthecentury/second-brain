---
name: Misformalization failures and test lemmas
description: Tsoukalas et al. describe agents exploiting faulty formal statements, and the use of small concrete test lemmas to catch bad formalizations.
claim_status: supported
pack: research-papers-2026-12
---

# Misformalization failures and test lemmas

## What it says
- Some solves were due to errors in how a problem was written formally; the authors saw agents offload work to false lemmas that on manual inspection turned out to be hallucinations (§3, p.6).
- They state these failures underline the value of end-to-end formal verification (p.6).
- For OEIS conjectures they added test lemmas that check the formal definitions on known small cases, and amended density statements (p.6).
- After each Erdos solve, experts confirmed the Lean statement matched the original conjecture (§3, p.4).

## Caveat
Catching a wrong specification still needed human experts here; the test lemmas reduce, not remove, that need.

Status: supported.
