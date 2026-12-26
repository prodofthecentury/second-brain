# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261226-repo-cursor-skills
- Author bot: Cursor cloud agent (Specialist 1)
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 108 entries, 0 problems (master `4fcd36122bd21ea0945cb3d940243adec37293dd`). `search repo cursor skills` -> no entries. `search phd tight-handoffs` -> no entries. Dead-ends checked: DE-12 (keep each skill short; one card), DE-24 (do not call a skill proven without a later reader). Patterns: PP-06 (card before the change). PLAN.md has no Cursor-skills step; this card does not invent or loosen a PLAN gate. No approved SKILL.md bodies were present on master, in open PRs, or in GitHub search at the time of this card.

## 1. Hypothesis (one sentence)
If we add five shared Cursor skills at `.cursor/skills/{phd,tight-handoffs,pre-flight-scope-conflict-check,break-it-edge-case-checklist,no-spin-unblock-rule}/SKILL.md`, then a checkout of this PR contains those five files with `name` and `description` frontmatter, `python3 buildlog/tools/buildlog.py check` still reports 0 problems, counted lines stay at most 300, and no production Python, tests, or vault files change.

## 2. Gates (fixed now; cannot be changed after the skill files are written)
- Hard gates (any failure = FAILED):
  - This card is committed before any `.cursor/skills/` file.
  - Exactly these five paths exist, each a `SKILL.md` whose YAML `name` matches the directory slug and whose `description` starts with `Use when`.
  - `git diff --name-only origin/master...HEAD` lists only this card, the five skill files, and (after measurement) `buildlog/ledger/entries.jsonl` plus `buildlog/LEDGER.md`.
  - No path under `scripts/`, tests, `brain/`, vault copies, gates, frozen ids, harness, scorer, pinned env, QUEUE.md, or loop-allowlist.txt.
  - Counted lines: `git diff --numstat origin/master...HEAD`, excluding `buildlog/cards/`, `buildlog/ledger/entries.jsonl`, and `buildlog/LEDGER.md`, sum of added+deleted is at most 300.
  - `python3 buildlog/tools/buildlog.py check` exits 0 with 0 problems.
- Measure: the name-only diff, the counted-line numstat, a frontmatter check of the five files, and `python3 buildlog/tools/buildlog.py check`. Dataset hash: NONE (docs only). Machine: cloud Linux box.
- Sample-size note: n=5 skill files. This proves those files are present and well-formed. It does not prove that agents follow the skills.

## 3. Smallest change that tests it
This card first. Then the five `SKILL.md` files only. Then one ledger entry via `buildlog.py add`. No engine, harness, allowlist, QUEUE, tests, or vault edits. Aim well under 300 counted lines.

## 4. How it could fool us
A skill that restates AGENTS.md loosely could still leave agents skipping HALT, live-vault, or "verified" rules. Presence of files is not compliance. Calling the skills proven because they exist would over-claim (DE-24). Writing unapproved extra skills or production code would widen scope.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
