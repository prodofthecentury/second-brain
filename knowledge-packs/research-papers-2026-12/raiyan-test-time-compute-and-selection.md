---
name: Test-time compute as search; selection quality
description: The survey treats inference as search and says how to spend the reasoning budget adaptively is an open question.
claim_status: supported
pack: research-papers-2026-12
---

# Test-time compute as search; selection quality

## What it says (Raiyan §IV.G, p.18)
- Test-time compute is treated as a search over derivations; selection quality becomes almost as important as generation quality.
- Open question: how to allocate the budget adaptively, since trivial arithmetic should not use thousands of tokens.
- It cites Snell et al. as showing that well-allocated test-time compute can beat scaling parameters, and says this is a principle, not a quantitative law.
- It says self-consistency accuracy scales roughly like 1 - exp(-alpha k) under mild independence assumptions and PRM reranking plateaus at the best-of-k ceiling (p.18).

Status: supported.
