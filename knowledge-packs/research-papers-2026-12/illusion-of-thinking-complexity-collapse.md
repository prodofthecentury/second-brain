---
name: Illusion of Thinking: accuracy collapses past a complexity threshold
description: Shojaee et al. (Apple, 2025) vary puzzle size and find reasoning models collapse in accuracy beyond a threshold and reduce their reasoning effort there.
claim_status: supported
pack: research-papers-2026-12
---

# Illusion of Thinking: accuracy collapses past a complexity threshold

## What it says
- Controlled puzzles (Tower of Hanoi, Checker Jumping, and others) let the authors raise complexity by one parameter N such as disk count, and check both final answers and intermediate moves (Shojaee, p.2, p.7-8).
- Three regimes: at low complexity non-thinking models match or beat thinking models with fewer tokens; at medium complexity thinking helps; at high complexity both collapse (§4.2.1, p.8).
- Reasoning effort in tokens rises with complexity, then falls near the collapse point even though token budget remains (§4.2, p.9).
- Even when the solution algorithm is given in the prompt and the model only has to execute it, failures occur at similar points (Fig. 8, p.11).

> "frontier LRMs face a complete accuracy collapse beyond certain complexities" (Shojaee abstract, p.1)

## Caveats
- Models tested are frontier-scale (Claude 3.7 Sonnet, DeepSeek-R1 and counterparts, p.8); no 3B model is measured. A 3B model's collapse point is unmeasured.
- The authors reply to critics in their appendix (p.19-20); that reply was not independently checked here.

Status: supported.
