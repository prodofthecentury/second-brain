# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261211-multipass-consensus
- Author bot: Cursor cloud agent
- Area: memory
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on master `6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0` -> 93 entries, 0 problems. `search consensus`, `search supersession`, and `search multi-pass` -> no rows. `search archive` printed L-0070, L-0076, L-0078, L-0089, L-0090, L-0093 because the substring occurs in unrelated harness, process, and laptop rows; none is a compressed fact archive or a vote on an edit. Dead-ends read, not reopened: DE-07 (unless: never as judge; it can propose, rank and format), DE-03 (word overlap is never verification), DE-09, DE-10. Patterns read: PP-01, PP-03, PP-05. This card adds no ledger row and no L-number.

## 1. Hypothesis (one sentence)
If several independent fully local checks, preferring non-model voters (a deterministic parser, a date or number check, and a source-span byte match), vote yes or no on "is this a fact" and "should this edit apply", and nothing is applied until a shadow run's wrong-apply rate meets a bar the Overseer fixes before any code, then a later build can apply low-stakes edits and send fact-changing edits through that vote instead of owner review, without writing new fact text, without calling a model vote verified, and with every applied edit restorable from the OQ-2 compressed archive.

## 2. Gates (fixed now; a later code card cannot loosen these)
This PR is docs only. It does not switch the mechanism on. PLAN.md Step 7 stays as written: supersession is a proposal to the owner, G1 (unsafe auto atoms) = 0, G2 (over-merge) ≤ 1, `memory_verified_set == 0`, and facts are never silently dropped.

Hard gates for this PR (any failure = FAILED):
- Files: this card and `buildlog/open-questions.md` only. No engine, harness, scorer, tests, QUEUE, allowlist, pin, tag, or ledger edit. `python3 buildlog/tools/buildlog.py check` stays 93 entries, 0 problems.
- Every master row stays (OQ-1 through OQ-19, OQ-21, OQ-22, OQ-23 through OQ-28, OQ-31, and resolved OQ-20, OQ-29, OQ-30). The 11 Dec blocks are inserted after the owner table. They do not replace the file.

Hard gates for any later implementation (pre-registered here; not measured in this PR):
- Shadow mode first. Log each voter as yes, no, or abstain. Apply nothing. Write nothing to a vault or to an archive.
- Wrong-apply rate gate. A wrong apply is a vote that would have changed stored bytes when a checker that is not one of the voters rejects that change. The Overseer fixes the maximum rate, the minimum n, and the held-out set before any implementation code. This card sets no number. Until that ruling the rate is NOT MEASURED and the only mode is shadow. 0 errors on n only shows the rate is below about 3/n at 95% (H5).
- Low-stakes, explicit definition, fixed now. An edit is low-stakes only when all of these are true: it does not add, remove, replace, or rewrite any stored fact span; it does not change a date, number, name, quantity, or condition an answer could cite; it does not move a current note or fact out of the main vault view; the previous bytes are already in the OQ-2 compressed archive (path, original hash, date) before the edit is shown; it is not a web clip written into a note. Anything else is fact-changing and must not auto-apply.
- Every auto-applied edit is reversible by restoring those archived bytes exactly. No apply until that restore has been shown on a vault COPY. The real vault stays untouched (R2).
- Every voter is fully local. No cloud call, no external API, no online judge. Loopback only.
- Apply needs a strict majority of yes. An abstain, a missing vote, or a tie is not a yes (PP-01). At least one yes must come from a non-model voter. Repeated passes of the same model count as one voter (DE-07).
- A model vote is at most `supported` or `likely` (R1). Consensus never sets `verified`.
- Voters choose between verbatim spans already in the note (PP-03, byte equality of the chosen span). They must not write new fact text. Shared words are not a match (DE-03).

Measure for this PR: `python3 buildlog/tools/buildlog.py check` and `git diff --stat origin/master`. No dataset. Machine: cloud VM, not the laptop. Claim status UNVERIFIED. The wrong-apply rate is NOT MEASURED.

## 3. Smallest change that tests it
This card first. The next commit inserts the 11 Dec owner-decision blocks into `buildlog/open-questions.md`: OQ-9, OQ-7, OQ-2, OQ-5, the OQ-1 note (default stays 5/day), and the FULLY LOCAL constraint. No code. Well under 300 lines. No new engine rule, so no family test in this PR. A later code card owes a generated family test with must-not-fire neighbours (PP-04), in both SymPy modes.

## 4. How it could fool us
Counting repeated passes of the same model as independent votes. Letting the voters grade their own agreement and calling that a wrong-apply rate. Redefining "low-stakes" after a failure. Treating a shadow log as an applied edit. Writing the real vault during a test. Using an online model as the judge. Treating shared words as a source-span match. Editing this card after code starts instead of writing a new card.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not implement the vote in this PR.

## Conflicts for the Overseer (not resolved here)
- **R1.** Only a deterministic parse plus an independent checker earns `verified`. A model vote is at most `supported` or `likely`. A majority of model yes-votes is not verification.
- **DE-07.** The 3B model is never a judge (L-0020: hermes3 9/20, with 9/11 false contradictions). The reopen condition is "Never as judge; it can propose, rank and format." That condition is not met. Correlated passes of the same model are not independent voters.
- **PP-03.** A stored fact is a verbatim span from the note, chosen by index (L-0015: 28/28 by byte equality; strength medium; span selection still open). Consensus may choose between spans. It may not compose new text.
- **FULLY LOCAL (11 Dec 2026, owner, non-negotiable).** The running brain makes no cloud calls, no external API calls, and never sends notes or queries out. OQ-5 is allowed only when every voter is local. The OQ-9 Antigravity pipeline, where an external model would author and score questions from vault context, is void as designed under this rule. Who writes the held-out set for the wrong-apply gate is still open: DE-10 and H6 forbid an agent-written visible set as a gate, and PP-05 still wants that set sealed and hashed before a freeze. This card does not create a set.
- Same-day clash, also unresolved: OQ-2 still defaults to always ask before anything moves, and PLAN Step 7 still says supersession is a proposal, while OQ-5 says fact-changing edits go through the vote instead of owner review. This card does not pick the winner and does not authorise a move. OQ-1 stays 5 proposals per day. R2: archive and edit trials stay on a vault COPY until the Overseer rules when, if ever, the shipped brain may write the real vault.
