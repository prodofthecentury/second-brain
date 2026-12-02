---
name: Mem0: reported LOCOMO scores
description: Mem0 reports overall judge score 66.88 and Mem0g 68.44 against 72.90 for full-context, 65.99 for Zep and 58.10 for LangMem.
claim_status: supported
pack: research-papers-2026-12
---

# Mem0: reported LOCOMO scores

## Figures as reported (Mem0 Table 2, p.11; Table 1, p.9)
- Overall J: Mem0 66.88, Mem0g 68.44, full-context 72.90, Zep 65.99, LangMem 58.10, A-Mem 48.38, OpenAI memory 52.90 (Table 2, p.11).
- Per category J, Mem0 / Mem0g: single-hop 67.13 / 65.71; multi-hop 51.15 / 47.19; open-domain 72.93 / 75.71; temporal 55.51 / 58.13 (Table 1, p.9).
- Zep leads open-domain with J 76.60 (text, p.10).

## How to read it
- Mem0 does NOT beat the full-context control on accuracy (66.88 vs 72.90); the claimed win is cost and latency (see mem0-latency-and-token-cost).
- The graph variant is worse than the base on multi-hop and single-hop J, and better on open-domain and temporal; the paper itself says graph memory gave no gain on multi-hop (§4.1, p.10).
- Overall gain of Mem0g over Mem0 is 1.56 points (68.44 - 66.88), computed from Table 2.

Status: supported (numbers copied from the tables; the 1.56 is arithmetic).
