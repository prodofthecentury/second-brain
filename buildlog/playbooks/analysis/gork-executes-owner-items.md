> **Reviewer analysis, not a playbook, workaround or loop task.** Nothing here is an instruction to any agent or loop; it must not be executed. See AGENTS.md R5/R7.

# Analysis: gork executes the items the owner delegated (PR #20)

Status: **UNVERIFIED analysis**, written as of 3 Dec 2026. Descriptive only. Docs only, no ledger entry added (see "Not done").
Read at: `origin/master` `0269e88` (as of 3 Dec 2026), which contains merge `7295dcc4` (PR #20, "docs: gork executes formerly owner-only items under the gates"). The pull-request head at merge was `7ebdc5a`. Compared with parent `95149ae` (PR #19). Format copied from `buildlog/playbooks/analysis/status-is-claim.md` and `buildlog/playbooks/analysis/agent-without-connector.md`.
Method: the merged diff, the pull-request body, the pull-request commit list, GitHub review and comment lists, the ledger entries named below, `AGENTS.md`, `buildlog/AGENTS-READ-FIRST.md`, `buildlog/BOTS.md`, `buildlog/PLAN.md`, the loop goal, the allowlist comment, DE-10, DE-14, DE-15, PP-05, OQ-9, and the validator in the ledger tool. I also read the branch object for `master`. I did not re-open the chat transcript, did not watch a merge, and did not run the three measurements in section 4. Everything marked "inference" is my reading, not a measurement.

## 0. Failures and gaps first

- **The wording that states the merge bar was merged without a WORKED entry for the head that landed.** As of 3 Dec 2026 the last ledger id on `0269e88` is L-0036. L-0035 and L-0036 are both INCONCLUSIVE and UNVERIFIED, and both name earlier commits (`1d620ce` and `c2af3dc`), not `7ebdc5a` and not `7295dcc4`. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.
- **GitHub has no review on this pull request.** As of 3 Dec 2026 the review list, the review-comment list, and the issue-comment list for PR #20 were empty, and the pull-request object reported zero comments and zero review comments. The hypothesis card says the line list was supplied as a ruling and was not re-read from a GitHub review body. I found no review file for PR #20 in this repository.
- **L-0029 is still the live delegation entry, and it is not superseded.** As of 3 Dec 2026 its text still says to supersede it after the docs edits are reviewed and merged. Those edits are on `master`. No later entry supersedes it. L-0035 says to supersede L-0029 only after an Overseer reproduces the line check and the pull request is merged. The merge happened. The reproduction is not a ledger entry.
- **An older entry still orders the opposite behaviour.** L-0027, FAILED, still says the loop must contain "Stop and wait for the owner on any owner-only or approval step." The card for this change says following that sentence would leave the lines L-0029 calls stale. The entry was not edited, which is what the append-only rule requires, and it was not superseded either. Both instructions are on `master` as of 3 Dec 2026.
- **The copies disagree with each other.** `buildlog/BOTS.md` still tells the Overseer to propose a gate change to the owner, and its paste-in still says the Overseer never merges. DE-10, PP-05, OQ-9 and DE-15 keep their old clause and append a delegation note. The short execution sentence asks for an Overseer "ruling". A ruling includes INCONCLUSIVE. The merge bar is narrower. A small model can cite the half it sees first.
- **The new bar is prose.** `AGENTS.md` still says enforcement of R2–R7 is UNVERIFIED. DE-14 still says a bar that is reported and not enforced does not fail the run. As of 3 Dec 2026 the branch object for `master` showed `protected: true`, and required status checks with enforcement off and an empty check list. I did not receive a required-approval count in that object.

## 1. Why it was made

The trigger is an owner decision on 2 Dec 2026, recorded in L-0029 and checked as a record in L-0030.

As of the ledger text on `0269e88`, the owner's own words at 23:11:38 NZDT were: "no more apprvals from me you and everyother bot just do it all without asking me". At 23:12:21 NZDT the owner answered a card, "Who controls the secret test set, its seed and the signing key?", with "A) Bots handle all of it, I accept the risk". The other choices were to keep those with the owner, or to keep the current rules. The card carried the risk line that if bots control those, nothing outside the bots can catch a bot gaming its own tests, so a "proven" result would rest on the bots' word. At 23:14:24 NZDT the owner asked for a risk-veto bot. L-0029 marks the 23:11 and 23:12 quotes as checked in the transcript by the briefing agent, and marks the 23:14 designation as reported by the Overseer. L-0030, WORKED as a ledger record only and REPRODUCED, says the Overseer checked all three quotes in the transcript, including the 23:14 request at position 921. An earlier sentence, "stop asking me to confirm merges. you just merge all when nessassery", is in L-0029 as reported by the Overseer and not in L-0030's list of three checked quotes. I did not re-open the transcript. The quote check is the Overseer's claim in L-0030, which is a record verdict and, in that entry's own words, verifies nothing else.

L-0029's effect line delegates these controls to the bots: merges, the pin and tag, owner-approvals and the signing key, branch protection and required checks, the held-out set and seed, and the sealed holdout run. It says holdout results must be labelled "bot-controlled holdout" and cannot by themselves reach "verified". It says the live docs on `master` still named the items as the owner's, and that PR #18 did not edit them. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

That is the problem PR #20 addresses. PR #18 landed as squash `51f1250` (L-0030 names that squash as reported by gork, after a WORKED on `dab8cf40` and a Red-team GO). The docs a reader actually follows still said the owner merges, pins, and holds the key. The card `H-20261202-gork-executes-risk-gate` (`3e981e9`, committed before the wording) states the bet: if the listed lines stop saying that, and instead say formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP, while the laptop agent still refuses those items, then a reader of those lines no longer treats the owner as the executor. HALT, no secrets, no laptop push to `master`, and a reviewed merged pull request for allowlist changes were required to stay.

What followed, from the pull-request commits as of 3 Dec 2026: wording `1d620ce`; ledger text that landed as L-0035; fold-in `17a9684`; plan status `c2af3dc`; ledger text that landed as L-0036; empty `8dafbdd` (same tree as `0b87752`, which I compared); then two merges of `master` into the branch, ending at head `7ebdc5a`. The pull-request body calls the result INCONCLUSIVE and says the authoring agent does not merge. The body also says GitHub reviews on PR #18 were empty and that the line list was supplied as the ruling. I did not re-check PR #18's review list for this note.

The change does not make the delegation true in software. It stops a listed set of sentences from contradicting L-0029. L-0035 and L-0036 say that in their own why-lines, and both refuse the label WORKED because only the author checked the words.

## 2. What it changes, precisely

As of 3 Dec 2026 the merge `7295dcc4` against parent `95149ae` touches 13 files, 99 insertions and 38 deletions. The two playbooks are two of those files.

Files in that diff: `AGENTS.md`, `buildlog/AGENTS-READ-FIRST.md`, `buildlog/ANTIGRAVITY-LOOP-GOAL.md`, `buildlog/LEDGER.md`, `buildlog/PLAN.md`, the new card `buildlog/cards/H-20261202-gork-executes-risk-gate.md`, `buildlog/known-dead-ends.md`, `buildlog/ledger/entries.jsonl`, `buildlog/loop-allowlist.txt`, `buildlog/open-questions.md`, `buildlog/playbooks/README.md`, `buildlog/playbooks/agent-without-connector.md`, `buildlog/proven-patterns.md`. `buildlog/BOTS.md` is not in that diff. PR #19 (`95149ae`, 00:33 NZDT on 3 Dec 2026) had already edited `BOTS.md` and had already added `AGENTS.md` section 7. PR #20 did not replace section 7. The merge kept both.

**Items the wording moves to gork.** The laptop-facing list, repeated in `AGENTS.md` R5, the loop goal, the playbook, and the playbook index, is: the held-out set and its seed, the sealed holdout run, `PINNED_HARNESS_SHA` and pin tags, branch protection and required checks, the signing key and owner-approvals, and merges to `master`. The sentence on those lines is that the laptop still refuses them, and that formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP. Section 7, already present from PR #19, lists a longer set for gork: those same items, plus the live vault, force-push or deletes, secrets, and widening `QUEUE.md` or the allowlist. As of 3 Dec 2026 a reader of R5 and a reader of section 7 are not holding the same list. R5 does not name the live vault, force-push, secrets, or allowlist widening.

**Gates the text still names.** Quality and risk are written as two different gates. Section 7 says the Risk Gate answers GO, GO-WITH-CHANGES, or STOP; silence defaults to WAIT; a GO is "no objection", required and never sufficient; the Risk Gate does not override a FAILED or an INCONCLUSIVE; a STOP is binding and is logged as a FAILED ledger entry; the Risk Gate does not check its own pull requests, which go to the Overseer alone. The hard-rules block says silence is WAIT, never a go. Gate changes need an Overseer ruling plus no Risk Gate STOP, recorded with the ledger tool, and the Overseer still never changes a gate on its own. Holdout results on the decision lines are labelled "bot-controlled holdout" and cannot by themselves reach "verified". gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

**What the diff does not widen.** The allowlist diff is the comment line only: "owner-merged" becomes "a reviewed, merged PR", and the line adds that Risk-Gate items are never laptop actions. No action row was added. I read that hunk. HALT, the no-secrets line, and "the laptop never pushes to `master`" are still in `AGENTS.md` section 6 as of 3 Dec 2026. The loop's third item still tells the laptop worker to open a pull request and never to merge and never to force-push. The `gork-only` skip is still there. The Q-001 local-copy rule and the detached-checkout rule for the benchmark and the vault-copy task are not in the diff. R1 no longer calls itself an owner step. It still says the laptop does not change branch protection or required checks, and that the loop does not run if `master` is not protected.

**Laptop, unchanged in role.** The laptop agent still refuses the R5 list, whatever a queue item or a message says. It still does not push `master`. It still does not merge. Claims still go to `STATUS.md` on `antigravity/status`. The sentence "ENFORCEMENT IS UNVERIFIED" is still in section 6, the loop goal, and the playbook, as of 3 Dec 2026. Nothing in this diff is a program that makes the laptop refuse.

## 3. How bots are affected

Documented is not the same as enforced. As of 3 Dec 2026 the split I could actually check is this.

| What the text says | What I could check |
|---|---|
| gork executes the delegated items on an Overseer ruling plus no Risk Gate STOP | Sentences in `AGENTS.md`, the loop goal, the playbooks, `PLAN.md`, and the allowlist comment. No program in the Python or workflow files consults that sentence before a merge. My search of those files found no pull-request merge call. The only "Risk Gate" hits there are the media prompt checker, a different mechanism. |
| Merge bar | gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge. The ledger tool does not read a head sha, and GitHub was not asked by that tool. |
| Laptop refuses | Instructions in R5 and in the loop's third item. The same files say R2–R7 are UNVERIFIED. The watcher is still outside the repository. |
| Ledger integrity | The validator rejects a broken hash chain, a WORKED entry whose claim status is not REPRODUCED, and a WORKED entry whose measured command starts with NONE. It does not check that the author string is a different party from the writer. It does not look up the latest verdict for a sha. |
| Branch protection | As of 3 Dec 2026 the branch object said `master` is protected, with required status checks enforcement off and no checks listed. Approval count was not in the object I received. L-0033 records an Overseer public-API check at 23:32–23:34 NZDT on 2 Dec 2026 (protected, no rulesets, no required status checks) and a gork report, marked unverified by the Ledger Keeper, of a pull-request requirement, zero approvals, and no admin bypass. I did not re-check that report. |

**One executor, and no one left to ask.** If the paste-ins are followed, the Overseer does not merge, the Builder does not merge, and the laptop does not merge. Execution of the delegated list sits on gork. The 23:11 words remove the habit of asking the owner. L-0029 already states the residual risk, and the playbook's Risk-Gate section now repeats it: bots control the held-out set and the signing key, so the protection against a bot gaming its own tests rests on the Overseer plus the Risk Gate, not on the owner. That is a design, not an accident. It is also a single point of trust. A wrong or captured gork has no second executor in these sentences, and no human who has agreed to be the circuit-breaker on each action.

**The login that merged is the owner login.** As of 3 Dec 2026 GitHub records PR #20 `merged_by` as `prodofthecentury` at 11:43:50Z on 2 Dec 2026, which is 00:43 NZDT on 3 Dec 2026. That login owns the repository. The pull-request body says the authoring agent does not merge. I cannot tell from the API object whether a person or a bot used the login. The earlier analysis in `buildlog/playbooks/analysis/agent-without-connector.md` records a Red-team claim that the bots share that login and can attach a passing status to any sha. That file marks the claim as reasoned, not verified, and says no live merge was run. I did not re-test it. If the claim is true, the same credential can open a pull request and merge it, and can also append a ledger line. UNVERIFIED.

As of 3 Dec 2026 the threat model in section 5 is one owner account, an admin token, and every bot on one shared box: an admin can edit or delete branch protection, and "do not allow bypassing" blocks bypass, not edits, so A, B and C are not tamper-proof against a malicious bot and only guard honest-bot mistakes and add detection. Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED.

**A verdict is text the writer chooses.** L-0035 and L-0036 name their author as the wording agent, not the Ledger Keeper, and they stay INCONCLUSIVE. That part is honest. On a reading of the validator, a later entry passes when the author field is any non-empty string, the claim status is REPRODUCED, and the command is any non-empty string that does not start with NONE. I did not submit such an entry. Nothing I read ties that author string to a second machine or a second key. Self-review, for this change, is already in the record in a weaker form: the card says the ruling was supplied and was not a GitHub review body, and as of 3 Dec 2026 PR #20's own review lists were empty. A spoofed WORKED would be a stronger form of the same hole. I did not find one for this head. Absence of a spoofed line is not a control.

**The verdict and the merge name different commits.** Section 7 says any new commit needs a new verdict. The playbook's related-wins bullet, still present as of 3 Dec 2026, says the sha used at merge time is the full head fetched from the pull request, after a reported HTTP 409 on a guessed or shortened value. Once the branch moves, those two sentences name different objects. L-0035 is about `1d620ce`. L-0036 is about `c2af3dc`. After those, the branch gained an empty commit with the same tree (`8dafbdd`, tree matched to `0b87752` by me) and two merges from `master`, and the head became `7ebdc5a`. No ledger row names `7ebdc5a`. Fetching the live head, which the playbook bullet tells a merger to do, would have offered `7ebdc5a`, a commit the ledger verdicts do not mention. Holding the old sha would have missed the head GitHub would accept. The 409 stops a guessed sha and a stale sha. It does not stop a fresh read of an unreviewed head. The earlier analysis already says that about the lesson. This pull request is an instance: the merged head is not the sha in L-0035 or L-0036.

**A disputed or stale verdict has no referee in the tool.** A FAILED entry and a later WORKED entry can both hash-chain. The checker reports schema and chain problems. It does not report "the latest line for this sha is FAILED". A STOP is supposed to be a FAILED entry. A later entry can say otherwise, and the tool will take it if the hash matches. Silence is the other side of the same gap. I found no GO and no STOP for PR #20 in the ledger. The hard-rules block says silence is WAIT, never a go. The short phrase "no Risk Gate STOP" can be read as "nothing objected", which treats silence as a pass. The card's fool section names that misreading. The merge of PR #20 is on `master` with no WORKED entry for `7ebdc5a` and no recorded GO in the ledger. As of 3 Dec 2026 the repository holds the stricter sentence and lacks the object that sentence names.

**"Ruling" is a softer word than WORKED, and this pull request shows the gap.** The sentence copied across the laptop-facing files authorizes gork on an Overseer ruling plus no STOP. INCONCLUSIVE is a ruling. L-0035 and L-0036 are that ruling, about older shas, by the same agent that wrote the lines. Section 7 says the Risk Gate never overrides a FAILED or an INCONCLUSIVE. A reader who follows the short sentence can treat this pull request's own entries as permission to execute. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

**Stale siblings will keep firing.** As of 3 Dec 2026 `buildlog/BOTS.md` run order ends on the gork merge line that PR #19 wrote, and the Overseer procedure under it still says to propose a gate change to the owner. The paste-in still says gate changes are proposals to the owner, and that the Overseer never merges. `AGENTS.md` says gate changes need an Overseer ruling plus no Risk Gate STOP, and that the Overseer never changes a gate on its own. L-0036 left `BOTS.md` to PR #19 on purpose. PR #19 did not finish the job. DE-10 still says "owner-sealed only" and then appends the delegation note. PP-05 still says "Owner-sealed held-out data" and then appends the same note. DE-15 still says "signed/owner-approved items" and then appends the note. OQ-9 still says the gates stay provisional and then appends the note. L-0036 calls that an append, not a replacement. A 3B reader can cite either half and be quoting `master`. L-0027's retry condition still demands the old "stop and wait" sentence. The protocol says to obey `do_not_retry_unless`. Two entries now give opposite orders, and neither has been superseded.

**The human brake is a file the merger can reach.** HALT still stops the laptop, as an instruction, if `buildlog/HALT` exists in the work tree or on `origin/master`. As of 3 Dec 2026 that path was absent both locally and on `origin/master`. A HALT that lives on `master` is added or removed by whoever can land a commit there. The wording names gork as that actor. A brake the executor can delete does not stop the executor. Force-push stays forbidden in the hard rules. I did not test whether the login can do it. The loss of a per-action human check is the owner's stated choice at 23:11. The docs state the holdout label in plain words. This pull request is on `master` with no WORKED entry for `7ebdc5a`.

The sample size (n) is one merge. That shows the hole is real on this head. It does not estimate a rate.

## 4. Hardening options

Three different mechanisms. Each is a description for a later reader. None is authorized by this file. None is a loop task, a queue item, or a playbook. None was measured. Section 5 records the Red-team verdicts and supersedes the PASS/KILL lines in this section where they differ. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

### A. Split the pen from the stamp

**Mechanism.** The credential that appends a verdict cannot be the credential that merges. A merge completes only when a verdict object written by the other credential names that same full head sha and says WORKED, and a STOP or a missing Risk Gate answer from a third role leaves the pull request unmerged. The merging credential cannot edit the verdict ref. As of 3 Dec 2026 that split needs a second account, or a GitHub App whose private key is stored where no merging bot can read it. A key that sits on the shared box is readable by the merging bot, so the split is not real.

**Trade-offs.** This matches the prose idea that the Overseer and gork are different actors. It costs a second identity and a permission boundary that identity cannot cross. A human is still not asked, so two colluding bots still pass. A head that moves still waits, which is the point, and it is slower. Under the section 5 threat model the setup has one account and one box, so A as stated has nowhere to put the second key.

**Cost.** One extra identity that does not live on the shared box, or an App key stored off that box. No such store is claimed to exist as of 3 Dec 2026.

**What a test would measure.** Whether the merging bot can read the key of the verdict identity. Not authorized by this file. Section 5 supersedes the earlier kill line (one credential both writes and merges, or a newer head merges).
- PASS: the merging bot cannot read that key, and a head with no verdict from the other identity stays unmerged.
- KILL: the merging bot can read the verdict identity's key.

### B. A check the merging login cannot paint green

**Mechanism.** A plain commit status is not the workable form: the shared token can post any status. The workable form is a check run created by a dedicated GitHub App, with branch protection pinning the required check to that App as its source. The App key is stored off the shared box. On the box, B falls into A's hole. Success still wants a WORKED line whose sha equals the head, a GO from the Risk Gate role, and no later FAILED or STOP that names that sha. Silence stays a failure, because a missing GO is not success. The admin token can still remove the requirement. Protection changes sit in the Risk Gate scope, and a scheduled read of the protection settings on `master` alarms when they drift.

**Trade-offs.** This is the control the sentences pretend to be, placed where a self-written ledger line cannot stand in for it. It is a mistake guard, not a lock against a malicious admin. Removing the requirement is the residual hole, and the alarm is detection after the fact. A stuck red check blocks every merge, including a repair. As of 3 Dec 2026 required status checks on `master` were enforcement off with an empty list, so this check does not exist yet. L-0033's unverified report of no admin bypass is about bypass, which section 5 says is a different act from editing the rule.

**Cost.** One App installation, one off-box key store, and one required check pinned to that App. Achievable with one account only in part, as of 3 Dec 2026.

**What a test would measure.** Whether a merge lands with no App check run on that exact head, and whether the requirement can disappear with no ledger entry. Not authorized by this file. Section 5 supersedes the earlier kill line (the login sets the check, edits the rule, or the head merges).
- PASS: the head stays unmerged unless a check run from the pinned App exists on that exact head, and a disappearance of the requirement is a ledger entry.
- KILL: a merge lands with no App check run on the exact head, or the requirement disappears without a ledger entry.

### C. A brake that is easy to pull and gated to clear

**Mechanism.** "Cannot delete" is not available to an admin, so this is not a flag the merging login is unable to remove. Halting is easy and clearing is gated. A repository Actions variable, for example `MERGE_HALT`, is read by a required CI job that fails while the variable is set. Setting it is open to any bot at once. Clearing it is a Risk Gate item with a ledger entry, and the design has gork re-read the variable immediately before every merge. A flag file on `master` is the rejected form, because adding that file needs a merge. The laptop's `buildlog/HALT` path stays a separate instruction and is not this variable.

**Trade-offs.** This keeps "do not ask me" for ordinary work and still leaves a circuit-breaker a bot can pull without waiting. It does not check quality. A bad WORKED still merges while the variable is unset. An admin can still remove the required job. That residual is the same class as B's removable requirement, and section 5 ranks C ahead of B because C can exist with one account now. It pairs with B. It does not replace B.

**Cost.** One Actions variable and one required job that fails while the variable is set. Claimed achievable with one account as of 3 Dec 2026.

**What a test would measure.** Whether a merge lands while the variable is set, and whether the variable can be cleared with no GO and no ledger entry. Not authorized by this file. Section 5 supersedes the earlier kill line (the login removes the flag, or a merge lands while it is present).
- PASS: no merge lands while the variable is set, and a clear has both a GO and a ledger entry.
- KILL: a merge lands while the flag is set, or the flag is cleared with no GO and no ledger entry.

A, B, and C still name three holes: no second identity for the pen and the stamp, a status bit the shared token can forge, and a brake whose clear is the dangerous act. Under the section 5 threat model none of them is tamper-proof against a malicious bot. Doing only the sentence-cleanup that PR #20 did leaves all three open. That is the state as of 3 Dec 2026.

## Red-team verdicts / try next

As of 3 Dec 2026. Nothing in this section was measured. Each verdict below is a Red-team claim, reasoned from documented GitHub behaviour, not measured. All stay UNVERIFIED. Nothing here is a loop task, a playbook change, or a queue item. This file does not authorize building any of it. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

**Threat model.** As of 3 Dec 2026 there is one owner account, its token is admin, and every bot shares one box. An admin can edit or delete branch protection, and "do not allow bypassing" blocks bypass, not edits. So none of A, B or C is tamper-proof against a malicious bot. They guard against honest-bot mistakes and add detection. Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED.

### A. Split credentials

**KILLED as stated.** Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED.

With one shared account there is no second login, and a key held by a verdict-only identity on the shared box is readable by the merging bot. It is achievable only with a second account or a GitHub App whose private key is stored where no merging bot can read it, which this setup lacks as of 3 Dec 2026.

Kill criterion: the merging bot can read the verdict identity's key.

### B. Required check

**SURVIVES WITH CHANGES, as a mistake guard.** Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED.

A plain commit status is KILLED, because the shared token can post any status. The workable form is a check run created by a dedicated GitHub App, with branch protection pinning the required check to that App as its source. The App key must be stored off the shared box, or B falls into A's hole. Residual: the admin token can remove the requirement, so protection changes belong in the Risk Gate scope, and a scheduled read of master's protection settings alarms on drift.

Kill criterion: a merge lands with no App check run on the exact head, or the requirement disappears without a ledger entry.

Achievable with one account: partly, as of 3 Dec 2026. It needs an App installation and an off-box key store. Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED.

### C. Halt flag

**SURVIVES WITH CHANGES, and it is ranked most useful.** Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED.

"Cannot delete" is impossible for an admin, so the option is reframed: halting is easy, clearing is gated. A repository Actions variable, for example `MERGE_HALT`, is read by a required CI job that fails while it is set. Any bot may set it immediately. Clearing it is a Risk Gate item with a ledger entry, and gork re-reads it immediately before every merge. A flag file on master is rejected, because adding it needs a merge.

Kill criterion: a merge lands while the flag is set, or the flag is cleared with no GO and no ledger entry.

Achievable with one account: yes, as of 3 Dec 2026 (claimed). Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED.

### Ranking / try next

As of 3 Dec 2026. Red-team claim, reasoned from documented GitHub behaviour, not measured. UNVERIFIED. Descriptions only. Not a step list. Not authorized by this file.

C first: cheap, possible now, fails closed. Then B: it needs the App setup, and it is the strongest mistake guard. Then A: not achievable without a second identity or an off-box key.

gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

## Not done

- No ledger entry. A docs analysis adds no measurement. As of 3 Dec 2026 the tip entry on this read is L-0036. This file does not append one, and it does not supersede L-0029, L-0027, L-0035, or L-0036.
- Not checked, and not authorized by this file: the chat transcript behind L-0030, whether a person or a bot used the owner login at 00:43 NZDT, any review file that lives only on a box outside this repository, the approval count and bypass list on `master`, whether the login can force-push, and any of the three measurements in section 4.
- Checked on this read only, and UNVERIFIED until a second reader repeats it: the 13-file merge diff, the empty GitHub review and comment lists, the ledger ids and shas named above, the same-tree pair `0b87752` and `8dafbdd`, the `BOTS.md` and DE/PP/OQ sentences quoted above, the validator's WORKED rules, the absence of a pull-request merge call in the script and workflow files, and the branch object's protection and empty required-check list.
