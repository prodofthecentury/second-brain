# Ledger Keeper reference

This folder is reference material for the Ledger Keeper (buildlog/BOTS.md section 5). It is not a gate.

Gates come only from buildlog/PLAN.md. Changing a gate needs an Overseer ruling plus no Risk Gate STOP, recorded with `buildlog.py add`. This folder does not change a gate, an R-rule, an H-rule, a frozen id, or sealed data.

If a line here seems to disagree with buildlog/PLAN.md or buildlog/AGENTS-READ-FIRST.md, those two win. Read them again before acting on this folder.

## What is in here

- BRIEF.md: one page on what the Keeper looks for, and what it classes as bad or good.
- BAD.md: the bad classes, with ways to spot them and examples from this repo.
- GOOD.md: the good classes, with examples from this repo.
- LOOP.md: how the two deep-dive helpers hunt for better methods, and the evidence bar they must clear before a challenge goes any further.

Ideas at the bottom of BAD.md and GOOD.md are not escalated. They are not rules.

## For the Overseer: disagreements and tensions

These are places where the live files, or this reference, do not say the same thing. This PR does not edit those files. AGENTS-READ-FIRST and PLAN win wherever they differ from this folder.

1. **L-0011 cites H3 for "re-run after every edit".** AGENTS-READ-FIRST section 2 is that rule: a number is valid only for the sha it was measured on, and it is re-run after every edit. H3 is "report failures first". BAD.md follows AGENTS-READ-FIRST. L-0011 is not edited. A correction would be a new ledger row, and this PR adds none.

2. **PP-10 still says "PR #11 pending" and "fix not yet reproduced".** PLAN.md section 1 says PR #11 merged at ab0e650b, with an Overseer WORKED. The draft buildlog/ledger/drafts/verdict-pr11-ab0e650b.json is not on the chain. It records the ruling as INCONCLUSIVE and UNVERIFIED, because the review file is not in the repo and the drafting author cannot read it. GOOD.md follows PLAN on the merge, and follows H2 on the claim: a relay this Keeper cannot re-read stays UNVERIFIED. PP-10 is not edited.

3. **PP-09 has no ledger id.** Its evidence is "Every PR #9 review from 8ff980d on", and its strength says Strong. BOTS.md section 5 says never add a pattern without a ledger id. The header of proven-patterns.md also allows a rule the Overseer has adopted after repeated failures. BAD.md treats a new Strong line with no L-id as the bad class. It does not delete PP-09. This is a tension with BOTS.md, not with PLAN.md. The Overseer can say whether those PR #9 reviews count as the citation.

4. **The lesson files are longer than "about one page".** BOTS.md section 5 asks for about one page each. AGENTS-READ-FIRST says the dead-end and pattern files are short on purpose. On this checkout, `wc -w buildlog/known-dead-ends.md buildlog/proven-patterns.md buildlog/open-questions.md` printed 1439, 750 and 1266 words, in that order (local, UNVERIFIED, not re-run by another bot). This reference does not trim them. Dropping a closed door to save space would hide a dead end. Completeness of those doors wins until the Overseer asks for a split. That length is not a new gate.

5. **This PR adds no ledger row and no hypothesis card.** AGENTS-READ-FIRST section 4 says to log every attempt, and section 1 says to commit a card before code. The owner ordered docs only, with no new L-numbers and no code. There is no code in this PR, so there is no card. A later Keeper pass can record the doc PR if the Overseer wants a row.

No other disagreement with PLAN.md or AGENTS-READ-FIRST was found. R6 (one worker) is unchanged: the two deep dives were owner-ordered for this reference, and they are not a second Builder.
