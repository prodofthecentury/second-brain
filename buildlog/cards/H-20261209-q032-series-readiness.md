# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-q032-series-readiness
- Author bot: Cursor cloud helper (docs-only; does not claim Q-032..Q-037)
- Area: laptop (process; docs only, no engine code)
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search readiness` / `series claim` / `runner_cancel` / `redaction` / `claim-release` / `R8` (69 entries, 0 problems). No readiness-checklist playbook hit. Existing binding sources: v4 series card `H-20261203-reason-bench-repeat-series-v4.md`, Codex extension `H-20261204-codex-second-runner-v2.md` / v3, allowlist claim-guard card `H-20261203-allowlist-claim-guard-reads.md`, `AGENTS.md` §6 R1–R9, `SHARED-RUNNER-GOAL.md`, allowlist lines 57–96. Dead-ends: DE-15 (public queue), DE-14 (unenforced bars). Analysis playbooks under `buildlog/playbooks/analysis/` are not runner checklists.

## 1. Hypothesis (one sentence)
If laptop runners (Antigravity and Codex) have one concise UNVERIFIED/PENDING readiness checklist that points at the already-merged R1–R9, series-claim-reads, PATH-pin preflight, 3 h `runner_cancel`, output redaction, and claim-release rules for Q-032..Q-037, then they can pass the same pre-claim and pre-run gates without inventing a second card or editing QUEUE/allowlist, and without claiming any series task from this helper PR.

## 2. Gates (fixed now; cannot be changed after the playbook lands)
- Hard: docs only. `git diff --stat origin/master` lists only this card and files under `buildlog/playbooks/` (plus optional README table row). Nothing under `scripts/`, `.github/`, harness, gates, QUEUE.md, `loop-allowlist.txt`, HALT, pins, status branches, or sealed data.
- Hard: no CLAIMED/WORKING line is written to `antigravity/status` or `codex/status` by this PR. This helper does not take Q-032..Q-037.
- Hard: the checklist does not invent thresholds, commands, or release rules; every actionable line cites an existing master source (AGENTS.md §6, allowlist block, v4 card, or Codex second-runner card). Where sources disagree, AGENTS.md R8 claim-release override and the v4/Codex cards win for series tasks.
- Hard: playbook outcome stays PENDING / claim_status UNVERIFIED until a laptop runner uses it on a real series claim and a second reader matches STATUS lines to artifacts.
- Soft (not measured here): checklist is one short file a runner can scan before claim; NOT MEASURED on the laptop.

## 3. Smallest change that tests it
Commit 1: this card only. Commit 2: `buildlog/playbooks/q032-series-readiness-checklist.md` (UNVERIFIED/PENDING) and a one-row index update in `buildlog/playbooks/README.md`. No ledger entry required for docs-only (optional INCONCLUSIVE later if Overseer asks). Aim < 200 lines total.

## 4. How it could fool us
A checklist that quietly rewrites a gate (e.g. treating PR-OPEN as claim release, or softening fail-closed claim reads). A helper that looks like a claim or a QUEUE edit. Duplicating the full v4 card so two "binding" texts drift. Labelling the checklist WORKED without a laptop use.

## 5. Kill condition
After 2 fix rounds that still invent rules, touch QUEUE/allowlist, or claim a series task, stop. Log FAILED. Do not edit the frozen v4 or Codex cards in place.
