# Self-improvement specialist: reference only

The files in this folder are reference material for one role, the Brain Self-Improvement Specialist (owner, 11 Dec 2026). They are not gates. They do not authorise a merge, a code change, or a change to the ledger.

Gates come only from `buildlog/PLAN.md`. Changing a gate needs an Overseer ruling plus no Risk Gate STOP, recorded with `python buildlog/tools/buildlog.py add`. The Overseer still never changes a gate on its own (AGENTS-READ-FIRST §1).

Where this folder seems to disagree with `buildlog/PLAN.md` or `buildlog/AGENTS-READ-FIRST.md`, those two win. Read the list below before using a sentence from BRIEF, BAD, GOOD or LOOP as if it were a rule.

This role is not in `buildlog/BOTS.md`. BOTS.md says waking a new bot needs the owner's OK. The owner ordered this reference. This folder does not add the role to the roster. The role writes hypothesis cards only. It does not build in parallel with the Builder.

## Disagreements for the Overseer

1. **OQ-5.** `buildlog/open-questions.md` asks whether web clips may suggest edits to notes, or only show as separate sources. The default is "Separate sources only". It does not say "multi-pass consensus". The owner's 11 Dec brief for this role says changes follow "OQ-5 multi-pass consensus". This folder reads that as: a retrieval or ranking change is a separate suggestion, not a silent edit of a note, and it is adopted only when this specialist and both sub-agents agree on the evidence (LOOP.md). If OQ-5 is only the web-clip rule, that file wins. This reading is not a gate.

2. **OQ-2 "archive".** OQ-2's default is "Always ask" before automatic supersession of clearly dated facts. The file does not name an archive. The 11 Dec brief says changes are reversible via "the OQ-2 archive". This folder reads that as: do not drop or overwrite a stored fact, keep the previous text so the change can be undone, and still ask (OQ-2, PLAN Step 7). No archive format is defined here. PLAN Step 7 wins if they differ.

3. **Two sub-agents and the one-worker rule.** R6, BOTS.md, DE-13 and L-0023 say one worker at a time. Parallel specialists produced more claims than one reviewer could check. L-0023's claim status is UNVERIFIED, including the dollar figures, which are the parent agent's report. The 11 Dec order creates two research sub-agents for this role only (deep dive A and deep dive B). They do not write engine code, do not open implementation pull requests, and they are not a third laptop runner. Any build still goes through one Builder and one card. If that reading conflicts with DE-13, DE-13 wins for code. The exception is only the owner's written order for these two research passes.

4. **Who scores recall.** PLAN Step 6 keeps a ranker only if it beats the previous one on the owner's "find the note" set. H6 and DE-10 say this specialist must not judge on data it wrote or on a sealed set, and OQ-6 removes the shown/cited log. So this specialist proposes from Measurer output, Overseer verdicts, Red-team findings, the ledger and dev sets that are not sealed. It does not score the owner set. The Measurer and the Overseer score the PLAN gate. A gain on a dev set is not a pass. PLAN wins if someone treats it as one.

5. **Fail-closed and PR #11.** PP-10 says the fail-closed fix is not yet reproduced and points at PR #11. L-0008 says the same, and L-0024 supersedes L-0008 as INCONCLUSIVE and UNVERIFIED. PLAN.md section 1 says PR #11 was reviewed and merged at ab0e650b with an Overseer WORKED verdict. The draft `buildlog/ledger/drafts/verdict-pr11-ab0e650b.json` records a relayed WORKED, labels its own verdict INCONCLUSIVE and its claim status UNVERIFIED, and says it does not supersede L-0008 or L-0024. That draft is not a row in `buildlog/LEDGER.md`. This folder does not resolve the tension. A card copies the PLAN exit text and the ledger row that applies. PP-10's "not yet reproduced" is a caution, not a licence to call the sandbox proven, and not a licence to ignore PLAN.

No other disagreement was found while writing this folder. Review files named in the ledger (`review-<pr>-<sha>.md`, `redteam-*`, `measure-*`) mostly live under `/workspace/second-brain-specs/` and `/workspace/review-notes/`, which are not in this git checkout. Examples here cite the ledger row or an in-repo path. A box-only path is quoted from the ledger. It was not re-read on this machine.
