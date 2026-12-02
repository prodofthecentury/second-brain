---
name: Mem0: latency and token cost
description: Mem0 reports far fewer memory tokens and much lower latency than putting the whole conversation in context, measured with cloud GPT-4o-mini.
claim_status: supported
pack: research-papers-2026-12
---

# Mem0: latency and token cost

## Figures as reported (Mem0 §4.3-4.5, p.13-14; Table 2, p.11)
- Search latency p50 / p95: Mem0 0.148 s / 0.200 s; Mem0g 0.476 s / 0.657 s (Table 2, p.11).
- Total latency p50 / p95: Mem0 0.708 s / 1.440 s; Mem0g 1.091 s / 2.590 s; full-context 9.870 s / 17.117 s (Table 2, p.11).
- Memory tokens per question (Table 2, p.11): Mem0 1764, Mem0g 3616, full-context 26031.
- Stored memory size (§4.5, p.14): about 7k tokens per conversation for Mem0 and 14k for Mem0g, versus more than 600k for Zep.

## Caveats
- Times come from hosted GPT-4o-mini and a server vector store (p.13). They say nothing about CPU inference of a 3B model.
- The token reduction is real arithmetic about prompt size; it still shows that retrieving short distilled facts beats feeding raw text, on this one benchmark.

Status: supported.
