---
name: Shared GitHub repos that should not be imported as knowledge
description: Short, licence-labelled reasons for not vendoring or importing the remaining shared repositories into the brain.
claim_status: supported
pack: resources-backfill-2026-12
---

# Shared GitHub repos that should not be imported as knowledge

Licences and descriptions were read from GitHub API metadata and, where noted, from a LICENSE or README file on 3 Dec 2026 NZDT. No repository was vendored.

## Methods that may be borrowed, but not imported whole
- `obra/superpowers` (MIT License, copyright 2025 Jesse Vincent). The README describes a spec-then-plan workflow and then a "subagent-driven-development" process, and says it is not uncommon for an agent to work autonomously for a couple hours at a time. Those long unattended runs conflict with this project's rules, so the repo should not be imported as a skill pack. The reusable idea, in this pack's words, is to agree a short spec and a testable plan before coding.
- `umputun/ralphex` (MIT). The README presents a CLI that "orchestrates Claude Code or codex to execute implementation plans autonomously" and tells the reader to "start ralphex, and walk away". Same conflict with unattended-run rules. The reusable idea is one task per fresh session with an explicit validation command.

> "Write a plan with tasks and validation commands, start ralphex, and walk away."

## Skip as knowledge (apps, wrong use, or policy)
- `morluto/rea` (MIT). GitHub description: "Reverse engineer anything with agents, from app behavior down to native binaries." Skip under the defensive-only rule.
- `elementalsouls/Claude-BugHunter` (MIT). GitHub description calls it a skill bundle for bug hunting and external red-team work and states "85 skills, 16 slash commands, 681 disclosed-report patterns curated across 24 core vulnerability classes". Those counts are from the description, not a file recount. Skip (offensive / bounty-hunting skills).
- `HKUDS/CLI-Anything` (Apache-2.0). The README describes generated command-line wrappers for existing software plus a hub of community-built CLIs that can be installed by name. That is tooling, not vault knowledge. The concern that software could install itself from an online list is this pack's own judgement, not a claim from the README.
- `jingyaogong/minimind` (Apache-2.0). The GitHub description says to train a 64M LLM from scratch in 2 hours. That is a training recipe for a much smaller model, not knowledge for hermes3:3b.
- `affaan-m/ECC` (MIT). The GitHub description calls it an agent harness performance optimization system, and its README advertises 72 agents, 328 skills, and 99 command shims (README figures, not recounted here). It is not imported. A later hand-picked, defensive-only subset would need its own review.
- `n8n-io/n8n` — `LICENSE.md` is a Sustainable Use License, with a separate Enterprise licence for `.ee` files. It is a workflow product, not a knowledge pack.
- `kortix-ai/CompanyOS` — `LICENSE` on branch `dev` is Elastic License 2.0 (hosted-service and other limitations). A product, not pack text.
- `spree/spree` (BSD-3-Clause). E-commerce application, not pack text.
- `siteboon/claudecodeui` (AGPL-3.0). A web UI for coding agents, not pack text.
- `xonsh/xonsh` — LICENSE is a BSD-style redistributable licence (xonsh developers, 2015–2016); GitHub API listed `NOASSERTION`. A shell, not pack text.
- `cashew-labs/libretto` (MIT). A browser-automation toolkit. Its README lists capturing network traffic to reverse-engineer site APIs among its uses, which is why it is skipped under the defensive-only rule.
- `Wei-Shaw/claude-relay-service` (MIT per the GitHub API). A relay / account-pooling service. Do not install from this pack. Any terms-of-service or security concerns raised elsewhere were not re-tested here and are unchecked.

## Tools, not knowledge (possible later work, unmeasured)
- `firecrawl/firecrawl` (AGPL-3.0). Could later help turn owner-picked pages into text. Copyleft and any cloud features need a separate review. Not imported.
- `openvinotoolkit/openvino` (Apache-2.0). An inference toolkit. A later side-by-side speed test against the current Ollama path might be worth doing; no such measurement is claimed here, and official Ollama support was not independently checked.

Status: supported (licences and the cited README/API descriptions as of 3 Dec 2026 NZDT).
