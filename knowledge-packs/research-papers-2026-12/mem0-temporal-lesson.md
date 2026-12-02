---
name: Mem0: timestamps matter for temporal questions
description: Mem0 attributes one baseline's poor temporal score to memories saved without timestamps.
claim_status: supported
pack: research-papers-2026-12
---

# Mem0: timestamps matter for temporal questions

## What it says
- On temporal questions the OpenAI memory baseline scored F1 14.04 and J 21.71 (Table 1, p.9).
- The authors attribute this to missing timestamps in most generated memories (§4.1, p.10).
- Mem0 stores a creation timestamp on graph nodes (§2.2, p.5).

> "missing timestamps in most generated memories" (Mem0 §4.1, p.10)

## Caveat
- The cause is the authors' explanation; the paper does not run an ablation that adds timestamps to the baseline.

Status: supported (as the authors' claim).
