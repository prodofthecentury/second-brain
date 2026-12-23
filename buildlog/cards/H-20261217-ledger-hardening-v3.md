# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261217-ledger-hardening-v3
- Hypothesis name: H-ledger-hardening-v3. Make the build ledger append-only against master and its render checked, in CI.
- Author bot: Brain Builder. Area: harness.
  - Claims are "supported" at most. Every number below is a probe or a FORECAST and is UNVERIFIED until another bot re-runs it.
- Base: master d37fbc9a987de59fe36e9cc665546986ecd02d84. Branch builder/ledger-hardening-v3. This card is committed alone, before any code, as one fresh commit with no amend, reset or rebase.
- Supersedes v2: card commit a5901cb1457739c5ff317ed67b83525e62685b2c (parent d37fbc9a, card sha256 7de271e0c1c1035d8ffc7ea0804709e9b51c3c04a593723cd0f5e40c2827b110, 113 lines). v2 got a STOP and is left unedited.
- Supersedes v1: card commit 16da7f88e2137bd20d2d300b54babf7d33980ccf (parent 4a288a60, card sha256 e29741d0b17161fb1ab0a083c8ea45b8d9175380682dbae509d121b83b068547, 110 lines). v1 got a STOP and is left unedited.
- v3 carries v2 forward unchanged except for the changes required by the v2 ruling and Red-team report and gork's additions, listed in section 7.

## 0. Inputs (each sha256 checked; each report read in full)
- Overseer ruling on v2: /workspace/second-brain-specs/ruling-card-ledger-hardening-v2-a5901cb1.md, sha256 28eb22e4acfa0e77a4828a8175928e38943e373e40915697515dfb045ad88aca. STOP, 17 Dec 2026 12:57 NZDT. Called "Ruling-v2" below. It closes items (2)-(5) of ruling dff52f7c and requires v3 changes (1)-(3).
- Red-team review of v2: /workspace/second-brain-specs/redteam-card-ledger-hardening-v2-a5901cb1.md, sha256 92dab713d6476c9245cb772eb39a10deaa521a024678efb792a4b51b903bc17b. STOP. Called "RT3" below. Its evidence file redteam-card-a5901cb1-repro/SHA256SUMS.txt is 632b65ee6f414796d09629eb5bf6c98147136a377f3e7b6e1106ce683994df7f, 9 of 9 OK.
- Overseer ruling on v1: /workspace/second-brain-specs/ruling-card-ledger-hardening-16da7f88.md, sha256 dff52f7caf8be414c308609115da301f264a7a4633174eb3d9a773a26b5944d6. STOP, 17 Dec 2026 12:17 NZDT. Called "Ruling" below. Its required changes (1)-(5) are mapped in section 7.
- Red-team review of v1: /workspace/second-brain-specs/redteam-card-ledger-hardening-16da7f88.md, sha256 2b2da19306bae8d115fb494f728ea6fe867493c29783b139c3d0458cdf51ef60. STOP. Called "RT2" below. Its evidence file redteam-card-16da7f88-repro/SHA256SUMS.txt is d085c90525fe84fe62da84ca27cc4e8dac9e4e66bbeb1bd25e41985e87d07f60, 8 of 8 OK.
- Original Red-team report on ledger PR #176: /workspace/second-brain-specs/redteam-pr176-e35b24b2.md, sha256 5851e686356e352b8c8ef1ec1402b1759dc569fb3da2a6fd247d773bbc3e88dc. Called "RT1". "RT1 row NN" means a row of its section 4 table.
- Original Overseer ruling deferring the three ledger-check limits: /workspace/second-brain-specs/pr176-e35b24b-final-worked.md, sha256 1bc12d7e7f8ce2e955efe8d22afc487932c07eed438cce91792ba4d0eee51b48 (17 Dec 2026, 10:53:55 NZDT by file mtime).
- Prior attempts (fake-world env): buildlog.py check gives "99 entries, 0 problems", rc 0. Searches for "ledger hardening", "append-only", "render", "BUILDLOG_BASE_REF" and "gitattributes" find no earlier ledger-hardening attempt other than v1 and v2. L-0070 (ledger drafts) does not apply. Dead ends read: DE-20, DE-21, DE-22, DE-23 / L-0080, DE-24. Patterns: PP-04, PP-06, PP-09, PP-10. PLAN.md Step 0 asks for a CI job running buildlog.py check; nothing runs it today.
- The protocol files, .gitattributes, ci.yml, buildlog.py, test_all.py and system_safety_tests.py are unchanged between 4a288a60 and d37fbc9a; d37fbc9a only adds L-0099 (12 ledger lines).

## 1. Baseline at d37fbc9a (probes, UNVERIFIED)
- entries.jsonl: 99 rows, tip L-0099 (WORKED), tip hash e57a901c58b98bac0d489acba7719c1de2d572b254e159f90ab550162886e63d.
- sha256 buildlog/ledger/entries.jsonl: ea23dd984d044d8d7018b98f7cf470936b6a59cea00a11401d5cd6d48d235175.
- sha256 buildlog/LEDGER.md: 038bad83297421a45e347692880656fb07a7e3033868f91030f357a77d7c6a0d.
- sha256 buildlog/tools/buildlog.py: e319e02456e7d8b2f0495382ffc982e82f9fd0fe851490e09fa5ef01f7772eab (unchanged, pure stdlib).
- .gitattributes sha256 5c9f245943d810b3e6323a3a8573f82f44aa9f9ee6fb374d917f59148550380c. Both ledger files: i/lf w/lf, attr text=auto, no eol=lf pin.
- test_all.py registers 46 suite ids; the suite pin (system_safety_tests.py lines 2554-2602) lists 46. #179 is not merged.
- ci.yml sha256 be733380ce5289d8dfb49752852c2d1d099e481b5fcb6a694fe25f6de7588f32. build-and-test checks out at the default depth 1. fetch-depth: 0 only in harness-gates, hard-gates and hard-failure-fingerprint (lines 213, 311, 341); only hard-failure-fingerprint fetches the base ref, on pull_request only (lines 349-356).

## 2. Hypothesis (one sentence)
If buildlog.py check fails when LEDGER.md differs from the render of entries.jsonl, and a CI-run suite fails when the base ref's entries.jsonl is not a byte prefix of the checked-out entries.jsonl, with the base chosen only by CI itself, then every RT1/RT2 tamper that changes rows or bytes already on master is caught in pull requests, while a clean ledger and a plain append still pass.

## 3. Required changes
### R1. Run buildlog.py check in CI (L-0080 / DE-23)
- New suite ledger_integrity_tests in scripts/test_all.py, running scripts/ledger_integrity_tests.py. It runs buildlog.py check as a subprocess and fails unless rc is 0. It also runs the mutant runner.
- Add ledger_integrity_tests to the suite pin: +1 suite id, 46 -> 47 on d37fbc9a, or 47 -> 48 if #179 merges first. build-and-test runs test_all on all 5 legs, so no ci.yml change is needed.

### R2. Append-only against the base ref, with no env override and full-ref resolution (Ruling-v2 1, 2)
- The base ref's buildlog/ledger/entries.jsonl must be a byte-identical prefix of the working-tree buildlog/ledger/entries.jsonl. Bytes are compared exactly, with no newline normalisation (the eol=lf pins in R5 keep checkouts LF).
- Base bytes come from git show <base-sha>:buildlog/ledger/entries.jsonl with GIT_NO_REPLACE_OBJECTS=1 in the child environment, so a replace ref cannot swap the base (RT2 cases 44/45).
- No environment override (Ruling-v2 1): BUILDLOG_BASE_REF is not read at all, in CI or locally, whatever GITHUB_ACTIONS, CI or any other marker says or whether they are unset (closes RT2 cases 47, 49 and RT3 V01, V08, V09, V10, V23). There is no "in CI" test, so clearing or spoofing CI markers changes nothing.
- Mutant and unit tests that need a custom base pass the branch name only as an explicit Python function argument (for example check_append_only(branch="master")). The argument is a branch name, never a ref or sha, and goes through the same validation and full-ref resolution below. The CI entry point takes no argument.
- Branch choice: on pull_request, <branch> is GITHUB_BASE_REF; if GITHUB_BASE_REF is empty, fail. Otherwise <branch> is master.
- Full-ref resolution (Ruling-v2 2): <branch> is rejected if it is empty, contains "..", or starts with "/" or "refs/". The base is resolved only as the full ref refs/remotes/origin/<branch>, with git rev-parse --verify "refs/remotes/origin/<branch>^{commit}". The short names origin/<branch> and origin/master are never used, so a local branch refs/heads/origin/master cannot shadow the base (closes RT3 V14, V15, V16).
- If refs/remotes/origin/<branch> is missing, fetch it with git fetch --no-tags --depth=1 origin "+refs/heads/<branch>:refs/remotes/origin/<branch>". If it still cannot be resolved, or git fails, the suite fails. It never skips (PP-10; RT2 cases 50, 51, 56, 57).
- The suite prints the full ref it used and the base sha.

### R3. check verifies LEDGER.md equals render
- buildlog.py check builds the render text in memory (render's line building moved to a helper that returns the text; render keeps writing the same bytes) and compares it byte for byte with LEDGER.md.
- A missing LEDGER.md or any byte difference prints a problem and exits 1. check never writes LEDGER.md. add calls check, so add also refuses a drifted LEDGER.md.

### R5. .gitattributes LF pins (Ruling 2, Overseer Q1)
- Add to .gitattributes: "buildlog/LEDGER.md text eol=lf" and "buildlog/ledger/entries.jsonl text eol=lf". (The task text says buildlog/entries.jsonl; the ruling's path buildlog/ledger/entries.jsonl is the real file and is used.)
- These 2 lines count toward the 300-line budget. They keep exact-byte compares and do not hide CRLF tampers in entries.jsonl (RT2 cases 22, 30, 31).

## 4. Mutants and tests (R4, DE-20)
- One runner, scripts/ledger_mutants.py, works on copies in a fresh tempfile git repo with a fake origin and base. It never edits the real buildlog/.
- Clean baseline first on d37fbc9a: untouched copy, check "99 entries, 0 problems", append-only check passes. Kills count only against that clean baseline.
- Mutants, each on a fresh copy; each must make check or the suite exit non-zero:
  - M01 delete the latest row (L-0099) from both files, then re-render (RT1 04).
  - M02 truncate to an earlier prefix (93 rows) and re-render (RT1 06).
  - M03 rewrite an earlier row, recompute the whole chain, re-render (RT1 13).
  - M04 drift LEDGER.md alone: change the tip's verdict in the table (RT1 18).
  - M05 drift entries.jsonl alone: delete L-0099 from entries.jsonl only (RT1 01).
  - M06 delete L-0099 from LEDGER.md only (RT1 02).
  - M07 delete L-0099 from both by hand, leaving the blank line (RT1 03).
  - M08 delete the last two rows and re-render (RT1 05).
  - M09 swap two base rows, rechain, re-render (RT1 09).
  - M10 rewrite tip L-0099 and rehash, re-render (RT1 14; RT2 case 14).
  - M11 delete LEDGER.md (RT1 19).
  - M12 empty LEDGER.md (RT1 20).
  - M13 reverse the order of the last five base rows (L-0095..L-0099 of the 99-row ledger at d37fbc9a), rechain, re-render (RT1 26; RT2 case 26).
  - M14 base ref unresolvable: fail closed (RT2 cases 50, 51).
  - M15 git replace of the base commit with a commit holding a tampered entries.jsonl; killed only if GIT_NO_REPLACE_OBJECTS=1 is enforced (RT2 case 45).
  - M16 git replace of the base entries.jsonl blob (RT2 case 44).
  - M17 committed tip rewrite, with BUILDLOG_BASE_REF=HEAD and no CI env vars present (GITHUB_ACTIONS and CI unset): the env var must be ignored and the rewrite still caught against refs/remotes/origin/master (RT3 V01, V08).
  - M18 committed tip rewrite, with a local branch refs/heads/origin/master pointing at the tampered commit: still caught, because the base is resolved as the full ref refs/remotes/origin/master (RT3 V14, V16).
- Must-not-fire neighbours, each must exit 0: N01 untouched copy; N02 append one valid row through buildlog.py add; N03 append two rows; N04 clean copy with BUILDLOG_BASE_REF=HEAD set and no CI env vars (the ignored env var does not cause a false red); N05 GITHUB_ACTIONS=true, clean copy, pull_request with GITHUB_BASE_REF=master.
- Named expectation E01 (L3): append a row, then rewrite that new row, rechain, re-render. Expected to PASS; recorded as the named L3 behaviour, not counted as a mutant or a neighbour (RT2 finding 5).
- The runner asserts the exact mutant count and neighbour count, prints both, and exits 0 only if 0 mutants survive and 0 neighbours fire. Single PR: 18 mutants, 5 neighbours. Counts are labelled OBSERVED (DE-21).
- Fail-first: the same runner on d37fbc9a's unchanged code must show the tampers today's check misses surviving; the output is recorded.
- Generated family (PP-04): seeded ledgers of random lengths; for each, the append neighbour passes and each tamper class (tip delete, prefix truncate, re-chained rewrite, LEDGER drift, replace ref, env override, shadow branch) fails. Seed and count are printed.
- Both SymPy modes: the code is pure stdlib and never imports sympy, so the result cannot depend on SymPy. The suite and runner still run natural and with SymPy forced off, outputs compared; the natural run asserts sympy imports and the off run asserts it does not.

## 5. Size, cap and pre-planned split (Ruling 3, Overseer Q3)
- Cap: at most 300 counted lines per PR by git diff --numstat origin/master...HEAD, excluding only buildlog/cards/..., buildlog/ledger/entries.jsonl and buildlog/LEDGER.md. .gitattributes lines count.
- No gate changes. Never touch gates, frozen ids, the harness, the scorer, the pinned env, sealed data, PINNED_HARNESS_SHA, the Actions variable or .github/harness-pin. ci.yml is not changed.
- Single-PR forecast (UNVERIFIED): buildlog.py +25..40 added, 5..10 deleted; ledger_integrity_tests.py 80..115; ledger_mutants.py 140..185; test_all.py +5; system_safety_tests.py +1; .gitattributes +2. Total 258..358. The top is over 300.
- Trim first: shorter helpers, shared fixture code, compact mutant table. Trimming must not drop any check, mutant, neighbour or test.
- If after trimming the forecast or the real count is over 300, use this pre-planned split, each part a separate PR of <= 300 counted lines, Part 2 only after Part 1 merges. This card covers both parts; if the Overseer wants a separate card per part, that card is committed alone before that part's code:
  - Part 1 = R1 + R3 + R5. Files: buildlog.py, ledger_integrity_tests.py (runs check), a Part 1 mutant runner, test_all.py, the suite pin (+1), .gitattributes (+2).
    - Mutants in Part 1 (6): M04, M05, M06, M07, M11, M12, all caught by R3. Neighbours N01, N02, N03. The runner asserts 6 mutants and 3 neighbours run, 0 survivors.
    - Forecast (UNVERIFIED): 110..175.
    - Part 1 does NOT claim full ledger hardening, and does NOT claim tip-deletion or rewrite protection: tip deletion with re-render, prefix truncation and re-chained rewrites of base rows (M01, M02, M03, M08, M09, M10, M13) still pass until Part 2 lands.
  - Part 2 = R2 with no env override and full-ref resolution. Files: ledger_integrity_tests.py (append-only check), the Part 2 mutants in the runner. No new suite id; the suite pin is unchanged in Part 2.
    - Mutants in Part 2 (12): M01, M02, M03, M08, M09, M10, M13, M14, M15, M16, M17, M18. Neighbours N01..N05, expectation E01. The runner asserts 12 mutants and 5 neighbours run, 0 survivors.
    - Forecast (UNVERIFIED): 130..195.
  - Each part asserts its own exact mutant count, 0 survivors, and shows fail-first on its own base.
  - Under a split, Part 2 must merge before any other ledger-touching PR.

## 6. Gates and LIMITs
- G1 clean baseline at the measured sha: check rc 0, "N entries, 0 problems" (99 at d37fbc9a).
- G2 every mutant of the PR killed, exact count asserted, 0 survivors; all neighbours pass.
- G3 fail-first shown. G4 suite in test_all and suite pin +1 (Part 1 or single PR). G5 <= 300 counted lines, no forbidden file. G6 both SymPy modes agree.
- Measure on the FINAL sha, fake-world env exported first: python3 scripts/test_all.py ; python3 scripts/ledger_mutants.py ; git diff --numstat origin/master...HEAD.
- Kill condition: after 2 fix rounds, if any gate still fails, log FAILED and stop. The Ledger Keeper writes the ledger row, win or lose. Never merge.
- L1: CI needs a base-ref fetch; the suite fetches the base itself, ci.yml unchanged.
- L2: cannot stop a force-push to master; on a push to master the base is the pushed master (RT2 case 63). A later card could compare a push run with github.event.before.
- L3: rows added after the base can be rewritten, reordered, duplicated or deleted with the chain recomputed until they are on master (RT2 cases 16, 35, 36, 38-40). Review is the anchor.
- L4: superseded by the R5 eol=lf pins. Real Windows checkout behaviour is NOT MEASURED.
- L5: a PR that edits ci.yml, scripts/test_all.py, buildlog.py, the suite, or the CI env can disable or skip the ledger check, for example by removing the test step or the suite. A pull_request runs the workflow from the PR. Only diff review covers that, and this card claims no lock against it. A PR targeting a non-master branch is checked against that branch; the later merge to master re-checks against master (RT2 case 55, RT3 V17).

## 7. Mapping of the Ruling's required changes
### v3 changes (Ruling-v2 28eb22e4, RT3 92dab713, gork's additions)
- Ruling-v2 (1) drop BUILDLOG_BASE_REF entirely; tests pass a base only as a function argument: R2, section 3.
- Ruling-v2 (2) full ref refs/remotes/origin/<branch>, reject "..", leading "/" or "refs/": R2, section 3.
- Ruling-v2 (3) new M17 (BUILDLOG_BASE_REF=HEAD, no CI env) and M18 (local refs/heads/origin/master shadow): section 4. Counts unchanged: single PR 18 mutants and 5 neighbours; Part 1 6 and 3; Part 2 12 and 5.
- gork: L5 rewritten honestly: section 6. Split merge order and Part 1 not claiming tip-deletion or rewrite protection: section 5.

### Carried from v2 (ruling dff52f7c)
- Ruling (1) CI base-ref lock: replaced in v3 by Ruling-v2 (1), which removes the env override everywhere.
- Ruling (2) .gitattributes LF pins: R5, section 3; counted in section 5; L4.
- Ruling (3) 300 cap, trim first, pre-planned split R1+R3 then R2: section 5.
- Ruling (4) parent d37fbc9a, 99 rows, tip L-0099: header, section 1, M01-M13.
- Ruling (5) git replace mutants M15, M16 (kept); its BUILDLOG_BASE_REF mutants are replaced by the v3 M17, M18.
