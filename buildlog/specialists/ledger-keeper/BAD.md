Evidence bar: a challenge to these classes is escalated only with strong evidence (a reproduced measurement with command, sha, dataset hash and output file; a reproduced benchmark on data the proposer did not write; or a deterministic proof). Ideas without that stay ideas. See LOOP.md.

These are the ways a ledger row, or a lesson drawn from one, stops being a record you can trust.

## 1. Rewriting a row

**What it is.** A row already on the chain is changed, or another branch's bytes are pasted under an id the chain already uses. The ledger page is edited by hand.

**How to spot it.** `buildlog.py check` reports a hash mismatch, or the previous hash does not match. The header of buildlog/LEDGER.md says the page is generated.

**Example.** Section 4 of buildlog/cards/H-20261209-ledger-failed-51-63-66-67.md: copying PR #77 without re-chaining collides with master's L-0069, and editing old entries breaks the hash chain. L-0074 (INCONCLUSIVE, UNVERIFIED) says never edit L-0070 to L-0073. L-0085 supersedes only L-0076's why sentence and leaves L-0076 in place. OQ-22: do not edit either L-0026.

**Rule.** AGENTS-READ-FIRST section 4. BOTS.md section 5. The docstring of buildlog/tools/buildlog.py.

## 2. A claim upgraded past what was re-run

**What it is.** The row says REPRODUCED, or WORKED, for a part the Overseer or the Measurer did not re-run.

**How to spot it.** Read the top-level status, then any split, then the command. The tool refuses WORKED unless the status is REPRODUCED and the command is a real one.

**Example.** L-0004 (FAILED, REPRODUCED): the builder's pull-request text was trusted, and both claims were false. L-0077 is WORKED with top-level REPRODUCED, and its split keeps the install lines UNVERIFIED. The reproduced half is 44/45 to 40/45 on e2a0de64 (buildlog/playbooks/analysis/test-all-needs-uv-on-path-pr128.md). The drafts in buildlog/ledger/drafts/verdicts-9-10-11-README.md stay INCONCLUSIVE and UNVERIFIED, because the author cannot read the review files. They are not ledger ids.

**Rule.** H2. BOTS.md section 5.

## 3. A lesson with no ledger id, or a closed door that was never failed

**What it is.** A pattern or a dead end names no ledger id, or a door is called shut when the command never ran and no test failed first.

**How to spot it.** The line has no L-id, or the recorded command was never run against the code it names.

**Example.** PP-09's evidence is "Every PR #9 review from 8ff980d on", with no ledger id. DE-23 and DE-24, from L-0081 (PR #114), L-0082 (PR #116), L-0083 (PR #120) and L-0080 (PR #122): the gate needs pytest, which the pinned environment lacks; a mutant command runs 0 tests and exits 5; finding 3 is called closed with no test; L-0080 calls a line-54 rule proven though no run path calls the guard.

**Rule.** BOTS.md section 5. DE-23. DE-24. An adopted rule after repeated failures is allowed by the proven-patterns.md header, and that line must say so.

## 4. A number or a forecast written as a result

**What it is.** A hoped-for count, or an exit code taken from the code rather than from a run, is written down as if it had been measured.

**How to spot it.** The command did not parse the questions, the card expects an exit that was not observed, or the command contains the author's own PATH.

**Example.** L-0019 (FAILED, REPRODUCED) said a typed IR would lift recall from 132 to 156 out of 160. The result says the prototype evaluates hand-written terms and has no parser (DE-11; PLAN.md section 2). L-0079 (PR #115, FAILED) pins a line to "Expect rc 1" and hard-codes the author's PATH (DE-21, DE-22).

**Rule.** H1. H4. DE-11. DE-21. DE-22.

## 5. The bad news buried, or a small sample treated as proof

**What it is.** The failure sits under a test that still finishes cleanly, or a handful of items is treated as settled. REPRODUCED means someone re-ran the command. The verdict can still be INCONCLUSIVE.

**How to spot it.** The first lines are a pass, and the miss is lower down. Zero errors on a small n is written as a rate of zero.

**Example.** L-0016 (INCONCLUSIVE, UNVERIFIED): the bar was not met, and the unit test still exits OK (DE-14). L-0022 (INCONCLUSIVE, REPRODUCED): on 8 items the scores were 7 of 8, then 8 of 8, and the why says 8 items is far too few. L-0011's do-not-retry line cites H3 for "re-run after every edit". Section 2 of AGENTS-READ-FIRST is that re-run rule. H3 is "report failures first".

**Rule.** H3. H5. DE-14.

## 6. A clean check treated as the whole truth

**What it is.** A clean `check` is treated as proof that drafts, deleted rows and old commands are sound. `check` walks the rows still in the file. It does not re-run old commands.

**How to spot it.** OQ-28 says dropping L-0082 and L-0083 still prints "81 entries, 0 problems".

**Example.** L-0070 (FAILED, REPRODUCED, PR #51): a crafted key rendered a WORKED-looking heading, and the chain check still reported 68 entries, 0 problems. L-0074 stayed INCONCLUSIVE and UNVERIFIED with a clean check, because that session did not re-run the Overseer's commands.

**Rule.** H1. OQ-28. BOTS.md section 5.

## 7. The word verified used for a model, a test pass, or a memory sentence

**What it is.** Something the model said, a test the caller supplied, or a memory line is labelled verified.

**How to spot it.** The result says verified, or confidence 1.0, next to model output, a passing test, or a shared word.

**Example.** L-0003 (FAILED, REPRODUCED): a memory answer was called verified for a shared word of three or more letters. Seven of seven wrong answers were marked that way (DE-03). L-0009 (FAILED, REPRODUCED): code that passed the caller's tests came back verified, confidence 1.0, for wrong code (DE-06).

**Rule.** R1. DE-03. DE-06. AGENTS-READ-FIRST section 6.

## 8. Owner data, a secret, or the live vault written into the log

**What it is.** The owner's notes, a sealed set, a secret, or a path to the live vault is committed into the ledger.

**How to spot it.** A new row holds vault text, a token, or a path that points at the original vault.

**Example.** no repo example yet.

**Rule.** R2. R3.

## Ideas, not escalated

- Class 6. After a clean check, compare the entry count and the last hash with the Overseer's post-merge line (OQ-28). No reproduced measurement is attached here.
- Class 2. Read a split before trusting the top-level word. The PR #128 analysis shows this for L-0077. How often a reader misses it is not measured here.
- Class 3. Confirm every new pattern or dead-end line has a ledger id, or is labelled as an adopted rule. No reproduced run of that check is attached here.
- Class 5. Put the failed bar, or the 3/n bound, in the first line of the why (H3, H5).
- Class 8. Look for a live-vault path or a sealed-set body before adding a row (R2, R3). No scan here has a reproduced result.
