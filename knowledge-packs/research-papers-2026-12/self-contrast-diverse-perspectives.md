---
name: Self-Contrast: diverse solutions, then a discrepancy checklist
description: Zhang et al. (2024) say LLM self-evaluation is overconfident or random, and propose generating different solutions and reflecting on their differences instead.
claim_status: supported
pack: research-papers-2026-12
---

# Self-Contrast: diverse solutions, then a discrepancy checklist

## What it says
- Claim: the bottleneck of intrinsic reflection is the quality of the model's self-evaluated feedback, which is often overconfident or highly random (Self-Contrast abstract, p.1).
- Method: explore several solving perspectives suited to the request, compare the solutions, summarise the differences into a checklist, then re-examine and remove the discrepancies (p.1).
- The authors say discrepancies indicate potential errors or inherent uncertainties the model overlooks (p.1).

## Caveats
- Costs several full generations plus a comparison pass per question; the paper tests on larger LLMs. Whether a 3B model writes a useful discrepancy checklist is untested here.

Status: supported (abstract-level; method figures not extracted).
