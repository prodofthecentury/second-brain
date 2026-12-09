> **Reviewer analysis, not a playbook, workaround or loop task.** Nothing here is an instruction to any agent or loop; it must not be executed. See AGENTS.md R5/R7.

# Analysis: the suite-runner playbook for a missing uv executable (PR #103)

Status: **UNVERIFIED analysis**, written as of 9 Dec 2026. Descriptive only. Docs only. No ledger entry is added by this note.

Read at: `origin/master` `1ffb0187d8a6cb5096c612c334ba7c66ab96dec5` (as of 9 Dec 2026), the merge of PR #103. The pull-request head recorded on that merge is `5c1ab57eceac95cf621a692ec91473a1959067f0`. The playbook blob `315ac296138473d4b79da7312510d4c7b821364c` is the same blob at `8c9304522c6a111a5e3afeb17d32bf68693618ed`, at `5c1ab57`, and at `1ffb0187`. Format follows `buildlog/playbooks/analysis/gork-executes-owner-items.md` and `buildlog/playbooks/analysis/agent-without-connector-pr37.md`.

Method, as of 9 Dec 2026: the merged diff against first parent `ec4cacf931dd0089a9432f890d8465328a6bb8c8` (three files, 62 insertions), the pull-request body, the pull-request commit list, the GitHub review list, the review-comment list, and the issue-comment list. Also the playbook, the playbooks README, the draft JSON, L-0044 and L-0046 as printed in the ledger, `known-dead-ends.md`, `open-questions.md`, the patterns file, AGENTS.md §6, `buildlog/AGENTS-READ-FIRST.md`, the suite runner's suite table, the doctor check, the two asserting tests, the wheel class setup, the CI and release workflows' setup step, and the allowlist's global limits. I did not re-run the suite. I did not find the named review files in the tree. Everything marked as a claim is someone else's wording, not a measurement of mine.

## 0. Failures and gaps first

- **The review bodies are not in the repository and not on the pull request.** As of 9 Dec 2026 the review list, the review-comment list, and the issue-comment list for PR #103 were empty, and the pull-request object reported zero comments and zero review comments. A search of every object I could list found no file named `pr103-c68798c-review.md`, `pr103-8c93045-review.md`, or `riskgate-103-8c930452.md`. The pull-request body names all three. I have not read them. What follows about an Overseer re-run or a Red-team GO is the body's claim, or the playbook's claim, and is labelled as such.

- **The playbook both cites a re-run and says the re-run has not happened.** As of 9 Dec 2026 the same file contains the three sentences in section 3c and, four times, the parenthetical "Overseer's count reproduced on e2a0de64, pr103-c68798c-review.md" (lines 6, 9, 39 and 40). I do not decide which wording is right.

- **The body's cited WORKED names an earlier sha than the sha that merged.** As of 9 Dec 2026 the body says "Overseer WORKED on content at 8c93045" and, in the same sentence's closing clause, "merge waits on a merge-up onto current master with fresh CI, a Red-team delta GO and an Overseer delta re-rule." The merge still happened. The merge commit's author date and commit date are 22:04:34 +1300 on 9 Dec 2026. The API `merged_at` is 09:04:34Z the same instant. The API `merged_by` login is `prodofthecentury`. I cannot tell from that object whether a person or a bot used the login. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge. Correction (10 Dec 2026): the Overseer's final verdict on #103 was WORKED at the merged head `5c1ab57eceac95cf621a692ec91473a1959067f0` (a pure merge-up of master `ec4cacf9`; the three PR files are byte-identical to `8c930452`), with CI 12/12 and a Red-team delta GO, as recorded in L-0077. This note was written without the review files and did not see that verdict.

- **The "docs-only exemption" phrase is only in the draft.** As of 9 Dec 2026 that phrase occurs in the draft's why field and in the pull-request body, and nowhere else on `origin/master`. L-0044 and L-0046 are WORKED records of two earlier analysis pull requests (PR #25 at one sha, PR #27 at one later sha). Each says its verdict covers that sha only. Neither entry contains the exemption phrase. AGENTS.md still says a hypothesis card is written before code. I am not ruling on whether a docs-only playbook is "code".

- **I did not re-run anything.** As of 9 Dec 2026 the counts 45/45 and 41/45 are the text of commit `c68798c` (06:12:26Z). The counts 44/45 and 40/45 are the text of commit `3050c3e` (07:16:34Z) and of the pull-request body, which calls the earlier pair superseded. A count of suite ids in the runner's table is 45 on both `e2a0de64` and `1ffb0187`. That is a source count, not a run.

## 1. Why the change was made

As of 9 Dec 2026 the trigger, in the playbook's own Problem section and in the first commit `c68798c`, is a cloud Linux run on untouched master `e2a0de64f394591fb774b0ce39f23b57242170b1`. The first text said 41 of 45 suites passed. Four suites failed (`doctor`, `system_safety_tests`, `fifth_pass_tests`, `wheel_packaging_tests`) while CI on master was green. The playbook says it looked like a bug CI misses.

As of 9 Dec 2026 the cause, in the playbook's Cause section, is environmental. That VM installed the tool with an unpinned package install and invoked it as a module, then launched the suite with the environment interpreter. No executable named `uv` was on PATH. I read the doctor script on `e2a0de64`: if the lookup finds the executable it records success, otherwise it records a failure whose text is "uv is not available on PATH". I read the contract test `test_doctor_and_test_all_orchestrator_contracts`: after a prepared vault it expects the failure list to be empty. I read `DoctorVaultTests`: the class has five methods; two of them call the doctor entry point and expect exit code 0 (`test_doctor_uses_a_temporary_vault_when_the_configured_one_is_missing` and `test_empty_directory_is_treated_as_an_unconfigured_vault`). I read the wheel class setup: it looks up `uv` and, if the lookup misses, uses the bare name, then starts a build. A missing name raises file-not-found. The playbook's table matches those four sites. I did not execute them.

As of 9 Dec 2026 CI is green, on the playbook's account, because the workflow step `astral-sh/setup-uv` places the executable on PATH before the suite. I read `.github/workflows/ci.yml` and `.github/workflows/release.yml` on `1ffb0187`. The setup step is pinned to action commit `d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86` with the comment `v5`, and the `with` block I read sets cache enablement only. It does not set a tool version in that block. I did not read the action's own source, so I do not know whether that action commit pins a tool version internally. The CI job I read launches the full runner with fail-fast and skips three suites (desktop, editor extension, wheel), then a later step builds a wheel and runs the wheel tests. Both steps need the executable. The playbook's claim that CI has the executable is consistent with that workflow text. I did not re-check a CI run.

As of 9 Dec 2026 commit `b0adfc8` (06:54:26Z), message "Overseer round 1", changed the status wording from "PENDING, UNVERIFIED" and "author only" to plain "UNVERIFIED". Commit `3050c3e` then replaced the author's 45/45 and 41/45 with 44/45 and 40/45 and attributed those counts to `pr103-c68798c-review.md`. The pull-request body says the same, and says the one suite that fails in both runs is `reason_bench` because bubblewrap is unavailable, outside the claim, and that having the executable on PATH neither causes nor fixes that failure. I read `scripts/reason_bench.py` on `1ffb0187`: if the `bwrap` lookup misses, it raises a fail-closed error that says bubblewrap is required. That is consistent with the playbook's account of a separate failure. It is not a re-run.

As of 9 Dec 2026 the problem the playbook says it solves is the false bug hunt: the four failures are the missing executable, not a product defect. The draft's verdict is INCONCLUSIVE, claim status UNVERIFIED, and its do-not-retry line says never as a bug hunt unless one of the four fails while an executable is on PATH. No engine, harness, gate, queue, or allowlist file is in the merge diff.

## 2. What it changes, precisely

As of 9 Dec 2026 the merge diff against `ec4cacf` is three files and nothing else.

The new playbook `buildlog/playbooks/test-all-needs-uv-on-path.md` (44 lines, recorded 9 Dec 2026 in its own header) says:

- Ledger: none yet. A draft sits at `buildlog/ledger/drafts/test-all-uv-on-path.json`. Claim status UNVERIFIED, with the parenthetical discussed in section 3c.
- Problem, dead ends, cause, solution, outcome, as summarised in section 1. Dead ends named in the file: a detached worktree was not the cause, and a missing vault layout was not the cause, because the runner builds a throwaway vault for doctor. I read that throwaway-vault helper in the runner on `e2a0de64`. It is present.
- Solution: put a real `uv` executable on PATH before the suite. The example is the unpinned pipe-to-shell installer line, then a PATH prepend of the user-local bin, then a locked sync for the 3.11 interpreter, then a frozen launch of the suite. A second sentence says an unpinned user-level package install also works if its scripts directory is on PATH.
- Outcome: the counts it prints are attributed to the Overseer file named above. Machine string in the file: cloud Linux VM, interpreter 3.11.18, tool 0.13.13, called an author run. The closing sentence is quoted in section 3c.

The README change, as of 9 Dec 2026, is one table row. The problem cell names the four suites and a VM where `uv` is not on PATH. The ledger cell says "draft only". The outcome cell says "UNVERIFIED". The paragraphs above the table were not in the diff. They still say each playbook keeps a dated history, and they still say an outcome stays pending or UNVERIFIED until a different bot has re-run it.

The draft JSON, as of 9 Dec 2026, is not a ledger row. The merge does not touch `buildlog/LEDGER.md` or `buildlog/ledger/entries.jsonl`. The draft's author field is "Cursor cloud agent (bc-014b7c17)". Area process. Verdict INCONCLUSIVE. Claim status UNVERIFIED. Dataset hash field is the sha `e2a0de64`, not a dataset hash. The why field includes "Not reproduced by a second bot yet." That sentence is in the draft, not in the playbook.

Unchanged for the laptop loop and the gates, as of the merge diff on 9 Dec 2026: `AGENTS.md`, `buildlog/QUEUE.md`, `buildlog/loop-allowlist.txt`, `buildlog/HALT` (absent on `origin/master` at this read), the workflows, the harness, the scorer, and the suite scripts. The allowlist's global limits still forbid package installs and still limit network use to the local model server and the origin remote, and the file still says enforcement of itself is UNVERIFIED. No DE-xx or OQ-xx row mentions this toolchain or this playbook; I searched `known-dead-ends.md`, `open-questions.md`, and the patterns file.

## 3. How it affects how bots work

As of 9 Dec 2026 a playbook is a document bots are told to search before they say a normal task cannot be done (AGENTS.md and the playbooks README). This file's Solution section is written as something to do. Nothing in the merged diff checks that a reader will not do it. The gap between the document and any control is UNVERIFIED. AGENTS.md says enforcement of R2–R9 is UNVERIFIED. That label is the file's, and I did not find a control in this diff that would change it.

**R5, as of 9 Dec 2026.** In AGENTS.md §6, R5 is the laptop's refusal of Risk-Gate items: the held-out set and its seed, the sealed holdout run, the pin and pin tags, branch protection and required checks, the signing key and owner-approvals, and merges to master. A toolchain install is not on that list. R5 as written does not refuse the installer line. The allowlist's separate no-install limit would refuse a package install if the laptop treated this playbook as a queue action. The diff does not add a queue item. Whether a laptop agent would follow the playbook outside the queue is not shown. UNVERIFIED. (`buildlog/AGENTS-READ-FIRST.md` uses a different R5, the ban on item-specific rules. This playbook is not a keyword rule. The banner on this note points at AGENTS.md §6.)

**R7, as of 9 Dec 2026.** R7 says claims go only as CLAIMED lines on the runner's status branch, and the laptop never pushes to master. This measurement was merged onto master inside a playbook and a draft. That is a claim on master, which is a different channel from R7. The playbook labels the claim UNVERIFIED. R7's enforcement is part of the same UNVERIFIED statement in AGENTS.md. A status-branch line would not, by itself, stop a bot from copying the Solution section into a run.

**New failure modes, as of 9 Dec 2026, from the text rather than from a run:**

- A bot that treats the Solution section as the way out of a red suite will fetch and execute whatever the installer URL serves that day. The draft's tool string 0.13.13 is not written into the installer line. Two readers on two days can get two builds. The narrow claim (a missing executable fails four suites) does not need an install step at all.
- CI and the playbook can disagree about which bits are the tool. CI pins an action commit and does not, in the block I read, pin a tool version. The playbook pins neither.
- A bot can quote the "not yet" sentence or the "Overseer's count" parenthetical and both quotes are in the file. Section 3c is that split.
- `reason_bench` can still fail when bubblewrap is absent. The playbook says the executable does not fix it. A bot that clears the four suites and then hunts the fifth as a product bug is doing what the playbook says not to do. Nothing in the runner forces that distinction. UNVERIFIED that a bot will honour the sentence.
- The four failures stay four failures. Doctor records one failed check; two other suites assert that doctor is clean; the wheel setup raises file-not-found. There is no single preflight that stops the run with one sentence and does not install anything. The pull-request body says this was not checked on Windows or macOS. I did not check those either.

### 3a. The unpinned pipe-to-shell installer line

As of 9 Dec 2026 the Solution section's example begins with the unpinned pipe-to-shell installer line. It names no version and no checksum. A comment on that line says the install lands in the user-local bin. The next lines prepend that directory to PATH, sync a locked environment for interpreter 3.11, and launch the suite frozen. A following sentence offers an unpinned user-level package install if that install's scripts directory is on PATH.

Supply-chain risk, as of 9 Dec 2026: the line fetches a remote script from the tool vendor and pipes it to a shell. The bytes are whatever that URL returns at run time. There is no recorded digest in the playbook, the draft, or the workflows I read. A substituted script runs as the user who followed the playbook. That is a remote-code path in a document bots are told to search. It is documented. It is not blocked by anything this merge added. UNVERIFIED that any bot has executed the line; the author draft reports tool 0.13.13 on the measuring VM and does not say those bits came from this line.

Reproducibility risk, as of 9 Dec 2026: the outcome's tool string is 0.13.13, and the installer line does not require 0.13.13. A later reader can satisfy "an executable is on PATH" with a different build. The claim being documented is about presence, not about a build hash, so a different build can still illustrate the four failures. The line is a stronger action than that claim needs, and it is the action a hurried bot is most likely to copy.

Interaction with R5 and R7, as of 9 Dec 2026: R5's refusal list does not name this fetch, so the laptop rule that refuses Risk-Gate items does not, on its face, refuse the line. The allowlist does forbid package installs and off-origin network, and it says its own enforcement is UNVERIFIED. R7 puts claims on a status branch and keeps the laptop off master; it does not scrub a Solution section that already landed on master. A bot can therefore meet R7's push rule and still run the line from a feature branch. UNVERIFIED, because I did not watch a bot do either.

### 3b. No History section

As of 9 Dec 2026 the playbooks README, in a paragraph this pull request did not change, says each playbook keeps the history, not just the trick: the problem, the dead ends, the solution, the outcome, and a dated history. The only `## History` section under `buildlog/playbooks/` is in `agent-without-connector.md`. Its table is dated 2 Dec 2026 (including 21:53, 10:05 PM, and 22:37:14) and 3 Dec 2026. The new playbook has Problem, Dead ends, Cause, Solution, and Outcome. It has no History section. The analysis notes under `buildlog/playbooks/analysis/` are not playbooks; none of them is the History table the README describes. The convention is stated, and one older playbook follows it. This playbook does not. Nothing in the ledger tool checks for the heading. UNVERIFIED as a control; visible as a missing section.

### 3c. Three sentences against the cited re-run

As of 9 Dec 2026 these three sentences are in `buildlog/playbooks/test-all-needs-uv-on-path.md`. They are the playbook's claims. Each is 25 words or fewer.

- Line 3: "Claim status: UNVERIFIED (not yet reviewed or reproduced)."
- Line 37, the opening sentence: "Claim status: UNVERIFIED." The README, which this pull request did not rewrite above the table, says "An outcome stays PENDING or UNVERIFIED until a different bot has re-run it." Under that sentence, a bare UNVERIFIED status says a different bot has not re-run it.
- Line 44: "A different bot must reproduce both runs before this counts as reproduced."

The conflicting citation, as of 9 Dec 2026, is also the playbook's wording, repeated as "Overseer's count reproduced on e2a0de64, pr103-c68798c-review.md" on lines 6, 9, 39 and 40, plus line 37's clause "the counts below are the Overseer's reproduction". The pull-request body states the same citation in its own words: the counts are an Overseer re-run, in `pr103-c68798c-review.md`, on `e2a0de64`, 44/45 with the executable on PATH and 40/45 without, and "The original cloud-VM run reported 45/45 and 41/45; those earlier numbers are superseded by the cited ones." The body also says "Overseer WORKED on content at 8c93045" in `pr103-8c93045-review.md`.

The conflict, stated plainly, as of 9 Dec 2026: one group of sentences says the matter is not yet reviewed and not yet re-run, and that a different bot must still re-run both runs before the playbook will count it. Another group, in the same file and in the pull-request body, says an Overseer re-run already produced 44/45 and 40/45 and is cited by filename. Both groups are claims. The review file they name is not in the tree and was not on the GitHub review list when I read it. I do not decide which claim holds. A related fourth sentence, in the draft's why field and not in the playbook, says "Not reproduced by a second bot yet." That draft was merged in the same commit as the playbook.

As of 9 Dec 2026 the Overseer review file `pr103-c68798c-review.md` exists only on a reviewer box, not in git. The Red-team report `riskgate-119-a8e8427f.md` says that copy reads "REPRODUCES", with 44/45 and 40/45. Both sides stay labelled as claims.

## 4. Better alternatives

Three different hardenings. None of them is authorised by this note. None was measured by this note. Each test below is only what to measure, plus PASS and KILL. The Red-team's changes, as of 9 Dec 2026, are folded into the three blocks. The rank is in the next section.

### Alternative A. A pinned artifact with a per-platform checksum, and no pipe

Mechanism, as of 9 Dec 2026: name tool version 0.13.13 and one checksum per platform, and drop the unpinned pipe-to-shell installer line. Pin or drop the user-level package-install sentence on playbook line 34 as well. Drop the fallback that points at the setup action. That action commit (`d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86`, comment `v5`) is pinned, and the tool version is not. The presence claim does not need an installer.

Trade-offs, as of 9 Dec 2026: a pin goes stale. The Red-team's claim is that each release changes every platform digest, so the pin is a deliberate bump. One checksum cannot cover Linux, macOS and Windows. Digests for version 0.13.13, as of 9 Dec 2026:

| Platform | Release asset | Digest |
|---|---|---|
| Linux x86_64 | uv-x86_64-unknown-linux-gnu.tar.gz | f5721ccf97321af0b405ca7d615a830a332848e3dfb293bcd93e95c829ab37a9 |
| macOS arm64 | uv-aarch64-apple-darwin.tar.gz | 9e859ab62a9ad9a37ad8f33bb6982fd1529f1d6cd166355b77eb30fec703a5e5 |
| Windows x86_64 | uv-x86_64-pc-windows-msvc.zip | b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a |
| Linux aarch64 | uv-aarch64-unknown-linux-gnu.tar.gz | 0fde2c32458c8679c6abfd391a99a3c313527d777859ac2331aa9882bff0aa9e |
| macOS x86_64 | uv-x86_64-apple-darwin.tar.gz | 3d03adbdd9f943190a6cc21042396d084f5389a2f2fdeea947616ed8f39d90f5 |

The Linux x86_64 row is the value the Red-team's report claims it checked against the official file. On 9 Dec 2026 this note read that same string, and the other four, from the official uv 0.13.13 release .sha256 files. None of the five is called a confirmed result by this note. A checksum does not fix the status conflict in section 3c. As first written, A named no version and no checksum, so that earlier PASS and KILL could not be run. The report ranks A weakest for that reason.

Cost, as of 9 Dec 2026: a docs edit that records version 0.13.13 and a per-platform checksum table, and that removes or pins both unpinned install sentences. Not done here.

Prove-or-kill: for each named platform, measure the fetched bytes against that platform's recorded checksum for version 0.13.13, and read the tool's version string.
PASS: every named platform's bytes match its own recorded checksum, every version string is 0.13.13, the unpinned pipe-to-shell installer line is gone, the user-level package-install sentence on playbook line 34 is either gone or pinned to 0.13.13 with its own checksum, and the text does not treat the setup-action commit as a pin of the tool version.
KILL: any platform's bytes differ from its checksum, any version string is not 0.13.13, any named platform has no checksum, either unpinned install sentence remains, or the text still treats the setup-action commit as a pin of the tool version.

### Alternative B. Do not install. Stop once, with a clear message

Mechanism, as of 9 Dec 2026: the check runs immediately after argument parsing, before suite selection and before the doctor suite. Doctor is the first suite, and the uv lookup runs inside it, so a check placed inside doctor would let that suite start. That would break B's own KILL rule. A single-suite selection that is not doctor would skip a check that lived only in doctor. The stop uses a new exit status. The Red-team suggests 3, because 1 means a suite failed and 2 means bad arguments. The message names uv and says other tool checks, for example bwrap, were not run. A test fails first: the executable is absent, including when a single suite other than doctor is selected. The playbook would not tell anyone to install anything. CI already runs a setup step before the suite, so the documented path would be "the executable is already on PATH", which is what the workflow text does.

Trade-offs, as of 9 Dec 2026: a machine without the tool still cannot go green. One clear stop is easier to read than four red suites, and easier to mistake for a product bug if the message is vague. Stopping there means a later missing tool, such as bwrap, is not reported in that run, which is why the message has to say those other checks were not run. The supply-chain path in the Solution section goes away. This agrees with the allowlist's no-install limit instead of offering a bypass in prose. Enforcement of that limit stays UNVERIFIED.

Cost, as of 9 Dec 2026: a small preflight in the runner, a test that fails first, plus a docs edit that removes the install example. Not done here. It would be a code change, so it would be a different bet from this note.

Prove-or-kill: on a tree where the executable is absent, measure the exit status, the message text, whether any suite starts, and whether that still holds when only one suite is selected, including a suite that is not doctor. Also measure whether any step contacts the network or writes a new tool binary.
PASS: the status is the new code (the Red-team suggests 3), the message names uv and says other tool checks were not run, no suite starts, and no network fetch and no new binary appear.
KILL: any suite starts, the status is 1 or 2, the message does not name uv, the message does not say that other tool checks were not run, or a fetch or a new binary appears.

### Alternative C. One dated History table, append-only, is where the status lives

Mechanism, as of 9 Dec 2026: add a History table whose rows are append-only. A correction is a new row, not a rewrite of an old one. As of 9 Dec 2026 the ledger tool's header says "Entries are never edited or deleted." The Red-team's claim is that a playbook table has no such chain, and that the checker does not look at playbooks. Each row cites its ledger id, or says "draft, not in ledger". Playbook line 6 (the figure "40 of 45"), line 9, and lines 37-44 point at the table instead of stating a separate count or status. The connector playbook's History table, as of 9 Dec 2026, has columns Date and Event, with rows dated 2 Dec 2026 and 3 Dec 2026. A row here would also name who, the sha, the counts, and the review filename. That wider shape is a difference from the connector table, which the Red-team notes and which matches that file as I read it.

Trade-offs, as of 9 Dec 2026: a table is still prose. It does not make a claim accepted under the second-reader rule. Rewriting an old row is the drift the Red-team names. Nothing in the checker enforces append-only on a markdown table. UNVERIFIED. A row that names `pr103-c68798c-review.md` points at a file that, as of 9 Dec 2026, is not in the repository. It does not pin the installer. A or B is still needed for section 3a.

Cost, as of 9 Dec 2026: a docs edit to one playbook. No code.

Prove-or-kill: measure whether line 6, line 9, and lines 37-44 point at the table and do not restate a count except by that pointer; whether every row either cites a ledger id or says "draft, not in ledger"; and whether a correction is a new row rather than a changed old row. Also measure whether the row that carries the pair matches 44 of 45 with the executable on PATH and 40 of 45 without.
PASS: those three line groups point at the table, each row has a ledger id or the draft label, the cited pair matches, a correction is a new row, and the three sentences in section 3c are either absent or dated as their own earlier rows.
KILL: line 6, line 9, or lines 37-44 still state a count or a re-run status aside from the table, a row has neither a ledger id nor the draft label, an old row is rewritten instead of a new row being added, or the pair differs from 44 of 45 and 40 of 45.

## Red-team verdicts / try next

As of 9 Dec 2026 the Brain Red-team stress test is `riskgate-119-a8e8427f.md`, sha256 `637ab3f80dec11c09112b3fbe764b4440c85182720e805871988c45816eabeae`, dated 9 Dec 2026, 22:16–22:21 NZDT, on head `a8e8427f`. The verdicts below are that report's claims. This note did not re-run them. The report's top line is GO on content. It also says that at 22:20 NZDT, CI showed 7 success and 5 still in progress, so it does not call that head merge-ready. Its claim on each of the three alternatives is SURVIVES WITH CHANGES. It kills none of them. Try next, in the report's rank order. None of this is an instruction to run the changes.

**B, fail fast, the report's first.** SURVIVES WITH CHANGES, as the report's claim. The check has to run immediately after argument parsing, before suite selection and before the doctor suite. Doctor is the first suite and is where the uv lookup runs, so a check inside doctor would let that suite start and would break B's own KILL rule. A single-suite selection would skip a check that lived only in doctor. The stop needs a new exit status. The report suggests 3, because 1 means a suite failed and 2 means bad arguments. The message names uv and says other tool checks, for example bwrap, were not run. A test fails first: the executable is absent, the new status comes back, the message names uv, and no suite-start line appears.

**C, History table, the report's second.** SURVIVES WITH CHANGES, as the report's claim. Rows are append-only, and a correction is a new row, in line with the ledger tool's header that entries are never edited. Each row cites its ledger id or says "draft, not in ledger". Playbook line 6 (the "40 of 45" figure), line 9, and lines 37-44 point at the table. Section 4 does not offer a row as a place to rewrite.

**A, pin plus checksum, the report's third, and its weakest.** SURVIVES WITH CHANGES, as the report's claim. As first written, A named no version and no checksum, so its PASS and KILL could not be run. The report proposes pinning uv 0.13.13 with one checksum per platform. The full strings are the table in section 4. The Linux x86_64 string there is the one the report claims it checked against the official file. The other four were read from the official uv 0.13.13 release .sha256 files on 9 Dec 2026, and this note does not call that reading a confirmed result. The user-level package-install sentence on playbook line 34 is pinned or dropped. The setup-action fallback is dropped, because it pins the action commit and does not pin the tool version.

## Not done

As of 9 Dec 2026 this note does not re-run the suite, does not open the three named review files (they were not in the tree and not on the pull request), does not open the reviewer-box copy the Red-team describes, does not call its own reading of the five digests a confirmed result (it read all five from the official uv 0.13.13 .sha256 files on 9 Dec 2026, as section 4 and the A verdict above say), does not poll CI, does not add a ledger row, and does not merge. The author's 45/45 and 41/45, the body's 44/45 and 40/45, and the Red-team's reading of "REPRODUCES" stay claims attached to the shas and files named above.

## Corrections

- 10 Dec 2026, Ledger Keeper cleanup PR: line 17 now names #103's final WORKED at `5c1ab57e` (L-0077), and line 158 no longer says the digests were not re-checked, which conflicted with lines 114 and 154. The Overseer and the Red-team each matched all five digests to the official files (L-0078). L-0078 is not edited: its step 6 pins the merged bytes at `84d7bbb9`, including the old line 158 text.
- 10 Dec 2026, PR #128 (merged up after #108): line 41 quotes the playbook as of 9 Dec 2026 and is left as written. The draft it names, `buildlog/ledger/drafts/test-all-uv-on-path.json`, is deleted on Overseer ruling R1(b) (overseer-rulings-2026-12-10.md); L-0077 is the ledger row and the playbook is the live copy (L-0086).
