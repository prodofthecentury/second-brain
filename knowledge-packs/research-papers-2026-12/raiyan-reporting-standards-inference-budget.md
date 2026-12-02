---
name: Report every accuracy with its inference budget
description: The survey recommends that every accuracy figure be reported with the sample count, selection method and token cost.
claim_status: supported
pack: research-papers-2026-12
---

# Report every accuracy with its inference budget

## What it says (Raiyan §X, p.40)
- Each accuracy figure should come with its inference budget: samples k, the selection mechanism (greedy, vote, ORM, PRM, execution or Lean), and approximate tokens per problem.
- Without that, a headline accuracy can be ambiguous by at least 20 points depending on pass@1 versus best-of-256 with a PRM (p.40).
- Compiled tables should flag which numbers are from the original paper versus reproduced (p.40).

> "Every accuracy figure should be accompanied by its inference budget" (Raiyan §X, p.40)

Status: supported.
