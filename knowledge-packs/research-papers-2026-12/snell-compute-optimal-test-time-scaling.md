---
name: Snell et al.: compute-optimal test-time scaling
description: Snell et al. (2024) show that choosing how to spend extra inference compute per question difficulty beats a fixed best-of-N, using a trained verifier.
claim_status: supported
pack: research-papers-2026-12
---

# Snell et al.: compute-optimal test-time scaling

## What it says
- Claims: compute-optimal allocation is more than 4x more efficient than best-of-N, and on problems where a smaller model has non-trivial success, test-time compute can beat a 14x larger model in a FLOPs-matched comparison (Snell abstract and intro, p.1-2).
- On easier problems, iterative revision can beat parallel sampling; on harder problems, resampling in parallel or tree search against a process reward model is likely better (p.3).
- Difficulty is defined per model by binning pass@1 estimated from 2048 samples into five quantiles (p.5).
- Beam search over-optimises at higher budgets on the easiest bins, while best-of-N does not (p.9).

> "assumes oracle access to a ground-truth correctness checking function" (Snell, p.5)

## Caveats
- The difficulty estimate needs a correctness oracle, which is not available at deployment, and estimating it costs test-time compute itself (p.5, p.16).
- Needs a trained PRM verifier and a revision-finetuned model (PaLM 2-S*). Not available for a local 3B.

Status: supported.
