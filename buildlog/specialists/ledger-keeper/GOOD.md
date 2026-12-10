Evidence bar: a challenge to these classes is escalated only with strong evidence (a reproduced measurement with command, sha, dataset hash and output file; a reproduced benchmark on data the proposer did not write; or a deterministic proof). Ideas without that stay ideas. See LOOP.md.

These are the habits that keep the build log true, short, and usable the next time someone starts a card.

## 1. Append, then render

**What it is.** The tool checks the chain, gives the next id, links it to the previous row, and rewrites buildlog/LEDGER.md. The chain file and the page are committed together.

**How to spot it.** The header of LEDGER.md says the page is generated. A new id is the next number, and the previous hash matches the row above.

**Example.** L-0074 stayed INCONCLUSIVE and UNVERIFIED: four FAILED rows were appended, check was clean, and that session did not re-run the Overseer's original commands. Its do-not-retry line says never edit L-0070 to L-0073.

**Rule.** AGENTS-READ-FIRST section 4. BOTS.md section 5.

## 2. A correction is a new row

**What it is.** A new row's supersedes field names the old id and the exact bit that changed. The old row stays as it was written.

**How to spot it.** The new row is often INCONCLUSIVE and UNVERIFIED, and it says the old row is not edited.

**Example.** In buildlog/ledger/entries.jsonl: L-0085 supersedes only L-0076's why sentence, and L-0086 supersedes L-0077's missing ruling citation. L-0087 corrects L-0080's line-70 cite (OQ-25: cite the heading). L-0041 (WORKED, REPRODUCED) supersedes L-0032 for the 9714560b verdict only, and covers sha da22965e only.

**Rule.** AGENTS-READ-FIRST section 4. The docstring of buildlog/tools/buildlog.py.

## 3. Reproduced means someone else re-ran it, and a split is written when only part was

**What it is.** REPRODUCED means the Overseer or the Measurer re-ran the command. The author's own run stays UNVERIFIED until then. When only part of a claim was re-run, the row says which part.

**How to spot it.** WORKED is refused without REPRODUCED, and refused when the command starts with NONE. A split sits in the result, and the top-level word covers only the re-run half.

**Example.** L-0077 (WORKED, REPRODUCED): 44/45 to 40/45 on e2a0de64 is the reproduced part; the install lines stay UNVERIFIED (buildlog/playbooks/analysis/test-all-needs-uv-on-path-pr128.md; PP-13). L-0076: the mechanism is REPRODUCED, and the live hermes run stays UNVERIFIED. PP-07 cites L-0004 and L-0011: the author's claims were false, and a re-run caught them.

**Rule.** H2. BOTS.md section 5.

## 4. Dead ends and patterns cite an id and say how strong they are

**What it is.** A dead end names the ledger id, the cause, and the unless. A pattern names the id and a strength: Strong, Medium, or an adopted rule.

**How to spot it.** The unless is a concrete condition, or Never. Thin evidence says it is thin.

**Example.** DE-01 cites L-0001 and says Unless: Never. DE-16's unless needs a later laptop measurement: 3 runs, at least 20 trials, raw arrays saved, drift within 20 percent. PP-01 cites L-0007 (0 HARD, 132 of 160, Strong). PP-06 says adopted rule, untested as a process (OQ-10). PP-11 records L-0046 as FAILED at f686e075 and WORKED at 84be5db6. PP-10 still says "PR #11 pending". PLAN.md section 1 records the merge. The draft buildlog/ledger/drafts/verdict-pr11-ab0e650b.json is not a ledger id. This page follows PLAN on the merge, and leaves "not yet reproduced" until a chain row is REPRODUCED.

**Rule.** BOTS.md section 5. The header of proven-patterns.md. H2.

## 5. Failures, limits and not-measured stay visible

**What it is.** Failures and partial results come first (H3). If it was not measured, the row says NOT MEASURED and who can measure it (H7). A limit is written down, and it does not quietly change the verdict.

**How to spot it.** The open-questions file says OQ-23 to OQ-31 are limits, and none of them changes a verdict.

**Example.** L-0016 (INCONCLUSIVE, UNVERIFIED): recall rose on a held-out set and collapsed on an unseen one, and the bar was reported while the test still exited OK. L-0019 (FAILED): 156 of 160 was a forecast (DE-11). OQ-18: a CLAIMED line shows a status line was written. L-0025 stays INCONCLUSIVE.

**Rule.** H3. H4. H7. AGENTS-READ-FIRST section 5.

## 6. One commit, one verdict, one exact command

**What it is.** A verdict covers one sha. The command is the exact string someone else can run. After any edit, the number is re-run (AGENTS-READ-FIRST section 2).

**How to spot it.** The do-not-retry line names that sha. A new commit gets a new verdict.

**Example.** L-0046 is FAILED at f686e075 and WORKED only at 84be5db6 (PP-11). L-0041 covers da22965e only. L-0011: the author reported green at 2157660 without re-running after the last edit, and the re-run found the head red, gates exiting 1.

**Rule.** H1. PP-11. AGENTS-READ-FIRST section 2.

## 7. The sample size is said in plain words

**What it is.** Zero errors on n items only shows the error rate is below about 3/n at 95 percent confidence (H5). The bound goes in the row. It is not written as proof of zero.

**How to spot it.** The why states the bound, and a small n stays INCONCLUSIVE when that is all it can show.

**Example.** L-0062: 0 of 80 is about 3.75 percent (3/80). The verdict stays INCONCLUSIVE and the claim stays UNVERIFIED until a second reader matches the STATUS lines (OQ-18). Section 2 of buildlog/cards/H-20261209-ledger-failed-51-63-66-67.md: n=4 proves those four rows are on the chain. Section 4: claiming that session re-ran the Overseer would over-claim.

**Rule.** H5. H2.

## 8. Questions stay questions, and verified stays rare

**What it is.** Verified is a deterministic parse plus a certificate an independent checker has re-validated (R1). Model text and memory text stay supported or likely. An open question keeps its default and how to find out.

**How to spot it.** Holdout results are labelled bot-controlled. The question is still a question.

**Example.** PP-03 (L-0015): a stored fact is a verbatim span, 28 of 28 by byte equality, strength Medium, span selection still open. OQ-9, with the L-0029 note: without the owner's own held-out questions, gates stay provisional, and a bot-controlled holdout is labelled as such. OQ-22: renumber with `buildlog.py add` at merge time, and leave both L-0026 rows as written.

**Rule.** R1. OQ-9. L-0029. DE-10.

## Ideas, not escalated

- Class 1. File the check line and the render line with the commit. Unmeasured.
- Class 3. Put the split in the first line of the row, as the playbook header does for L-0077. The PR #128 note re-ran nothing new.
- Class 4. After a merge is recorded in PLAN, leave "not yet reproduced" on the pattern until a chain row is REPRODUCED. Unmeasured as a habit.
- Class 5. Lead each lesson line with the failure, the limit, or who can measure the gap. OQ-10 is still open on whether the card loop itself cuts reject rounds.
- Class 7. Ask the entry template to include the 3/n line whenever the result is zero errors. Making that compulsory would be a new gate, so it stays an idea.
