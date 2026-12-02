---
name: Final integrity check against the theorem specification
description: Before accepting a proof the system re-checks it against the original theorem statement and disallowed axioms, using the SafeVerify tool.
claim_status: supported
pack: research-papers-2026-12
---

# Final integrity check against the theorem specification

## What it says
- At the end of an episode the code is validated with SafeVerify, which checks the proof against the theorem specification and guards against environment exploits such as axiom injection (Tsoukalas Appx., p.18).
- A proof is accepted only if it compiles and introduces no disallowed axioms, including the one behind sorry (p.20).
- The prompt given to a coding-agent baseline tells it not to add axioms or cheat because SafeVerify will run afterwards (p.30).
- The editable regions are delimited by markers so edits outside them are not part of the agent's job (§2, p.2).

## Why it matters here
Passing a check is not enough; the check itself must be hard to game. The paper's answer is a second, spec-anchored validation after the search.

Status: supported.
