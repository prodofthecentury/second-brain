# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261202-gork-executes-risk-gate
- Author bot: Cursor cloud agent
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` -> 29 entries, 0 problems (master `51f1250aa0affbdf08259f1949bff86f3adcb8fe`). `search owner-only` -> L-0026 (FAILED), L-0027 (FAILED), L-0029 (INCONCLUSIVE). `search delegation` and `search risk` -> L-0029 only. Dead-ends and patterns checked, not edited: DE-10 (agent-visible held-out; owner-sealed only), DE-15 (public queue), PP-05 (owner-sealed held-out), OQ-9 (owner-written held-out). This card does not retry L-0026 or L-0027. L-0027's retry text still says the loop must "Stop and wait for the owner on any owner-only or approval step." L-0029 is the later owner decision and asks for these docs edits. Following that old sentence would leave the lines L-0029 says are stale.
- Source ruling: the Overseer's review of PR #18, as supplied for this task (required lines plus the sentence below). GitHub reviews and issue comments on PR #18 were empty when checked; this card does not claim a GitHub review body was re-read.

## 1. Hypothesis (one sentence)
If the Overseer's listed lines stop saying the owner merges, pins, and holds the signing key, and instead say "formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP", while the laptop agent still refuses those items, then a reader of those lines no longer treats the owner as the executor, and HALT, no secrets, no laptop push to master, and a reviewed merged PR for allowlist changes stay in place.

## 2. Gates (fixed now, from the Overseer's required list on PR #18; cannot be changed after this card)
- Hard gates (any failure = FAILED):
  - The in-scope lines below contain the sentence "formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP".
  - R5 names those items as Risk-Gate items and never laptop actions. The laptop agent still refuses them.
  - "owner-merged" on the allowlist-change line becomes "a reviewed, merged PR". Allowlist actions are not widened.
  - HALT, no secrets, and no laptop pushes to master stay.
  - Holdout results on the decision lines are labelled 'bot-controlled holdout' and cannot by themselves reach 'verified'.
  - Untouched: AGENTS.md lines for held-out secrecy and sealed gates (46, 64, 88 and the same lines in AGENTS-READ-FIRST), OQ-9, DE-10, DE-15, PP-05, README.md atom/CLI owner-approval lines, and every existing ledger entry.
  - Docs only. No tools/, scripts/, tests, CI, harness, scorer, or sealed data.
  - `python3 buildlog/tools/buildlog.py check` exits 0 after one new entry is appended with `add` (which renders). No hand-edited ledger id.
- In-scope lines, re-checked on `51f1250a` (same numbers as `86fc065a` for these files): AGENTS.md 23, 36, 39, 45, 109, 116; buildlog/ANTIGRAVITY-LOOP-GOAL.md 3, 6, 12, 23, 30, 44; buildlog/AGENTS-READ-FIRST.md 55; buildlog/playbooks/README.md 7; buildlog/playbooks/agent-without-connector.md 17, 23, 29, 31-33, 49, 65; buildlog/loop-allowlist.txt 4; buildlog/PLAN.md 56. The playbook's line 14 is the same risk-acceptance sentence as AGENTS.md 36; it is included so that file does not keep "owner-only items stay forbidden" next to the new R5.
- Measure: `python3 buildlog/tools/buildlog.py check` on this branch. No dataset. No laptop run.
- Sample-size note: this is a wording check, not an error rate. n does not apply. Claim status stays UNVERIFIED until another bot re-reads the lines.

## 3. Smallest change that tests it
This card first. Then the listed lines only, plus one ledger entry via `buildlog.py add` and `render`. Aim well under 300 changed lines. No keyword lists, no corpus strings, no engine code. Both SymPy modes are unchanged because no engine rule is added.

## 4. How it could fool us
- A duplicate sentence outside the list still says the owner merges (AGENTS.md line 14, AGENTS-READ-FIRST line 5, BOTS.md, other PLAN.md exits). A bot can follow the stale copy. Those stay for an Overseer ruling; this card does not silently "fix" them.
- Reading "no Risk Gate STOP" as permission to proceed when the Risk Gate is silent. Silence is WAIT. PR #19 (open) states the GO / GO-WITH-CHANGES / STOP procedure; this card does not copy that section.
- Rewording loop-allowlist.txt so a new action becomes allowed. Only the owner-only comment line may change.
- Calling the result WORKED. WORKED needs REPRODUCED. This author only checks the words.
- Editing PP-05 or DE-10 to match bot-controlled holdout. They stay owner-sealed on purpose, and that tension is reported, not resolved here.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
