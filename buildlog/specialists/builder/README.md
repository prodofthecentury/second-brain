# Builder reference (not gates)

This folder is **reference** for the Brain Builder specialist and its two deep dives (A = bad patterns, B = good patterns). It is not a gate, a scorer, or a ledger.

Gates come only from `buildlog/PLAN.md`. Changing a gate needs an Overseer ruling plus no Risk Gate STOP, recorded with `python buildlog/tools/buildlog.py add`. The Overseer does not change a gate on its own. (AGENTS-READ-FIRST section 1 step 4, and section 6.)

If anything here seems to disagree with `PLAN.md` or `buildlog/AGENTS-READ-FIRST.md`, **those win**. The readings below are for the Overseer to confirm. This folder does not override them.

Files: `BRIEF.md` (one-page classes), `BAD.md` and `GOOD.md` (the two deep dives), `LOOP.md` (how a later challenge is allowed to change this folder).

## Readings for the Overseer

1. **About 300 changed lines is an aim in PLAN.md section 2 and in BOTS.md, not a gate added here.** DE-12 (L-0017) says a spec over about 300 lines must be split. DE-20's "at most 300 lines" is the retry condition for that vault-guard dead end. L-0093 FAILED because the card had cited that condition and the diff was +2447/−1. A large diff is a warning in this folder. It is a failure when the card or a dead-end already fixed the number.

2. **One Builder on one card.** BOTS.md section 2 says one Builder, never two, on the current card. DE-13 cites L-0023 (claim status UNVERIFIED): the tried field records 7 reviews on PR #9 and 9 on PR #10, and 0 of those PRs merged as of 2 Dec 2026 06:00 NZDT. DE-13's "unless" is three gated merges of the one-worker loop, plus the owner's OK. PLAN.md later records PRs #9, #10 and #11 as merged with an Overseer WORKED, so the merge-count half may already be met. The owner's written OK in AGENTS-READ-FIRST R6 (3 Dec 2026) is for exactly two laptop queue runners (Antigravity and Codex) under section 6 R8 and R9. This folder reads that as queue runners, not as two Builders on the same card.

3. **PP-06 is required; OQ-10 is still open.** The one-page card, committed before code, with at most two fix rounds, is an adopted rule. PP-06 says it is untested as a process. OQ-10 asks whether it cuts reject rounds. This folder follows the rule. It does not claim the saving has been measured.

4. **A one-line fix inside the two rounds is PP-11, not a third round.** L-0046 (PR #27) was FAILED at `f686e075` and WORKED at `84be5db6` after one line, with no force-push. A verdict covers that commit only. A third round, a force-push, or a gate edited after code starts is the bad pattern (DE-20, L-0072, L-0073).

5. **Held-out data.** DE-10: agent-written, agent-visible held-out sets are never gates (L-0010). After the 2 Dec 2026 delegation (L-0029, PP-05), a holdout result is labelled bot-controlled holdout and cannot by itself reach verified. This folder follows both sentences.

6. **A FAILED row can still be UNVERIFIED.** L-0072 and L-0073 are FAILED, and their claim status is UNVERIFIED, because the Overseer re-ran no command. The PR #67 force-push is recorded as Builder-reported. L-0034's "3rd fail" sentence is Builder-reported and was not independently checked by the Ledger Keeper. This folder uses those rows for the lesson and does not treat the unreproduced counts as verified numbers (H2).

7. **Ledger rows are append-only for the Builder.** AGENTS-READ-FIRST section 4: never edit or delete an entry; corrections are new rows with `supersedes` (L-0089 does this to clauses of L-0084). L-0027 records one Overseer-approved edit of unmerged L-0025, immutable after merge. This folder does not hand that exception to the Builder.

The first deep-dive pass (11 Dec 2026, local repo only) found no strong evidence that would change these classes. The notes in `BAD.md`, `GOOD.md` and `LOOP.md` were not escalated.
