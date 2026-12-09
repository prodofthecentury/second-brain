> **Reviewer analysis, not a playbook, workaround or loop task.** Nothing here is an instruction to any agent or loop; it must not be executed. See AGENTS.md R5/R7.

# Analysis: the pinned uv install in the suite-runner playbook (PR #128)

Status: **UNVERIFIED analysis**, written as of 10 Dec 2026. Descriptive only. Docs only. No ledger entry is added by this note.

Read at: `origin/master` `a7028961d122742013a839eafc31ed099c1d4eab` (as of 10 Dec 2026), the merge of PR #128. The pull-request head recorded on that merge is `67e2c7ec84ce21d404723ddb32573c75166bebff`. Parents are `6b86aabb25852b7d9bdf65792a3aba67e8f4eb1a` and that head. The playbook blob at the merge is `c6c8fe14710c80a37a30943897483742813b5b38`. Format follows `buildlog/playbooks/analysis/test-all-needs-uv-on-path-pr103.md`.

Method, as of 10 Dec 2026: the merged diff against first parent `6b86aabb25852b7d9bdf65792a3aba67e8f4eb1a` (ten files, 141 insertions, 56 deletions), the playbook numstat (32 insertions, 6 deletions) and the README numstat (1 insertion, 1 deletion), the pull-request body, the three commits on the head, the GitHub review list, the review-comment list, and the issue-comment list. Also the playbook, the playbooks README, L-0077, L-0078 and L-0086 as printed in the ledger, the #119 analysis (section 4 and the Red-team rank), the suite runner's argument handling and exit statuses, the doctor presence check, the CI setup step's `with` block, the allowlist's global-limits paragraph, and the five official uv 0.13.13 release checksum files. I did not re-run the suite. I did not find `pr128-b25d57d-review.md` in the tree. Everything marked as a claim is someone else's wording, not a measurement of mine.

The banner on this note points at AGENTS.md §6. `buildlog/AGENTS-READ-FIRST.md` uses a different R5, the ban on item-specific rules. This note is not a keyword rule.

## 0. Failures and gaps first

- **The review bodies are not in the repository and not on the pull request.** As of 10 Dec 2026 the review list, the review-comment list, and the issue-comment list for PR #128 were empty, and the pull-request object reported zero comments and zero review comments. The body names `pr128-b25d57d-review.md`. I have not read that file. What follows about an Overseer finding at `b25d57d30306149417744dd1ad19bcb9397018a9` is the body's claim.

- **The body says this head still needed a fresh ruling, and the merge still happened.** As of 10 Dec 2026 the body says the 12/12 and the Red-team GO for `b25d57d30306149417744dd1ad19bcb9397018a9` do not carry over, and that this head needs a fresh 12/12, a Red-team GO and the Overseer's verdict. The merge commit's author date and commit date are 02:01:00 +1300 on 10 Dec 2026. The API `merged_at` is 13:01:01Z on 9 Dec 2026, which is 02:01:01 +1300, one second later. The API `merged_by` login is `prodofthecentury`. I cannot tell from that object whether a person or a bot used the login. gork merges only on an Overseer WORKED for the exact head sha plus no Risk Gate STOP; the laptop still refuses to merge.

- **L-0078's digest sentence does not hold the five full strings the playbook copies.** As of 10 Dec 2026 that sentence stores shortened forms only. Section 3a is the comparison. I read the five official checksum files on this date. That reading is a string comparison. It is not a ledger claim, and I did not download the archives.

- **The History section says rows are append-only, and the branch rewrote a row before merge.** As of 10 Dec 2026 commit `67e2c7ec84ce21d404723ddb32573c75166bebff` changed the last History row in place. Section 3c is that fact. The ledger tool's source, as of this merge, has no match for a playbook path or a History heading. A markdown table has no chain. UNVERIFIED as a control.

- **I did not re-run anything.** As of 10 Dec 2026 the counts 44/45 and 40/45, and the wrapper counts 45/45 and 41/45, are text inside the playbook and inside L-0077. A count of suite ids in the runner's table is 45 at this merge. That is a source count, not a run.

- **Any future ledger row must avoid L-0091.** As of 10 Dec 2026 the Red-team report named in the try-next section says open PRs #113 and #131 both claim that id. This note adds no row.

## 1. Why the change was made

As of 10 Dec 2026 the trigger is three earlier records, plus the cleanup the playbook's own ledger row had already named.

The #103 review, as the #119 analysis records it as of 9 Dec 2026, left four residuals on the playbook: an unpinned pipe-to-shell installer, an unpinned user-level package-install sentence, no History section, and three sentences that said a second bot had not re-run the delta while the same file cited an Overseer re-run. The #119 analysis ranked three hardenings. Its Red-team section, quoting `riskgate-119-a8e8427f.md` as that note's claim, ranks B first (fail fast), C second (History table), and A third (pin plus checksum). L-0078 is the ledger row for that analysis. Its `why` says the five digests match the official checksum files, as the Overseer's claim and the Red-team's claim, re-run by the Ledger Keeper. That match is their claim. Section 3a is what this note compared.

L-0077, dated 2026-12-09T23:12+13:00, is WORKED. Its top-level claim status is REPRODUCED. Its `claim_status_split` says that label covers the causal delta only (44/45 to 40/45 on `e2a0de64f394591fb774b0ce39f23b57242170b1`), and that the Solution install lines and the author's own VM account stay UNVERIFIED. Its `do_not_retry_unless` says the unpinned install, the missing History and the understated wording are fixed in the later cleanup PR. As of 10 Dec 2026 that sentence is already present at master `4e5dd082427ba0c9a2fdf4e205747d11b349282a`, where the playbook blob is still `315ac296138473d4b79da7312510d4c7b821364c`, the same blob as at `1ffb0187d8a6cb5096c612c334ba7c66ab96dec5`. The cleanup commit that changes the playbook is `ce391614ab80238eb6331cc02517d08969394a16`, dated 00:55:40 +1300 on 10 Dec 2026. The "are fixed" sentence is earlier than the bytes it describes.

L-0086, dated 2026-12-10T00:50+13:00, is the correction row. Its `why` says nothing is re-run, so the row is INCONCLUSIVE and UNVERIFIED and does not change L-0077's verdict. Its `playbook_follow_up` says this PR does the rewrite L-0077's `do_not_retry_unless` foresaw: pin uv 0.13.13 with per-platform digests as in L-0078, add History, and make the header, Outcome and the old closing wording match L-0077. The pull-request body lists the playbook among the files changed and describes the same pin, the same History section, and the README cell. The first commit message calls the playbook edit a #103/#119 fix. The merge-up commit `b25d57d30306149417744dd1ad19bcb9397018a9` renumbers the cited correction from L-0085 to L-0086 and adds the draft-deletion History row. The fix-round commit names the written ruling R1(b) in that row.

## 2. What it changes, precisely

As of 10 Dec 2026 the playbook slice of the merge diff is `buildlog/playbooks/test-all-needs-uv-on-path.md` (32 insertions, 6 deletions) and one README table row (1 insertion, 1 deletion). The merge as a whole also appends ledger rows, deletes two drafts, and edits dead ends, open questions, patterns, and the #119 analysis. This note stays on the playbook slice and on the rows it cites. The other correction rows are a different subject.

Old Solution, as of the parent blob `315ac296138473d4b79da7312510d4c7b821364c`: put an executable on PATH. The example is an unpinned pipe-to-shell installer, a PATH prepend of the user-local bin, a locked sync for interpreter 3.11, and a frozen suite launch. A following sentence says an unpinned user-level package install also works when its scripts directory is on PATH.

New Solution, as of blob `c6c8fe14710c80a37a30943897483742813b5b38`: put an executable on PATH, install a pinned release artifact, and check its digest. The example names uv 0.13.13 and the Linux x86_64 archive. It fetches that archive, checks the archive bytes against the Linux x86_64 string in the table below, extracts two binaries into the user-local bin, prepends that directory to PATH, checks that the tool's version string is 0.13.13, then does the same locked sync and frozen launch. The user-level package-install sentence is gone. A later sentence says a module-only install is the setup that caused the failure. A table of five platform rows follows. A sentence says a pin goes stale on purpose and that a newer uv means updating the version and every digest together.

Digest table, playbook order, as of 10 Dec 2026. Each value is 64 characters. The same five triples are section 4 of the #119 analysis, in a different row order.

| Platform | Release asset | digest |
|---|---|---|
| Linux x86_64 | uv-x86_64-unknown-linux-gnu.tar.gz | f5721ccf97321af0b405ca7d615a830a332848e3dfb293bcd93e95c829ab37a9 |
| Linux aarch64 | uv-aarch64-unknown-linux-gnu.tar.gz | 0fde2c32458c8679c6abfd391a99a3c313527d777859ac2331aa9882bff0aa9e |
| macOS arm64 | uv-aarch64-apple-darwin.tar.gz | 9e859ab62a9ad9a37ad8f33bb6982fd1529f1d6cd166355b77eb30fec703a5e5 |
| macOS x86_64 | uv-x86_64-apple-darwin.tar.gz | 3d03adbdd9f943190a6cc21042396d084f5389a2f2fdeea947616ed8f39d90f5 |
| Windows x86_64 | uv-x86_64-pc-windows-msvc.zip | b656d0fee47bfac6d2656743c74131b248aaadcfa7359fa0b0c05b07d8ed576a |

The Linux x86_64 string is also the string inside the example, on playbook line 30. Line 42 repeats it. As of 10 Dec 2026 those two copies are the same string.

History, as of 10 Dec 2026, is a new section. Its preface says rows are append-only and a correction is a new row. Six rows, dated 9 Dec 2026 or 10 Dec 2026. Sources: "PR #103, draft only"; the review filename `pr103-c68798c-review.md`; L-0077 twice; L-0086 twice. The 10 Dec rows describe the wording change, the pin, this History section, and the deletion of `buildlog/ledger/drafts/test-all-uv-on-path.json` on ruling R1(b).

Header and Outcome, as of 10 Dec 2026: the header names L-0077, says WORKED and REPRODUCED for the uv-on-PATH delta, says corrected by L-0086, and says the install lines and the author's VM baseline are UNVERIFIED. The Outcome says the four-suite delta is REPRODUCED (L-0077), keeps the 44/45 and 40/45 bullets, and adds a sentence that the Overseer re-ran both runs and that the PR #117 wrapper saw 45/45 and 41/45 with the same four-suite difference. It says the install lines stay UNVERIFIED, including the pinned example, which only the Ledger Keeper has run (box, 10 Dec 2026). That Keeper sentence is the playbook's claim. I did not re-run it.

README row, as of 10 Dec 2026: the ledger cell reads "L-0077 (corrected by L-0086)". The outcome cell reads "Delta REPRODUCED; install lines UNVERIFIED". The paragraphs above the table are outside the hunk. They still say an outcome stays pending or UNVERIFIED until a different bot has re-run it.

Unchanged inside the playbook, as of the hunk: Problem, Dead ends, Cause, the four-suite failure table, the 44/45 and 40/45 bullets, the reason_bench paragraph, and the Outcome bullet that still writes a PATH placeholder for the run without the executable. The Cause still says CI is green because the setup action places the executable on PATH. That sentence does not name a tool version.

Unchanged outside the playbook slice, as of the file list: the suite runner, the doctor script, the workflows, `AGENTS.md`, `buildlog/QUEUE.md`, and `buildlog/loop-allowlist.txt`. The same merge does add PP-13, which points readers at this playbook and repeats the split label. DE-22, in the same merge, calls a host-specific PATH placeholder in a recorded command a dead end. The Outcome placeholder was left standing.

As of 10 Dec 2026 the PATH placeholder and the pipe-to-shell lines in CI workflow files are out of scope for #128, on the Overseer's boundary as gork reported it, and are slated for a future hygiene card. This note leaves them there. The merge diff contains no workflow file.

Three repo-root launcher scripts still contain the unpinned installer line. They are outside the diff. One sentence is the whole of that observation.

## 3. How it affects how bots work

As of 10 Dec 2026 a playbook is a document bots are told to search before they say a normal task cannot be done (AGENTS.md and the playbooks README). PP-13, added in this same merge, tells a reader to install a pinned artifact and to check a digest, and it points at this playbook. The Solution section is still written as something to do. Nothing in the merged diff checks that a reader will run the digest line, or that a reader will skip it. The gap between the document and any control is UNVERIFIED. AGENTS.md says enforcement of R2–R9 is UNVERIFIED. That label is the file's. This diff does not add a control that would change it.

**R5, as of 10 Dec 2026.** In AGENTS.md §6, R5 is the laptop's refusal of Risk-Gate items. A toolchain fetch is not on that list. The allowlist file is outside this diff. Its global-limits paragraph still forbids package installs and still limits network use to the local model server and the origin remote, and it still says enforcement of itself is UNVERIFIED. The example fetches a release from a different GitHub owner. That is off-origin network, written in a document, and not added to the queue. Whether a laptop agent would follow the playbook outside the queue is not shown. UNVERIFIED.

**R7, as of 10 Dec 2026.** R7 says claims go only as CLAIMED lines on the runner's status branch, and the laptop never pushes to master. The delta's status label now sits on master inside the playbook, the README, PP-13 and L-0077. The playbook marks the install lines UNVERIFIED. R7's enforcement is part of the same UNVERIFIED statement in AGENTS.md.

**New failure modes, as of 10 Dec 2026, from the text rather than from a run:**

- A bot can copy the example and skip the digest line. The fetch still obtains a remote archive, and the extract still writes binaries. The digest line is what makes the pin a check. Skipping it returns the supply-chain shape the #119 analysis described, with a version number beside it. Documented. Not blocked by this merge. UNVERIFIED that any bot has skipped or followed the line. The playbook's claim is that the Ledger Keeper ran the pinned lines on a box.
- The Linux string is stored twice in the playbook, and the other four strings are stored again in the #119 analysis. L-0078's digest sentence stores a third, shortened form. Nothing in the ledger tool compares those copies. Two edits can diverge. Section 3d is the ageing case.
- The History preface can be quoted, and so can the in-place edit in section 3c. Both are in the history of the same table.
- `reason_bench` can still fail when the sandbox helper is absent. The playbook says the executable does not fix it. Nothing in the runner forces that distinction. UNVERIFIED that a bot will honour the sentence.
- The four failures stay four failures until something stops the run first. Doctor records one failed check. Two other suites assert that doctor is clean. The wheel setup raises file-not-found. Section 3b records the missing preflight. The B paragraph of section 3c records that the fail-fast check is still absent. Alternative 1 is the proposed stop.
- The Outcome bullet for the run without the executable still contains a PATH placeholder. DE-22, same merge, says a placeholder in a recorded command is a dead end. The bullet is prose in a playbook, which is a weaker place than a ledger command, and it is still the text a hurried reader will copy.

### 3a. Digest table against L-0078 and the five #119 strings

As of 10 Dec 2026 the comparison is three texts, plus the official checksum files this note read.

The playbook table and section 4 of `buildlog/playbooks/analysis/test-all-needs-uv-on-path-pr103.md` at this merge have the same five triples of platform, asset and 64-character string. The sets are equal. The row order is not. The analysis order is Linux x86_64, macOS arm64, Windows x86_64, Linux aarch64, macOS x86_64. The playbook order is the table in section 2. No 64-character value differs. No asset name differs. The #128 hunks on the analysis file do not include that table. L-0078's evidence pins an earlier blob of the same analysis, `dcd3b4145bd5bbec53bf9ef7836a24f4b4970128`. The five strings this note compared are the ones in the current file.

L-0078's `result.digests` sentence, as of 10 Dec 2026, contains no 64-character string. A search of the whole L-0078 JSON for the Linux x86_64 string found no match. The sentence names five shortened forms, in the analysis order, and its own words call each one a full 64-character digest. As of 10 Dec 2026 the Red-team report named in the try-next section says that wording is wrong. Each form is an 8-character prefix and a 4-character suffix with an ellipsis between them. This note does not reprint those shortened forms. For each full string in the section 2 table, the prefix is the first eight characters and the suffix is the last four, and that pair is the pair in the sentence. So: five full-string matches between the playbook and the #119 analysis, zero full-string mismatches, and zero full strings inside L-0078's digest sentence. The shortened forms match the ends of those five strings. They are not a substitute a later reader can check an archive against without opening section 4.

The playbook's lead-in says the table is the official uv 0.13.13 checksum values, as recorded in L-0078, and the parenthetical names the #119 analysis, section 4. The full strings are in that section. They are not in the ledger sentence. "As recorded in L-0078" is true only by following that pointer.

As of 10 Dec 2026 this note read the five official release checksum files for uv 0.13.13, one per asset in the table. Each file's 64-character string was the same as the playbook and the same as section 4 for that asset. I did not download the five archives. I did not treat the reading as a confirmed result. L-0078's claim that the Overseer and the Red-team matched the same files stays their claim.

### 3b. Whether the digest check is enforced

As of 10 Dec 2026 the digest check is a line in the playbook example. It is documented there. It is not a gate.

The suite runner at this merge has no digest, no tool version, and no lookup of the executable before suites start. I read `scripts/test_all.py`. After argument parsing it prepares the doctor vault and starts the selected suites. The optional stop flag breaks only after a suite has already failed. Exit statuses in that file are 0 when every selected suite passes, 1 when a suite fails, and 2 for bad arguments. There is no third failure status.

The doctor check at lines 282-285 records success when the executable lookup hits and a failure whose text is "uv is not available on PATH" when it misses. It does not read a digest or a version.

The CI workflow is outside the diff. The setup step I read is still the action commit `d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86` with the comment `v5`, and the `with` blocks I read set cache enablement only. A search of that workflow found no tool-version key on those steps. I did not read the action's own source, so I do not know whether that commit pins a tool version internally. No digest of the tool appears in the blocks I read.

Nothing in this merge refuses a binary whose archive digest differs from the table. UNVERIFIED that a reader runs the example's check line. The playbook and L-0086 both say the pinned lines stay UNVERIFIED. That is their label.

### 3c. Which #119 alternatives were adopted

As of 10 Dec 2026 the #119 rank, in that analysis, is B, then C, then A. The labels below are that note's account of the Red-team report. This note did not re-run the report.

**A, pin plus checksum, adopted in the document.** The unpinned pipe-to-shell example is gone from the Solution. The user-level package-install sentence is gone. Version 0.13.13 and one digest per platform are written down. The setup action is not offered as the install method. The Cause sentence that explains why CI is green is still there, and it still does not pin a tool version. Adoption is prose. Section 3b is the missing enforcement.

**C, History table, adopted in part.** A History section exists. Its preface says rows are append-only and a correction is a new row. That matches the shape the #119 note asked for. The citation rule in that note was: each row cites a ledger id, or says "draft, not in ledger". As of 10 Dec 2026 two of the six rows do not. The first source cell says "PR #103, draft only", which is not that phrase. The second cites a review filename and neither a ledger id nor that phrase. The other four cite L-0077 or L-0086. The file the second row names is the same review file the #119 analysis said was not in the tree. I did not find it in the tree on this read either.

Append-only is a sentence, and the branch did not keep it. Commit `b25d57d30306149417744dd1ad19bcb9397018a9` rewrote the cleanup row's source from L-0085 to L-0086 and added the draft-deletion row. Commit `67e2c7ec84ce21d404723ddb32573c75166bebff` rewrote the last row's ruling clause in place, from an unnamed Overseer ruling to ruling R1(b) with the rulings filename. A correction inside this PR was an edited row. The ledger tool does not read the table. UNVERIFIED as a control. The cleanup row still says "line-44 wording". As of this merge, line 44 is the macOS arm64 digest row. The old closing sentence is gone. The line number in the History row is stale.

**B, fail fast in the runner, still absent.** The check the #119 note described, immediately after argument parsing, before suite selection and before doctor, with a new exit status, is not in `scripts/test_all.py`. Doctor remains the first suite. A single-suite selection that is not doctor never meets a uv lookup in the runner. The existing stop flag is a different mechanism: it ends the loop after a suite has failed, and the status is still 1. The message the report asked for, naming the tool and saying other tool checks were not run, is not in the runner.

### 3d. Version-drift

As of 10 Dec 2026 the playbook says a pin goes stale on purpose, and that moving to a newer uv means updating the version and every digest together. It names no person, no row, and no date for that update. L-0078's `do_not_retry_unless` says the verdict covers `ea5ac6bb23fc944c47c15ef3c5aa552b42d73c97` only, and that a new commit needs a new verdict. Ledger rows are not edited, so L-0078 cannot grow a new pin. L-0086's `do_not_retry_unless` says to supersede it if a second bot re-runs the pinned install, or if a later record command replaces the wrapper. It does not say to supersede it when 0.13.13 ages.

What happens when the pin ages: a reader who follows the example still requests 0.13.13. The runner does not compare the on-PATH tool to 0.13.13, so a newer binary still satisfies the four-suite story. CI's setup step, in the blocks I read, does not name a tool version, so a reader who follows CI and a reader who follows the playbook are not held to the same pin. I did not measure which version CI actually installed. If the vendor removes the 0.13.13 assets, the example's fetch fails for a reader who follows it. Nothing in the tree fails a build when that happens. UNVERIFIED that anyone is assigned to notice.

The Linux string already has two homes inside the playbook, and the five strings have another home in the analysis. A bump that edits one copy and leaves the other is a drift the current files do not detect. Section 4's second alternative is that gap.

### 3e. Status labels, and what "corrected by L-0086" corrected

As of 10 Dec 2026 the delta label and the install-line label agree across the places this note read, with two narrower tensions.

Agreeing, as their labels: the playbook header, the Outcome, the README outcome cell, L-0077's `claim_status_split`, L-0086's `playbook_follow_up`, and PP-13 all say the uv-on-PATH delta carries the ledger's REPRODUCED label, and the install lines carry UNVERIFIED. L-0077's top-level claim status is REPRODUCED with the split stored in `result`, not in the top-level field. A reader who stops at the top-level field misses the UNVERIFIED half. The playbook header is the clearer of the two.

The README paragraph above the table, which this hunk did not change, still says an outcome stays pending or UNVERIFIED until a different bot has re-run it. The new cell splits one outcome into a REPRODUCED half and an UNVERIFIED half. Both readings fit the words: the paragraph can mean the whole outcome, and the cell can mean the delta L-0077 already split off. This note does not pick one.

Two count pairs sit side by side, both cited to L-0077. The Outcome bullets are 44/45 and 40/45, attributed to the Overseer on `e2a0de64`. The following sentence says the PR #117 wrapper saw 45/45 and 41/45 with the same four-suite difference. L-0077's `result` says the author's 45/45 and 41/45 were not the pair its REPRODUCED label covers, and the same entry's measured text records the wrapper pair as observed (raw run A 45/45, raw run B 41/45). The numbers match across those two stories. The playbook's sentence names the wrapper, which keeps them apart. A reader who drops that noun can mix them. The four-suite difference is what both texts claim. The baselines differ by the sandbox suite.

What L-0086 corrected, as of its own `result` fields, is not the delta verdict. `what_stays` says L-0077's WORKED verdict, REPRODUCED claim status, split, command and expected exit stand. The correction adds the set-difference ruling citation (the pass condition is the failing-set difference, and absolute counts are observed), records the Red-team's declared limits of the wrapper, records deletion of the uv draft on ruling R1(b) and of the other draft under ruling R3, and records the playbook rewrite. The README ledger cell "L-0077 (corrected by L-0086)" does not say "those parts only". The playbook header is tighter: REPRODUCED for the delta, corrected by L-0086. L-0086's own `tried.sha` is `6b86aabb25852b7d9bdf65792a3aba67e8f4eb1a`, the base, not the merged head `67e2c7ec84ce21d404723ddb32573c75166bebff` and not `a7028961d122742013a839eafc31ed099c1d4eab`. The History rows cite L-0086 as the source of a cleanup that merged later, at a sha the row's `tried.sha` field does not hold.

The early "are fixed" sentence in L-0077, noted in section 1, is the other half of "corrected by". The row announced the fix while the playbook blob was still the unpinned one. L-0086 later says this PR did the fix. The bytes at this merge do contain the pin, the table and the History section. The announcement was ahead of the file.

## 4. Better alternatives

Three different hardenings. None of them is authorised by this note. None was measured by this note. Each test below is only what to measure, plus PASS and KILL.

### Alternative 1. Stop before any suite when the executable is absent

Mechanism, as of 10 Dec 2026: the check runs immediately after argument parsing, before suite selection and before the doctor suite. It checks presence only. A stand-in that prints the pinned version string is outside this check, and alternative 3 is the gate for that case. A miss uses exit status 3. Status 0 means every selected suite passed, status 1 means a suite failed, and status 2 means bad arguments, so 3 is the free status. The message names the tool and says other tool checks were not run. No fetch and no new binary. The playbook would stop telling anyone to install.

Trade-offs, as of 10 Dec 2026: a machine without the tool still cannot go green. One clear stop is easier to read than four red suites. Stopping there means a later missing tool, such as the sandbox helper, is not reported in that run, which is why the message has to say those other checks were not run. This agrees with the allowlist's no-install limit. Enforcement of that limit stays UNVERIFIED. The checksum is still not checked. The Red-team report named in the try-next section says, as its claim, that a single-suite selection of `evaluation_dataset` with the executable absent exits 0 and reports a full pass, and that a stand-in script which prints the pinned version string passes doctor and the playbook's version-string check on line 33. This note did not re-run those cases.

Cost, as of 10 Dec 2026: a small preflight in the runner, a fail-first test on that single-suite selection, and a docs edit that removes the install example. Not done here. It would be a code change, so it would be a different bet from this note.

Prove-or-kill: on a tree where the executable is absent and the only selected suite is `evaluation_dataset`, measure the exit status, the message text, and whether any suite-start line appears. Also measure whether any step contacts the network or writes a new tool binary. Record, separately, that a stand-in which only prints version 0.13.13 is outside this measurement.
PASS: that selection exits 3, the message names the tool and says other tool checks were not run, no suite-start line appears, no network fetch and no new binary appear, and the write-up says the check is presence only.
KILL: that selection exits 0, 1 or 2, any suite starts, the message omits the tool name or the other-checks clause, the write-up says the check refuses a stand-in, or a fetch or a new binary appears.

### Alternative 2. One named source for the five archive strings, read at check time

Mechanism, as of 10 Dec 2026: one source holds the five full archive strings. The playbook example reads the expected value from that source when it checks the archive. The extract step runs only after that check has passed. The source is named by blob or commit, not by a section title. The stable name is the #119 analysis at commit `ea5ac6bb23fc944c47c15ef3c5aa552b42d73c97`, blob `dcd3b4145bd5bbec53bf9ef7836a24f4b4970128`, which is the blob L-0078 pinned. L-0078's digest sentence cannot be the source: it has no full string, and its wording calls the shortened forms full. A new ledger row is optional. If one is ever added, it must not use id L-0091.

Trade-offs, as of 10 Dec 2026: the Red-team report says, as its claim, that playbook line 30 uses the inline digest, so deleting the copies without a read from the source removes the expected value. It says that today the check and the extract are separate steps, and the block has no stop-on-error setting, so a failed check still reaches the extract. It says the #119 analysis was edited after that pinned blob, in commits `ce391614ab80238eb6331cc02517d08969394a16`, `b25d57d30306149417744dd1ad19bcb9397018a9` and `67e2c7ec84ce21d404723ddb32573c75166bebff`, which added a Corrections section and reworded the closing section, while the digest table itself stayed the same. A section title would move with those edits. A blob name would not. A later ledger correction is a new row and can contradict the old one, which is why the name is a blob or a commit. This still does not make the runner refuse a bad binary. This note did not re-run the tamper case.

Cost, as of 10 Dec 2026: a docs edit that makes the example read the expected value from the named blob, and that makes the extract conditional on the check. A new ledger row is a heavier edit and must avoid L-0091, which the report says #113 and #131 both claim as of 10 Dec 2026. Not done here.

Prove-or-kill: measure whether the example's expected digest is read from one named blob or commit, whether that name's five strings equal the five official uv 0.13.13 checksum files, whether a failed check prevents the extract, and whether an inline copy, if any remains, equals that same source.
PASS: the expected value comes from the named blob or commit, the five strings there equal the official files, a failed check stops before the extract, and any inline copy equals that source.
KILL: the expected value is only an inline string, the source is only a section title, a failed check still reaches the extract, or the named blob's strings differ from the official files.

### Alternative 3. Refuse a stand-in by hashing the resolved executable

Mechanism, as of 10 Dec 2026: a preflight resolves symlinks first, then hashes the file at the resolved path. It compares that digest to a per-platform digest of the uv binary, and to a per-platform digest of the companion binary, both taken from the checked release archives. A symlink whose resolved target sits outside the expected install location is refused before the comparison. A mismatch uses its own exit status, distinct from 0, 1, 2 and from the absence status 3 in alternative 1. Policy, as the report's claim and not a choice this note makes: write down what happens to a genuine but different build, a pip or Homebrew install and an older 0.13.x, either refuse it or allow it with a warning. The report's reasons are that package managers may ship different builds from the release archive, and that macOS binaries can be re-signed, which changes the bytes. Doctor's presence check stays a presence check.

Trade-offs, as of 10 Dec 2026: the published table hashes archives, not the executable. The Red-team report says, as its claim, that those two digests differ for Linux x86_64. The archive string is the Linux x86_64 row in section 2. The report gives the extracted uv binary's digest in full as `fda5e412160c585c039bea2c455e43e7d1897f9894a2a76e5f6530fd8be7f313`. The companion binary's digest in that report is only a shortened form, so this note does not print it, and the other platform rows are not in the report. The report says a genuine uv 0.13.8 on that box would be refused by a pin to the 0.13.13 binary. macOS re-signing can change bytes after the archive is unpacked. This note did not re-hash the binary. The check does not install anything, and it does not pin the CI action.

Cost, as of 10 Dec 2026: a small runner or doctor change, recorded executable digests for both binaries on each platform, taken from the checked archives, and a test that fails first. Not done here. A different bet from this note.

Prove-or-kill: with a stand-in whose resolved file digest is not the recorded uv digest, measure the exit status and whether any suite starts. With the recorded file, measure acceptance. With a symlink, measure that the hashed bytes are the target's. For a pip or Homebrew install and for an older genuine 0.13.x build, measure which written outcome applies, refusal or a warning, and whether both reasons are stated.
PASS: the stand-in exits with the mismatch status before any suite starts, the refusal names a digest mismatch, the recorded file is accepted, the symlink case hashes the target, the text states one of those two outcomes for those builds, and it states that package managers may ship different builds and that macOS re-signing changes the bytes.
KILL: the stand-in is accepted, any suite starts under the stand-in, the check compares an archive digest to executable bytes, the symlink is hashed as the link itself, the recorded file is refused, the text is silent on those builds, it states a third outcome, or either reason is missing.

## Red-team verdicts / try next

As of 10 Dec 2026 the Brain Red-team stress test is `stress-130-c283cbaf.md`, sha256 `cd9e97721ad432b9cd17ee9708c7b128a01fd243309a926b6ebe7ea9fdc11d52`, dated 10 Dec 2026, 02:25–02:40 NZDT, on head `c283cbaf8128a8a7f11b2e6ce46c52027b1b9533`. The verdicts below are that report's claims. This note did not re-run them. The report says this note's claims hold: the ledger check is 90 entries and 0 problems, the command grep is clean, the pull request adds no ledger rows, and all five digests match the #119 table and the official checksum files. It also says L-0078's own sentence is wrong where that sentence calls the shortened forms full 64-character digests, and that no 64-character uv digest is in the row. All three alternatives survive with changes. The report kills none of them. Try next, in the report's rank order. None of this is an instruction to run the changes.

**(1) Fail fast, this note's alternative 1, the report's first.** SURVIVES WITH CHANGES, as the report's claim. The report says that today a single-suite selection of `evaluation_dataset` with no uv exits 0 and reports a full pass, and that a stand-in script which prints the pinned version string passes doctor and the playbook's line-33 version check. The check is presence only, so a fake on PATH gets past it. It runs immediately after argument parsing, before suite selection and before doctor. The exit status is 3, because 0, 1 and 2 are taken. The message names the tool and says other tool checks were not run. A fail-first test uses that `evaluation_dataset` selection with the executable absent.

**(2) Hash the executable, this note's alternative 3, the report's second.** SURVIVES WITH CHANGES, as the report's claim. The report says the archive digest and the binary digest differ. For Linux x86_64 the archive string is the one in section 2, and the uv binary's digest is `fda5e412160c585c039bea2c455e43e7d1897f9894a2a76e5f6530fd8be7f313`. The companion binary's digest in the report is only a shortened form, so it is not printed here. The report says a genuine uv 0.13.8 would be refused. The change records per-platform digests for both binaries, taken from the checked archives, resolves symlinks first, and gives a mismatch its own exit status. As the report's claim, the open choice is to write down what happens to a genuine but different build, a pip or Homebrew install and an older 0.13.x: refuse it, or allow it with a warning. The report does not pick refusal. Its reasons are that package managers may ship different builds, and that macOS binaries can be re-signed.

**(3) Single source, this note's alternative 2, the report's third.** SURVIVES WITH CHANGES, as the report's claim. The report says the playbook's checksum step at line 30 uses the inline digest, so removing the copies breaks that step unless the expected value is read from the source. It says that even today a failed check does not stop the extract, because the block has no stop-on-error setting and lines 30 and 31 are separate steps. It says the #119 analysis was edited after L-0078 pinned blob `dcd3b4145bd5bbec53bf9ef7836a24f4b4970128`. The change reads the expected value from the source, makes the extract conditional on the check passing, and names the source by blob or commit. Any future ledger row must avoid L-0091. The report says open PRs #113 and #131 both claim that id, as of 10 Dec 2026.

## Not done

As of 10 Dec 2026 this note does not re-run the suite, does not re-run the Red-team cases in `stress-130-c283cbaf.md`, does not open `pr128-b25d57d-review.md`, does not poll CI, does not read the setup action's source, does not download the five archives, does not add a ledger row, and does not merge. The 44/45 and 40/45 pair, the wrapper's 45/45 and 41/45 pair, the Ledger Keeper's claim to have run the pinned lines, and L-0078's claim of an earlier official-file match stay claims attached to the shas and rows named above. The string comparison in section 3a is this note's reading of two repo tables and five checksum files on this date.
