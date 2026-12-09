# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-record-verdicts-9-10-11
- Author bot: Cloud Agent (cursor/record-verdicts-9-10-11-660b), drafting for the Ledger Keeper
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search ab0e650b` / `search f51d45a` / `search 03a7d4c6` / `search "PR #11"` on master `e2a0de64` (74 entries, 0 problems): no entry records the Overseer WORKED verdicts for #9, #10 or #11. Related rows: L-0007 (engine 80d3172 on the #10 harness at fb57089), L-0008 and L-0024 (sandbox, PR #11 fix awaiting review), L-0012 (same-user harness is cheatable). Dead-ends checked: DE-05, DE-10. Precedent for recording an Overseer verdict: L-0042, L-0051 (one entry per PR, author "Brain Ledger Keeper (records the Brain Overseer's verdict)", WORKED + REPRODUCED).

## 1. Hypothesis (one sentence)
If we draft one ledger entry per Overseer verdict (PR #11, #9, #10) with exact verdict-sha vs merged-head-sha facts, and replace PLAN.md's out-of-date "Nothing from PR #8, #9 or #10 is merged yet" sentence, then the ledger can later record these verdicts without forking the chain and PLAN.md stops contradicting git.

## 2. Sources and limits
- The three verdicts were relayed by the owner from gork's off-repo Overseer review notes. They are not in the repo and this author has not seen them. This card does not re-run any Overseer command and does not change any verdict.
  - PR #11 head `ab0e650b21edf1c674a9bc5b70e85d11cc7fe5a8`: WORKED (2 Dec 2026, 8:57 PM NZDT).
  - PR #9 head `f51d45a`: WORKED, same date. Caveat: the fb57089 harness numbers are valid only for a non-adversarial engine (L-0012 risk).
  - PR #10 head `03a7d4c6`: WORKED.
- `buildlog.py` rejects WORKED unless `claim_status` is REPRODUCED and `measured.command` is a real command. Following L-0042/L-0051, REPRODUCED here rests on the Overseer's own re-run as relayed, not on anything this author re-ran. Each draft says so.

## 3. Sha facts (from `gh pr view N --json headRefOid,mergeCommit,commits` and git on 9 Dec 2026)
- **#11:** verdict sha = merged head `ab0e650b`. Squash commit `5efb2049` (merged 08:32:35Z = 9:32 PM NZDT 2 Dec) has the same tree (`dcf45c18`). Match.
- **#9:** verdict `f51d45ae` != merged head `3d11c555` (merge commit `dc06eb06`, merged 14:56:40Z = 3:56 AM NZDT **3 Dec**). `f51d45a` is an ancestor of `3d11c555`. Between them (`git diff --stat f51d45a 3d11c555`: 316 files, +22149/-38): the #10 squash `2fdec1f1` (285 files), the #22 merge `17373287` (ci.yml +15), the #26 merge `22b5fac6` (5 files), and a master merge-up `3d11c555` (34 files: AGENTS.md, tools/measure_laptop.py, scripts/measure_laptop_guard_tests.py, system_safety_tests.py, test_all.py, 29 buildlog files). `scripts/reason_engine.py` and `scripts/symbolic_sandbox.py` are unchanged between the two.
- **#10:** verdict `03a7d4c6` != merged head `ea4f2628`. `ea4f2628` is the direct child of `03a7d4c6` (one commit, "ci: fetch full history for the hard-gates checkout", `.github/workflows/ci.yml` +5). Base was `cursor/reason-core-2e0f`, not master; squash `2fdec1f1` (parent `f51d45a`, merged 10:29:05Z = 11:29 PM NZDT 2 Dec) has the same tree as `ea4f2628` and reached master through #9.
- These are recorded as facts only. Later commits may be merge-ups or re-reviews not visible in the repo.

## 4. Smallest change
- Commit 1: this card. Commit 2: `buildlog/ledger/drafts/verdict-pr11-ab0e650b.json`, `verdict-pr9-f51d45a.json`, `verdict-pr10-03a7d4c6.json`, a drafts note, and one sentence in `buildlog/PLAN.md` §1. No `entries.jsonl`/`LEDGER.md` edit, no QUEUE, allowlist, gate, harness or sealed edits.
- Intended ids L-0081 (#11), L-0082 (#9), L-0083 (#10). They go last because open PRs #92 (L-0075), #91 (L-0076), #94 (L-0077) and #97/#98/#99 (L-0078..L-0080 after renumbering) are already queued on the same chain; `buildlog.py add` assigns the id at append time, so the drafts carry no id/prev_hash/hash.
- PLAN.md: replace only "**Nothing from PR #8, #9 or #10 is merged yet.**" with an accurate sentence (#11, #10 merged 2 Dec NZDT, #9 at 3:56 AM NZDT 3 Dec; Overseer WORKED verdicts recorded off-repo; #9's caveat; #8 still open and conflicting).

## 5. Gates
- `python3 buildlog/tools/buildlog.py check` = 74 entries, 0 problems on this branch (drafts are not read by `check`).
- Each draft passes `buildlog.py add` validation in a throwaway worktree of origin/master (then discarded).
- `git diff --stat origin/master` touches only this card, the drafts folder and PLAN.md (one line).

## 6. How it could fool us
Writing WORKED + REPRODUCED could read as this author having reproduced the reviews; each draft names the source and says it was not re-run. Calling #9 or #10 "merged at the verdict sha" would hide the sha gap; the drafts state it.

## 7. Kill condition
After 2 fix rounds that still fail a gate, stop and log FAILED. Do not invent or alter verdicts.
