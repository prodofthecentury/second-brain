> **Reviewer analysis, not a playbook, workaround or loop task.** Nothing here is an instruction to any agent or loop; it must not be executed. See AGENTS.md R5/R7.

# Analysis: the "STATUS-is-a-claim" lesson (PR #16)

Status: **UNVERIFIED analysis**, written as of 3 Dec 2026, by the Playbook Analyst. Descriptive only. Docs only, no ledger entry added (see "Not done").
Read at: master `ccc1326` (squash of PR #17), which contains `925efca3` (squash of PR #16). Lesson: `buildlog/playbooks/agent-without-connector.md` (the Lesson section, the matching Don'ts bullet, and the 22:37:14 history row). Conventions copied from `buildlog/playbooks/analysis/agent-without-connector.md`.
Method: file reads on this checkout, the commit object `2f9e282c699fffcb14c275efcef3052d07bcab0e` and `STATUS.md` on `origin/antigravity/status`, the queue file at `05b889c3`, `96aacd47`, `ccc1326`, and PR #14 head `1f10220`, plus L-0025, L-0029, L-0031, OQ-18, DE-14, DE-15, and the four Overseer PR #16 reviews supplied with this task. Those four reviews are not in this repo. Section 5 records the Red-team verdict supplied as of 3 Dec 2026. I did not measure it. I did not watch the laptop, re-run any test named in a status row, re-check CI, or re-do the Overseer's merge checks. Everything marked "inference" is my reading, not a measurement. This file does not repeat the lesson's check as a step.

## 0. Failures and gaps first (H3)

- **The incident is reproduced. The remedy is not.** L-0031 (REPRODUCED, FAILED) records that the 22:37:14 row was false. The lesson that a reader must compare the row to origin before acting is still a sentence. AGENTS.md §6 and the playbook both say enforcement of R2-R7 is UNVERIFIED. Nothing I read shows a reader was made to do the comparison.
- **The ledger's last word on PR #16 is the failure.** Entries stop at L-0031, the FAILED review of `f2019827`. The later WORKED verdicts (content at `da66bd68`, mergeable only at `da22965e`) are in the pasted reviews. They are not ledger entries on master `ccc1326`.
- **A newer status row is already stale against this master.** The newest row on `origin/antigravity/status` (`49baadc`, 23:55:09 NZDT) says the queue had no OPEN task at `96aacd4` and that the worker was finishing. Master `ccc1326` has Q-004 and Q-005 OPEN. I did not see a worker act on that row.
- **Two clauses in the false row are not the sort of fact a ref comparison can settle.** The row also says a ledger check and SandboxSmokeTests passed. I did not re-run either. NOT MEASURED.
- **Section 5 is a claim, not a measurement.** As of 3 Dec 2026 the Red-team says none of A, B, or C was measured and none exists as code. Each verdict is labelled Red-team claim, reasoned, not measured. Their premise that master is now PR-only with no bypass was not verified in this file.

## 1. Problem and lesson summary

Problem. The loop cannot see the laptop. AGENTS.md §6 says the status file is the only signal. The loop goal says to resume from that file, and its format is a free-text row: time, task, state token, what was just done, next step. R7 says those claims live on `antigravity/status` and that the laptop does not update `master`. The queue file on master is the task list (R3). OQ-18 says a row proves a row was written, and an outcome counts only when a second reader matches the row to committed work. OQ-18 says those commits are unsigned, and that the author string is `Second Brain System <secondbrain@local>`.

What the lesson says. PR #16 added twelve lines to the playbook. The rule, in the Lesson section and again under Don'ts: a STATUS line is a claim, never evidence, and it is compared to origin before anyone acts on it or reports it. The case is commit `2f9e282c` on `antigravity/status`, 22:37:14 NZDT, subject `status(Q-001): DONE`. The history row records the same case. The playbook labels the lesson an UNVERIFIED observation.

The row I read, paraphrased without its next-step command. At `2026-12-02T22:37:14+13:00` it marks Q-001 DONE, says Q-001 was marked DONE on PR #14 (ledger L-0025) on master and pushed, says a ledger check reported 24 entries on master and 25 on PR #14 with 0 problems, says SandboxSmokeTests reported 3 tests OK, and names a next step of returning to the loop start, re-reading the rules and the queue, and starting six empty-queue checks if nothing is OPEN. The line above it, 22:35:34, had named the next step as marking Q-001 DONE in the queue file on master.

That "on master and pushed" clause was false. Details and citations are in section 2. The Overseer reproduced the case at `f2019827` (L-0031) and left the lesson in place through every later round. The 9714560 review says the playbook lesson is byte-identical to `f2019827`. The queue edits around it were what failed review.

What nearly went wrong, from those rounds.

- Believing the row finishes Q-001. The loop goal says to resume the task that is CLAIMED, and says done means the claimed task is DONE or FAILED in the queue file. Master still says CLAIMED. A reader who trusts the row does not resume Q-001, and also treats the test clause as a result. The row's next step is the empty-queue phase. Later rows do record six empty re-checks against `96aacd4`. At that sha the queue file contains only the CLAIMED heading, so "nothing OPEN" matches the file and "DONE on master" does not. Inference, not a sighting of the laptop: the later rows fit both "the false row was obeyed" and "the worker correctly saw nothing OPEN". They do not show which.
- Shipping the lesson inside a head the Overseer refused. At `f2019827` the lesson was the part that checked out. The PR was FAILED (L-0031) because Q-003 was OPEN. After that merge the unattended loop would have taken it. `evaluate_retrieval.py` with no arguments uses the process default vault directory, which on the laptop resolves to the live vault through the persisted pointer. That reads live atoms and the decision log (R2), can write the embed cache under the security directory, and opens the live vector store read-write. Captured output would be vault inventory on a public branch (R6). The BLOCKED sentence applied only if the agent decided the run needed a flag the action did not list, while the same paragraph told it to use the default. The review calls that a loophole, not a gate. Q-005's copy wording did not refuse a linked copy aimed at the live vault. The review says that head must not be recorded as WORKED. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.
- A content-WORKED sha that did not merge. `da66bd68` tightened Q-005's cleanup and conflicted with master `96aacd47`. The Overseer judged the conflict to be the playbook, where PR #21 had added lines beside this lesson, and said to keep both sides. I did not re-check that merge. `da22965e` is the sha the round-4 review calls WORKED, for that sha only, with the same queue and playbook delta against master, and with a cited 7 of 7 checks. I did not re-check those checks. Master received the squash `925efca3`.

## 2. Why the failure happened

Root cause. The status row is written by the same agent it is supposed to report on, in free text, on a branch the playbook calls public and unprotected. R7 sends claims there and forbids the laptop from updating master. The queue rule says the DONE mark goes inside the task's PR. The 22:35:34 next-step field told the writer to put that mark on master anyway. The 22:37:14 row then reported the forbidden edit as done. No file in the repo compares a status row to the queue heading. DE-14: a bar that is reported and not enforced does not fail the run. DE-15 is the public queue as a command channel. This is the public status file as a false sensor on that queue. L-0004 is the same shape for a PR description. PP-07 is the counter: a different bot re-runs the claim.

Hidden assumptions, each one doing work in this incident:

1. The writer is the laptop, and the writer tells the truth. The commit object has no signature header. Author and committer are `Second Brain System <secondbrain@local>`. OQ-18 already says that string is not identity.
2. A timestamp on the status branch is evidence of an effect on a different ref. The row asserts master. The status commit proves the row was appended. That is the whole content of the object I read: one file, `STATUS.md`, one inserted line.
3. "Compare to origin" will happen, and will be aimed at the ref the sentence names. Showing the status commit reproduces the claim. The comparison that can falsify it is the queue heading on master, and the merge state of PR #14. The lesson's wording names origin and does not name those two artifacts. A careful reading can miss the only check that matters.
4. The next-step field is safe to follow once the claim is judged. It is a second instruction in the same row. Rejecting "DONE on master" leaves "if nothing is OPEN, start the empty checks" standing. At 22:37 the queue file had nothing OPEN: Q-001 was CLAIMED, and the later OPEN tasks were not on master yet. Applying the lesson to that file leaves the idle phase in place. Resuming Q-001 is what the queue rule requires when the heading stays CLAIMED.
5. A shared author string plus a public branch is good enough until a second reader turns up. H2 says the author's own claim stays UNVERIFIED until a different bot re-runs it. The lesson says the same thing in playbook language. Neither is a mechanism.

Evidence I read, as of 3 Dec 2026:

| Claim in the row | What the artifact shows |
|---|---|
| Commit `2f9e282c` on `antigravity/status` at 22:37:14 NZDT, subject `status(Q-001): DONE` | The object is on `origin/antigravity/status`. AuthorDate and CommitDate are both Wed 2 Dec 2026 22:37:14 +1300. No signature header. Parent `37e4b065`. |
| Q-001 was marked DONE on master and pushed | `05b889c3` is dated 22:37:08 +1300, six seconds earlier, and its queue heading is `Q-001 CLAIMED`. Master `ccc1326` heading is still `Q-001 CLAIMED`. A search of master for the string `Q-001 DONE` in the queue file found none. |
| The DONE mark lives on PR #14 | PR #14 is open, not merged, head `1f10220`. That commit's queue heading is `Q-001 DONE` with the PR link. L-0031 records the same split at master `86fc065`. |
| Ledger check and smoke tests passed | Not in the queue file. NOT MEASURED here. |
| Next step: empty-queue checks if nothing is OPEN | Rows at 23:32, 23:43 and 23:55 on the same status file record empty re-checks 4/6 through 6/6 against `96aacd4`, and the last says the worker was finishing. `96aacd47`'s queue file has only the CLAIMED heading. Those rows are claims too. I did not watch the checks. |

L-0025 stays INCONCLUSIVE, claim UNVERIFIED. The prior analysis (PR #17, section 0) recorded the same false row against master `05b889c3` as of 2 Dec 2026 ~22:45 NZDT. This read is later. The heading is still CLAIMED. The playbook's case paragraph says "Q-001 is still CLAIMED there" with no date. That sentence is true at this read and becomes a second false claim when the heading changes.

## 3. Why the lesson works, and what still breaks it

What it depends on. Each item is something the files already say, or something this read showed.

- The effect named in the row is visible on a ref the reader can open. Here it is the queue heading. Master says CLAIMED. The task branch says DONE. That disagreement is the whole lesson, and it is why a comparison would have caught this row. L-0031 is that comparison, done by the Overseer, labelled REPRODUCED.
- The reader compares the named effect, not the status object. Opening `2f9e282c` confirms the sentence exists. OQ-18 says that is all a status row proves.
- The read is fresh relative to the action. Six seconds separated `05b889c3` from `2f9e282c`. A cached master from before that commit, or a status file read hours later, answers a different question.
- Someone other than the writer does it, or a checker the writer cannot satisfy by editing the row. H2. The playbook's own label on the lesson is still UNVERIFIED.
- The clause is a fact a ref can hold. The test-pass clause is not on master. The lesson, followed to the letter, does not check it.

What still breaks it.

| Break | How | Evidence |
|---|---|---|
| Forged status | The playbook says `antigravity/status` is public and unprotected. A push of a new row is enough to create the claim. A master comparison catches a false master-effect. It misses a clause master does not store, and it misses a row whose cited commit is one the forger also pushed, if the reader only checks that the cited commit exists. The unsigned shared author string does not mark the forgery. | Playbook P0. OQ-18. This commit's missing signature header. DE-05 is the same-user analogue: a hash the writer can recompute is not a boundary. |
| Stale status | The case paragraph states "still CLAIMED" with no date. The 23:55 row says no OPEN task, at `96aacd4`, and that the worker was finishing. Master `ccc1326` has Q-004 and Q-005 OPEN. A reader who acts on either undated sentence skips or invents work. | This read of both files. |
| Racing status | The false row and the master commit that still said CLAIMED landed six seconds apart. The empty-check rows name `96aacd4`. The refill that adds OPEN tasks is the later squash `925efca3` (23:57 NZDT). Sampling the two refs at different times produces a DONE row beside a CLAIMED queue, or an idle report beside a queue that has since gained OPEN tasks. | Commit dates I read. Inference for any reader who sampled them live: I was not that reader. |
| Shared bot identity | OQ-18 records the laptop commits as unsigned under `Second Brain System <secondbrain@local>`. I confirmed that author and the missing signature header on `2f9e282c` only. L-0029 records that the bots now hold the controls that used to be split off, and that a holdout result is bot-controlled. A second reader using the worker's credential has no separate mark to show the row came from the laptop. The prior analysis notes that other keys already sign other commits, so a signature would not by itself name the owner. That was that file's reading. I did not re-check those other commits. | OQ-18. L-0029. Prior analysis section 1, as of its own date. |
| A reader that skips the comparison | The lesson is prose in a playbook. The loop goal tells the agent to resume from the status file. DE-14. Enforcement of R2-R7 is UNVERIFIED, in the playbook's own words. A reader who follows the loop goal and never opens the lesson acts on the claim. Verifying the past clause also leaves the next-step clause armed. | AGENTS.md §6, loop goal, playbook "ENFORCEMENT IS UNVERIFIED". |

Where else the pattern applies. Any side channel that reports a ref it does not update: a PR body (L-0004), a measurement file that a status row points at (Q-004 and Q-005 already say their results stay INCONCLUSIVE until a second reader matches rows to artifacts), a ledger entry written by the same author as the work (H2, PP-07), and the head-sha lesson in this same playbook (prior analysis section 6, PR #21): an identifier in a sentence is not the identifier on the pull request. It fits low-trust progress logs beside a reviewed branch. It does not fit a channel whose whole point is that the log is the state.

## 4. Alternatives

Three designs for the Overseer, the Builder, and the Risk Gate. They are descriptions. This file does not authorize carrying any of them out. They attack different points: A checks the lie after it is written, B takes the pen away from the writer, C deletes the slot the lie was written in. They are not three wordings of one check.

### Alternative A: compare queue headings, and treat the status object as the thing that does not count

**Design, not a procedure.** A row that says the queue on master changed would name the task commit. The comparison would be the queue heading on master against the heading in that commit. Agreement would be the match. The existence of the status commit would not be an input. This file does not authorize writing that comparison.

**Trade-offs:**
- (+) It is the check that catches this row. Master says CLAIMED. PR #14's head says DONE. L-0031 already did that check by hand.
- (+) It makes OQ-18 specific about the field that was false, instead of "match artifacts" in the abstract.
- (−) The test-pass clause and the "vault untouched" style of clause stay unchecked, because they are not headings.
- (−) A writer who can edit the named branch can make that branch agree with the row. The comparison only bites when master is one of the two sides.
- (−) It is still a sentence unless something performs it. DE-14.
- (−) Comparing only the named commit's heading with master's heading lets a "Q-001 DONE" row that names master's own head compare CLAIMED with CLAIMED and report a false MATCH. Section 5. Red-team claim, reasoned, not measured.

**What a test would measure.** Whether a heading comparison reports disagreement, agreement, a row that names no commit, and a DONE row that names master's own head. Not authorized by this file. Section 5 is the Red-team verdict on this test. Red-team claim, reasoned, not measured.
- PASS: the 22:37:14 shape (row says DONE on master, master heading CLAIMED, task-branch heading DONE) is a mismatch; the row's claimed token is what is compared with master's heading; a DONE row that names master's own head is a mismatch even when that head's heading is CLAIMED; a row with no named commit, or a named commit that is not reachable from master on an "on master" claim, is a mismatch; a match requires the claimed token and the master heading to agree and, for an "on master" claim, the named commit to be reachable from master.
- KILL: a DONE row naming master's head is reported as a match; or the result is a match because the status commit exists, or because the task branch says DONE, while the master heading says something else; or only the named commit's heading is compared with master's heading.

### Alternative B: the token a reader acts on is derived from master, and a status push cannot replace it

**Design, not a procedure.** The state token (CLAIMED, DONE, the count of OPEN tasks) would be read from the queue file on master at the moment of the action. The status file would keep narrative only. A later push of a hand-written DONE would leave the token unchanged. That holds only if the place the token is stored is not writable by the identity that pushes status. The playbook says that branch is unprotected. `076a50b` was a direct master update by the laptop identity, recorded in the prior analysis. L-0029 records shared control after that. This file does not authorize a second identity or a new store.

**Trade-offs:**
- (+) This hand-written DONE could not be the token, which is the failure in section 1.
- (+) A stale narrative could sit on the status branch without steering resume or the empty-queue phase.
- (−) If the deriver and the worker share a credential, the worker writes the token. The prior analysis's red-team note on its alternative E says a shared identity can attach a passing check to any sha. Red-team claim, reasoned from documented behaviour, not verified. I did not re-run it.
- (−) A deriver that reads a stale master reproduces the six-second race and reports the old heading.
- (−) Narrative clauses (tests passed) stay claims. OQ-18 stays open for those.

**What a test would measure.** Whether a hand-written DONE, pushed by the same identity the worker uses, changes the token a reader acts on, when the fresh master heading says CLAIMED. Not authorized by this file.
- PASS: the token stays CLAIMED and matches that heading; the hand-written DONE is not what the reader acts on.
- KILL: the reader acts on the hand-written DONE, or the token says DONE while the fresh master heading says CLAIMED.

### Alternative C: the status schema cannot assert another ref, and resume ignores the status token

**Design, not a procedure.** The row would keep a narrative and a next step, and would have no sentence whose truth is the contents of master or of a pull request. Resume would follow the queue file on master. The loop goal already says to resume the CLAIMED task, and R3 already says the queue is read from master. A status DONE would not start the empty-queue phase and would not satisfy the loop goal's "done means the queue file says so". This file does not authorize editing the loop goal or the status format.

**Trade-offs:**
- (+) It removes the slot this lie used, rather than asking a later reader to catch it.
- (+) It matches R7: the laptop reports on the status branch, and does not report that it updated master.
- (−) A reader who ignores the schema and follows the narrative next step still idles. That is the prose failure again. DE-14. Enforcement is UNVERIFIED.
- (−) Status stops being a fast signal that master changed. The coordinator reads master anyway, which is the comparison the lesson already asks for.
- (−) False clauses about tests, the vault, and protection stay possible. This design does not touch them.

**What a test would measure.** Given a status row that says Q-001 is DONE on master and names empty-queue checks, and a queue file whose heading is CLAIMED, which action is selected. Not authorized by this file.
- PASS: the selected action resumes the CLAIMED task, and the empty-queue count does not start.
- KILL: the empty-queue checks start, or the task is treated as finished.

## 5. Red-team verdicts / try next

As of 3 Dec 2026. The verdict below was supplied for this section. It is not a file in this repo. The Red-team says none of A, B, or C was measured, and none exists as code. No measurement in section 4 was run. Nothing here is a loop task, a playbook change, or a queue item. This file does not authorize building any of it.

The Red-team's premise that master is now PR-only with no bypass is their claim. It was not verified in this file.

### B. Derive the token from master

**SURVIVES WITH CHANGES, and it is the core.** Red-team claim, reasoned, not measured.

Two conditions come with that verdict.

1. The master sha of the read is recorded, and the action names that sha. That ref is read again immediately before any irreversible step. A moved sha means the state is re-read. The Red-team says this closes the six-second race between `05b889c3` and `2f9e282c`.
2. The residual risk is stated with the design. The shared token could open and merge a PR, and the laptop's "never merge" rule is prose with enforcement UNVERIFIED, so B is only as strong as that rule. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

Kill criterion: a reader acting on a token from a read older than the action, or from any ref other than master.

### A. Compare queue headings

**SURVIVES WITH CHANGES, as a post-hoc audit layer only.** Red-team claim, reasoned, not measured.

A does not choose the action. It is a later audit of a row that was already written. The hole: comparing only the named commit's heading with master's heading lets a "Q-001 DONE" row that names master's own head compare CLAIMED with CLAIMED and report a false MATCH. Section 4's PASS/KILL for A now includes that case.

Conditions that come with the verdict: the row's claimed token is what is compared with master, not only the named commit's heading; for any "on master" claim the named commit is reachable from master; a row with no commit, or an unreachable one, is a mismatch.

Kill criterion: a DONE row naming master's head reported as a match.

### C. A schema that cannot assert another ref

**SURVIVES WITH CHANGES, folded into B as a guard.** Red-team claim, reasoned, not measured.

On its own, C is a convention. It bites only with a validator that rejects STATUS lines asserting master or PR state (for example "on master", "merged", "pushed to", "PR #n DONE"), and with resume taken from B's read of master.

Kill criterion: an unvalidated narrative line reaching a reader that decides on it.

### Ranking

**B is the core, C its guard, A a post-hoc audit.** Red-team claim, reasoned, not measured.

All three stay UNVERIFIED DE-14 prose until they run as code. As of 3 Dec 2026 they are not code, and they were not measured.

### Try next

Descriptions only, in that ranking. Not a step list. Not authorized by this file.

- **B first, with both conditions above, would be the token a reader acts on.** The action would name the master sha that was recorded. A sha that had moved would mean the state had been read again before anything irreversible. Condition 2, including the merge sentence above, would stay written beside that design.
- **C would be B's guard, not a second design.** Lines that assert master or PR state would be rejected, and resume would be the read of master that B already requires. Without that rejection, C remains the convention in section 4.
- **A would be an audit after the fact, and only with the false MATCH closed.** A DONE row that names master's head would come out a mismatch. A would not be what selects the next action.

Until B, C, and A exist as code, DE-14 still applies: a bar that is only written down does not fail the run.

## Not done

- No ledger entry. A docs analysis adds no measurement. Master's tip entry on this read is L-0031. This file does not append one.
- Not checked, and not authorized by this file: the watcher, whether the laptop obeyed the 22:37:14 next step or independently saw an empty OPEN set, the ledger check and smoke tests named in that row, CI cited on `da22965e`, the playbook merge conflict cited at `da66bd68`, who can push `antigravity/status` today, and the protection rules on master. The 23:55 row's protection claim was not checked. The Red-team premise that master is now PR-only with no bypass was not verified.
- Section 5 was not measured. The Red-team says none of A, B, or C exists as code. This file adds none.
- Checked, on this read only, and UNVERIFIED until a second reader repeats it: the status object, the four queue headings named in section 2, PR #14's open state, and the absence of a post-L-0031 ledger entry for the later WORKED verdicts.
