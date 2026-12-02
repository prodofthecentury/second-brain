---
name: Basic agent: episodes with lessons and revert
description: The basic agent runs episodes, validates at the end of each, reverts to the previous sketch on failure and leaves a lessons-learned comment otherwise.
claim_status: supported
pack: research-papers-2026-12
---

# Basic agent: episodes with lessons and revert

## What it says
- Each subagent works in episodes. At episode end the code is validated; if validation succeeds with no sorry the proof is returned (Tsoukalas §3 and Appx., p.18).
- If sorry remains, the subagent writes a comment summarising lessons learned, and the next episode starts from that sketch (p.4, p.18).
- If validation fails, the subagent reverts to the previous sketch (p.18).
- The paper credits compiler feedback with grounding the LLM's reasoning (§6, p.11).

## Why it matters here
The useful pattern is the loop shape: bounded episodes, an external pass/fail signal, revert on failure, carry forward a short note. The signal comes from the compiler, not from the model grading itself.

Status: supported.
