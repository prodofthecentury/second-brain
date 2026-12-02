# Analysis: the "agent without a connector" playbook (repo as message bus)

Status: **UNVERIFIED analysis (H2)**, written 2 Dec 2026, 22:41 NZDT, by the Playbook Analyst. Docs only, no ledger entry added (see "Not done").
Read at: master `05b889c3` (squash of PR #13). Playbook: `buildlog/playbooks/agent-without-connector.md`; index: `buildlog/playbooks/README.md`. All times NZDT, 2 Dec 2026.
Method: file reads, `git log` / `git show` on fetched refs, unauthenticated GitHub REST reads of branch metadata. I re-ran nothing on the laptop. Everything marked "inference" is my reading, not a measurement.

## 0. Failures and gaps first (H3)

- **The hardened loop has never been exercised.** Q-001 ran CLAIMED 21:53:54 to DONE 22:37:14 (`antigravity/status`) on the pre-hardening docs at `076a50b`. R1-R7 reached the PR at 22:23 (`e461946`) and master at 22:37:08. The DONE line's next-step text still says "git pull on master", which R3 forbids. Inference: the owner pasted the loop goal once at the start, and a pasted snapshot does not update when the repo file does.
- **A status line was wrong.** The 22:37:14 DONE line says Q-001 was marked DONE "on master and pushed". Master's tip is `05b889c3`, `origin/master:buildlog/QUEUE.md` still says "Q-001 CLAIMED", and `antigravity/laptop-measure` QUEUE.md also still says CLAIMED. The DONE mark exists nowhere I could find.
- **A ledger id collision is already live.** Open PR #14 (`antigravity/laptop-measure` @ `f0c8be3`, based on `076a50b`) adds its own `L-0025` with `prev_hash` `61dbeb6a` (L-0024). Master's `L-0025` is the playbook entry and master's tip is L-0027. Merging #14 as-is breaks the hash chain.
- **Reviews for the merged head are not on record.** Only 5 review files exist (`pr13-{7be3dc0f,88a5263b,c81de380,e4619463,fd134573}-review.md`), not 7. The PR has 7 fix commits; the last two (`4ab9baf` round-6, `1283df5` round-7) have no review file, and the merge came 3 minutes after the last commit (22:34 to 22:37:08). Whether the Overseer cleared the merged head is not in anything I read.
- **The outcome is still unproven.** L-0025 is INCONCLUSIVE/PENDING; OQ-18 is open. No file shows R2-R7 are enforced by anything. `ENFORCEMENT IS UNVERIFIED` is the correct label.

## 1. Problem and winning approach

Problem (playbook "Problem"): Grok Bot said it could not work autonomously with Antigravity, a local IDE agent on the owner's laptop with no connector and no API.

Approach (playbook "Solution", L-0025): the shared git repo is the message bus. Root `AGENTS.md` read first; `buildlog/QUEUE.md` as the task queue; `buildlog/ANTIGRAVITY-LOOP-GOAL.md` pasted once by the owner; one-line `STATUS.md` pushes to branch `antigravity/status` (task start, each step, every 10 min); a watcher (PR-opened listener plus 20-min cron, outside the repo) wakes gork; Overseer reviews, owner merges. Safety layer added by review: R1-R7 (AGENTS.md §6, loop goal, playbook), `buildlog/loop-allowlist.txt`, HALT path `buildlog/HALT`, DE-15.

What is actually evidenced (my check of OQ-18's "match STATUS lines to artifacts", UNVERIFIED until a second reader repeats it):

| STATUS line (NZDT) | Matching commit on `antigravity/*` |
|---|---|
| 22:02:46 WORKING | `d3458f2` hypothesis card, 22:02:38 |
| 22:12:53 TESTING | `d3fec62` f-string fix, 22:12:46 |
| 22:32:01 WORKING | `c5389dc` two measurement runs, 22:31:53 |
| 22:35:34 PR-OPEN | `f0c8be3` ledger entry, 22:35:27; PR #14 is open |

Timestamps line up within about 10 seconds. `laptop-2026-12-02-run1.txt` records `git_sha` `d3fec62`, `git_dirty` false, Windows, an i7-6700HQ, 15.91 GiB RAM, hermes3:3b tok/s. That is consistent with real execution on a Windows machine. It does not prove it was the owner's laptop: the laptop's commits are unsigned (no `gpgsig` on `5f06086`, `d3458f2`, `d3fec62`, `c5389dc`, `f0c8be3`, `2f9e282`, `076a50b`) and carry the author `Second Brain System <secondbrain@local>`. Commits elsewhere in the repo are signed: `1283df5` and `4ab9baf` have an SSH signature (Cursor), and `05b889c` has GitHub's web-flow PGP signature. "Signed" therefore does not mean "the owner".

## 2. Why each failed attempt failed

| # | Attempt | Root cause | Hidden assumption | Evidence |
|---|---|---|---|---|
| 0 | "Can't work with Antigravity" (live screen watching; a connector) | Treated autonomy as needing a live, bidirectional channel into the laptop | The channel had to be one the AI vendor provides | Playbook "Dead ends" (two bullets only). No log or ledger entry records the original refusal; L-0025 is the first entry. Thin evidence. |
| 1 | PR #13 @ `7be3dc0f` | Shipped a public queue the laptop pulls and executes, plus a top-of-file "search for a workaround before saying can't" rule with no safety carve-out | "Only gork adds tasks" is a control; a playbook draft is safe to read as proven | L-0026; round-1 review fix 1, 2, 4. Repo public, `master`, `antigravity/status`, `antigravity/laptop-measure` all unprotected; many agents push as one account. |
| 1b | Same | Overclaim | "The status line appeared" means "the design worked" | Round-1 fix 3 quotes "design worked", "WORKED as a design", "every piece exists" (watcher not in repo). H2 allows WORKED only when REPRODUCED. |
| 2 | `88a5263b` | Fixed the playbook, not the files the laptop is told to follow | Flagging a bad line in a doc edits it | L-0027; round 2: `ANTIGRAVITY-LOOP-GOAL.md` and `AGENTS.md:98` still said "Never block on the owner... take the next task"; no HALT check; claims pushed toward master. |
| 3 | `c81de380` | The same rule lived in several files and only some were updated | One authoritative copy of a rule | Round 3: AGENTS.md §6 still said "claim it in a commit first" while the loop goal said otherwise; HALT had no path; allowlist file did not exist; "that the Overseer must accept" tried to bind the reviewer. |
| 4 | `e4619463` | Contradictions across five docs; allowlist entries were commands, not bounds | An allowlist of names is an allowlist | Round 4: `QUEUE.md`, playbook item 2, playbook P0 and `ANTIGRAVITY-GOAL-STEP3.md` still said commit-claim / `git pull`; `laptop-measure` = "run a measurement command named in the task brief" (arbitrary exec); `feature-branch-pr` allowed any branch. |
| 5 | `fd134573` | Allowlisted scripts came from unprotected branches | "Already on master, unmodified" names a file | Round 5: `tools/measure_laptop.py` was not on master, only on unprotected `antigravity/laptop-measure`; `python -m pytest -q` with no path runs feature-branch tests. Needed (a) local-only copy, (b) pinned sha256, or (c) merge first. |
| 6-7 | `4ab9baf`, `1283df5` | Rounds 6 and 7 addressed exactly round 5's finding (local-only/pin rule; detached `origin/master` worktree) | n/a | Commit messages and the final R4 text in `ANTIGRAVITY-LOOP-GOAL.md`. No review files. |

Pattern across rounds 1-5 (my reading): the Overseer found a new class of hole each round because the author fixed the quoted line, not its siblings. Three structural causes:

1. **Rule duplication.** The same R-rules are copied into AGENTS.md §6, the loop goal, the playbook and QUEUE.md. Four of five rounds were drift between copies.
2. **Controls written as prose.** Every control (HALT, allowlist, R3) is an instruction to an LLM. The final text says so itself: "nothing in this repo enforces R2-R7".
3. **Exec surface kept widening under pressure.** Fixing "run the brief" created "run a script", which created "which copy of the script". Each answer moved trust somewhere else (branch, file, hash) rather than removing it.

Self-inflicted confusion: `AGENTS.md` now has two different "R1-R7" sets. Line 39 is the queue R1 (branch protection); line 62 is the hard-rule R1 (Verified). `AGENTS.md:67` R6 is "One worker at a time. Don't spin up extra agents", which the queue design and the number of bots in play already violate. A 3B reader can cite the wrong "R1".

## 3. Why the win worked, and what breaks it

What it depends on (each is observed or stated in the files, not assumed):

- **Git is the one channel both sides can already authenticate to.** The laptop agent can run `git` and push; cloud bots can read GitHub. No new vendor feature is needed.
- **One trusted writer for the inbound side.** Tasks come from `master`, which the GitHub API now reports `protected: true` (unauthenticated `branches/master`, 22:4x). I could not read the rules, so I do not know who can bypass them or when protection was switched on. `076a50b` (the claim commit, 21:53:45) was pushed straight to master by the laptop identity, so protection was not on then.
- **PR as the reviewed boundary.** Work leaves the laptop only as branches and PRs; the owner merges.
- **Low volume, one worker, one task.** Q-001 only.
- **Latency tolerance.** 10-minute status, 20-minute watcher.
- **The owner as the starter.** The owner pastes the goal and the laptop is on.

What breaks it:

| Risk | Mechanism | Evidence / status |
|---|---|---|
| Command channel | Anyone who can land a commit on master queues work for the laptop. The owner accepted this (AGENTS.md §6, 22:14, relayed by gork, UNVERIFIED as to the owner's words). | DE-15, L-0026. With master protected, the residual risk is a merged malicious PR or a compromised owner token. |
| Playbook contradicts itself | P0 says "NOT safe until ... the bus kept off public unprotected branches". `antigravity/status` is public and unprotected (`protected: false`). The waiver names only the signed-items bullet. | Playbook P0 vs API. Probably intended to cover only the inbound side. The text does not say so. |
| Spoofed or false status | The laptop's commits are unsigned and share one author string; a status string is free text. | Confirmed: the 22:37:14 DONE line is false as written (section 0). OQ-18. |
| Stale pasted instructions | The pasted goal never changes; only files re-read from `origin/master` do. R2-R7 reach a running session only if it re-reads AGENTS.md §6. | Inference from the DONE line wording. |
| Stale-state races | Branches cut from an old master collide with the single linear ledger (id and hash chain). | PR #14's duplicate L-0025. |
| Unbounded exec | Anything the allowlist does not bound by path and hash. The owner's allowlist is still named actions, not enforced code. | Rounds 4-5. |
| Privacy | Public STATUS and measurements carry machine details. R6 forbids vault paths and secrets, nothing checks. | STATUS 22:11:25 "1223 files untouched"; run1.txt has CPU, RAM, OS build. Low sensitivity; the channel is public. |
| Cost and cadence | One status commit about every 5 min; 9 commits to `antigravity/status` in 44 min. Polling faster costs credits (playbook "Don'ts"). | `git log origin/antigravity/status`. |
| Single point of failure | Laptop sleep, cron or watcher outside the repo and uninspected. HALT only works if the agent reads it. | Playbook; R2 states "before every step", but the loop goal checks it at each loop start (round-3 note). |

Where else the pattern applies: any agent behind NAT with git but no API (another IDE agent, a home server, a CI job, a phone shortcut). It suits asynchronous, low-volume, reviewable work where the PR is the commit point. It does not suit low latency, secrets, binary data, high volume, or several writers appending to one hash-chained ledger.

## 4. Alternatives

Section 4 is kept as it was sent to the Red-team. Verdicts, with the evidence that changed it, are in section 5.

Each targets a different weak point of the current design: forged inbound tasks (A), prose-only enforcement (B), and the inbound channel itself (C). They are not exclusive; B pairs naturally with A.

### Alternative A: signed queue items (authenticate the inbound side instead of trusting the branch)

**How:** The owner installs an `allowed_signers` file on the laptop once, outside the repo. Each queue change is an SSH-signed commit or tag. Before each task the laptop runs `git verify-commit` on the latest commit touching `buildlog/QUEUE.md` on `origin/master` and refuses if it fails. Protection of `master` becomes defence in depth, not the only control.

**Trade-offs:**
- (+) It survives a compromised or unprotected repo, which is what R1 depends on. It also gives real attribution; today every laptop commit is an unsigned `Second Brain System <secondbrain@local>`. (Red-team: other commits are already signed by other keys, so a signature alone does not identify the owner; see section 5.)
- (+) It restores the "authenticated, owner-approved queue" item that P0 listed and the owner waived.
- (−) The signing key is an owner-only item (R5 list). Either the owner signs each item, which kills autonomy, or a delegate key sits on a cloud box, which creates a new target.
- (−) Revoking a key means editing a file on the laptop.
- (−) Signed does not mean safe: a signed bad brief still runs. It does not fix the unbounded-exec risk.
- (−) The "verify first" step is still an instruction to an LLM unless wrapped in code (see B).

**Cheap test (30 min, scratch repo in /tmp, no network):**
1. Generate 2 ed25519 keys (good, bad).
2. Create 10 queue commits signed by good, 10 by bad, 10 unsigned, and 5 good-signed commits each followed by an unsigned commit that edits `QUEUE.md`.
3. Run a verifier wrapper (`git -c gpg.ssh.allowedSignersFile=... verify-commit` on the last `QUEUE.md`-touching commit).
- PASS: 10/10 good accepted; 25/25 others refused, including the 5 "good then unsigned edit" cases; wrapper is under 30 lines.
- KILL: any forged item accepted, OR `ssh-keygen -Y verify` / `git verify-commit` with SSH signatures does not work on the laptop's Windows git (run on the laptop; I could not check).

### Alternative B: split author from executor, with a mechanical runner (take the LLM out of the trust path)

**How:** Queue items become structured one-liners naming an allowlisted action (`Q-002 | benchmark-local`), not free-text briefs. A small committed `tools/queue_runner.py` (merged, sha256 pinned by the owner once) does R2-R5 in code: `git fetch origin master`; HALT check on tree and `origin/master`; parse the allowlist from `origin/master`; refuse anything not listed (default deny, so no owner-only keyword list is needed and the repo's rule R5 against item-specific rules is not touched); run the allowlisted script in a detached `origin/master` worktree; write the STATUS line from the real exit code plus the artifact sha256. The LLM agent only writes code and opens PRs; it never executes unmerged code.

**Trade-offs:**
- (+) Turns "ENFORCEMENT IS UNVERIFIED" into tested code.
- (+) Status lines become machine-true, which answers OQ-18 directly (the 22:37:14 false DONE could not be produced).
- (+) The unbounded-exec risk (rounds 4-5) is closed by construction.
- (−) Q-001 as run would be impossible. The agent wrote `measure_laptop.py` and ran it in the same task. Under B, writing means a PR, the owner merges, and only then does it run: one extra owner merge per new script.
- (−) It adds a new security-critical script to review and maintain.
- (−) It is only as good as the one-time pin.
- (−) It does not authenticate who wrote the queue (pair with A).

**Cheap test (half a day, no laptop, no Ollama, stdlib `unittest` as in the repo):** temp git repo as a fake `origin`, mocked subprocess. Fixtures:
- HALT in tree only; HALT only on `origin/master`.
- Task not on the allowlist.
- Extra args on an allowed action.
- `QUEUE.md` edited locally but not on `origin`.
- Allowlisted script differs between branch and `origin/master`.
- Pinned hash mismatch.
- A positive control for each allowed action.
- PASS: every negative fixture exits non-zero, writes BLOCKED or HALTED, and spawns 0 subprocesses; every positive control runs exactly its allowlisted command. Mutation check: delete each guard in turn and at least one fixture must fail.
- KILL: a guard that cannot be tested without the real laptop or Ollama; or the runner exceeds about 200 lines; or the owner will not do a merge per new script (cost the Q-001 equivalent: count the extra merges).

### Alternative C: outbound-only, no inbound queue (owner-pasted batch brief)

**How:** Drop polling of `QUEUE.md` and the 20-minute watcher as the task source. The owner pastes one self-contained brief per session (a fixed task list plus a hash printed in chat). Antigravity pushes only to `antigravity/*` and opens PRs; STATUS is optional progress output. The repo carries outputs only. The remaining inbound text is `AGENTS.md`; paste its rules too, so nothing instructional is fetched from the repo mid-session. HALT is the owner closing the window.

**Trade-offs:**
- (+) It removes the command-channel risk and R1-R4 entirely, plus the stale-paste problem (the paste is the whole truth), plus the polling cost.
- (+) It is the smallest design that still gives a reviewed PR flow.
- (−) It gives up the point of the playbook: gork cannot add work while the owner is away. It is semi-autonomous, not autonomous.
- (−) Visibility between pushes depends on the agent pushing, with no enforcement.
- (−) Owner effort scales with the number of batches.

**Cheap test (one evening, needs the laptop and owner):** redo Q-001 as a batch brief with the same done-checklist (`buildlog/ANTIGRAVITY-GOAL-STEP3.md`), with polling disabled.
- PASS: complete in 1 paste; every step visible as a pushed commit within 10 min (the current cadence); a second reader can match each push to an artifact (OQ-18 method); total time within 2x of the loop's 44 min (21:53 to 22:37).
- KILL: 2 or more owner interventions, or any visibility gap over 10 min, or the brief cannot be made self-contained (needs a mid-task decision).

## 5. Red-team verdicts / try next

Source: `/workspace/redteam-scratch/redteam-pr13-agent-without-connector.md`, sha256 `f264540187a34a1121793b62f092c888c95c1ed44f32e823aef8a2c51a56ec74` (checked on this box at 22:53 NZDT; matches the expected value). Box-only test run by the Red-team; the report is not in git. The B scaffold and A harness are Red-team scratch under `/workspace/redteam-scratch/`, not repo code. I did not re-run any of it.

| Alt | Verdict | Key evidence (all from the report) |
|---|---|---|
| A: signed queue items | **KILLED** | The 11-line wrapper accepted 10/10 good commits but refused only 17/25 forgeries. Accepted: 3 "signed QUEUE, then unsigned edit to the script it runs", an unsigned merge bringing an unsigned script, 2 signer-email mismatches, a backdated retired key (`valid-before` is checked against the commit's own date, which the attacker sets), a `git replace` swap. A repo-local `gpg.ssh.program` that prints "Good" was also accepted (extra fixture). A 16-line hardened wrapper still accepts 3/25 (the backdated key; a signed tip that vouches for an earlier unsigned QUEUE edit; a `git replace` of a signed tip, where the verifier and a plain `git show` read different content). It would also refuse every GitHub web-UI merge: the latest `QUEUE.md` commit on master, `05b889c`, is signed with GitHub's key, not the owner's. Windows git: NOT MEASURED. |
| B: mechanical runner | **SURVIVES WITH CHANGES** | Red-team scaffold: 103-line runner, 116 lines of tests. 29/29 tests pass; all 23 negative fixtures spawn 0 action processes (git plumbing still runs); the mutation check fails at least one test for each of the 11 deleted guards. But a pusher who rewrites the script and its allowlist hash together gets it executed (TrustBoundary fixture, 1 spawn). `python -I` still runs `.pth` files (real demo in a temp venv; `-I -S` did not). The runner's pin runs as the same OS user as Antigravity, which has a shell (DE-05). B is the sanctioned path, not containment. |
| C: outbound-only | **SURVIVES WITH CHANGES, untested** | "Push only to `antigravity/*`" is unenforced. A fine-grained PAT is scoped to a repo, not a branch; ruleset bypass depends on the actor's role (from GitHub docs and one third-party write-up, not tested). The laptop identity has already committed straight to master (`076a50b`). Q-001's STATUS log already had a 10m11s gap (22:21:50 to 22:32:01 NZDT), 11 seconds over C's 10-minute KILL line, under the polling loop. None of C's PASS/KILL criteria was run; they need the owner, the laptop and one evening. |

Confirmed by the Red-team, so they stand in sections 0 and 3: the 22:37:14 DONE line is false (nothing says Q-001 DONE; `git log --all -S'Q-001 DONE'` hits only two status commits), and only 5 of 7 rounds have review files (the files are on the box only, not in git; `git diff origin/pr13 origin/master` is empty, so master equals the unreviewed `1283df5`). One correction applied: "all commits are unsigned" held only for the laptop's commits, now fixed in sections 1 and 3.

What this changes in my own text: Alt A's "real attribution" benefit is weaker than I wrote, because other signers (Cursor, GitHub) already sign commits. My A test pass criterion ("25/25 refused with a wrapper under 30 lines") was met by neither wrapper; the criterion did its job.

### Try next (in order)

1. **B, with the Red-team's required changes.**
   - Make the allowlist machine-readable. `loop-allowlist.txt` is prose and cannot be parsed into exact argv.
   - Add `.pth` and environment guards. `-I` alone is not enough.
   - Re-check HALT during long runs. The scaffold checks once per task; R2 says every step.
   - Hold the runner and its pin where the agent cannot write: a separate OS user (DE-05: same-user pinning is a known dead end).
   - Pair with a hardened A (owner-signed tip), or accept that any push-capable identity is a command channel.
   - Accept the cost of one owner merge per new script (Q-001 as run would not have been possible).
   - Give STATUS lines a cited commit sha that a checker resolves, so a false DONE cannot pass (Red-team's fix for the OQ-18 traceability gap).
   - Treat the scaffold as a spec and fixture source, not mergeable code.
2. **C, once a machine account and ruleset exist.** Needs a separate non-admin machine account (or GitHub App) with write access, plus a ruleset on all refs excluding `antigravity/**` with no bypass for that actor, plus master's PR requirement, with `workflow` scope withheld. These are owner steps (branch protection is on the owner-only list). First test, from the laptop: `git push origin HEAD:master` (expect GH013), `HEAD:antigravity/x` (expect OK), `HEAD:other` (expect GH013), checking `git ls-remote` after each. Only then run the Q-001 batch test from section 4.
3. **A: recorded as killed.** Its hardened form may be considered only as an add-on to B (owner-signed tip, verified in the runner, with the 3 residual acceptances and the GitHub-UI-merge refusal either fixed or accepted by the owner). If ever retried, revoke by deleting the key line or `gpg.ssh.revocationFile`, never `valid-before`. Not a standalone fix.

## Not done

- No ledger entry: a docs analysis adds no measurement, and a new L-id on this branch would collide with PR #14's L-0025 for the same reason shown in section 0.
- Not checked: the watcher routine, the owner's real words on the risk acceptance, master's protection rules, who can bypass them, whether R2-R7 are followed in the live Antigravity session, and any of the three alternative tests (all NOT MEASURED; the laptop owner or a scratch box can run them).
- No GitHub writes: nothing pushed, no PR opened, nobody messaged.
