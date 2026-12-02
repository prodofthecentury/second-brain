---
name: Self-reflection study: correctness is revealed to the agent
description: Renze and Guven (2024) report self-reflection helps nine LLMs, but the agent is told which answers were wrong and, for the reflection step, what the right answer is.
claim_status: supported
pack: research-papers-2026-12
---

# Self-reflection study: correctness is revealed to the agent

## What it says
- Nine LLMs answer multiple-choice questions; only the wrongly answered ones are queued for reflection (Renze §2.4, p.3).
- The reflecting agent is shown the correct answer when it generates reflections; the answer is then redacted from the text it reuses, except in an unredacted upper-bound agent (p.3-4).
- The simplest agent, Retry, is only told it was wrong and tries again, and it still improved all models (p.6).
- McNemar tests report p < 0.001 for every agent and model (p.5-6).
- The authors note the study covers only single-step problems (§4.2, p.7).

> "even the mere knowledge that the agent previously made a mistake improves the agent" (Renze §4.1, p.6)

## How to read it
The setup assumes an oracle that knows an answer was wrong. For a multiple-choice item, knowing the first pick was wrong already removes one option; that reading is ours, not the authors'. This does not show the model can find its own mistakes without a signal.

Status: supported.
