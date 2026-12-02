---
name: Let's Verify Step by Step: process vs outcome supervision
description: Lightman et al. (2023) find process supervision trains more reliable reward models than outcome supervision on MATH and release PRM800K.
claim_status: supported
pack: research-papers-2026-12
---

# Let's Verify Step by Step: process vs outcome supervision

## What it says
- Process supervision trains much more reliable reward models than outcome supervision; the best PRM solves 78.2% of a MATH test subset in best-of-N selection (Lightman, p.2).
- A large reward model can stand in for human labels in ablations; active learning gives a 2.6x data-efficiency gain; the PRM800K labels are released (p.2).
- Safety argument: process supervision rewards an endorsed chain of thought rather than only outcomes (Impact section, p.11).

## Caveat
Needs a trained reward model and large human labelling effort. The insight (check steps, not just answers) transfers; the training does not.

Status: supported.
