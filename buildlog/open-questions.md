# Open questions (what we don't know yet, and how we'd find out)

## Waiting on the owner (from the Overseer's memory-spec ruling, 2 Dec 2026; see reasoning-advanced-v1-review.md)
| id | Question | Default until answered |
|---|---|---|
| OQ-1 (Q2) | Supersession proposals: cap of 5 per day, or per week? | 5/day |
| OQ-2 (Q3) | Automatic supersession of clearly dated facts after 300+ clean cases, or always ask? | Always ask |
| OQ-3 (Q4) | Will you label ~100 random facts "want this findable: yes/no" (~15 min, one time)? | No labels, so no "what to remember" tuning |
| OQ-4 (Q5) | Is "as of when you wrote it" OK when a note has no date? | Yes, shown with that wording |
| OQ-5 (Q7) | Can web clips suggest edits to your notes, or only show as separate sources? | Separate sources only |
| OQ-6 (Q8) | Local-only logging of shown/cited facts, plus a 5% order-shuffle experiment? | Off |
| OQ-7 (Q6) | Laptop RAM (and CPU model)? This decides whether the embedder, cross-encoder and 3B model can stay loaded together. | Assume they can't |
| OQ-8 | Knowledge-pack subject list (GOR-8)? | No packs built |
| OQ-9 | Will you write the owner held-out sets (questions in your own words; see PLAN step 3)? Nothing can be called "world-leading" without them. | Gates stay "provisional". 2 Dec 2026: owner delegated these to bots (L-0029); holdout results now labelled bot-controlled holdout |

## Technical unknowns
| id | Question | How we'd find out |
|---|---|---|
| OQ-10 | Does the one-worker card loop actually cut reject rounds? | Count review rounds per merged PR in the ledger; target ≤ 2 |
| OQ-11 | Real laptop latency: tok/s, model load time, cross-encoder (box 19 ms; laptop estimate 60-200 ms) | PLAN step 2 measurement script |
| OQ-12 | Can a real parser into the typed IR lift recall above 132/160 with 0 hijacks? 156 is a FORECAST only. | Stage 1 v2 shadow run (PLAN step 5) |
| OQ-13 | Is the PR #11 fix enough to make the Windows sandbox fail closed? | Windows fault-injection test in CI, reproduced by the red-team |
| OQ-14 | Can harness isolation (bwrap/container) run on the Windows laptop, or is it CI-only? | Prototype in PLAN step 4; if CI-only, gates run in CI and the laptop only runs latency |
| OQ-15 | Which distiller families (underspecified dates, modals, cross-sentence conditionals, semicolons, gapping) can be fixed by rules, and which must route to review? | v2.5 run on a blind-3 set committed before the freeze |
| OQ-16 | Does identity-based dedupe (same text + same note + same position) fix the "Meeting moved to 3pm." over-merge? | Generated DUP family test |
| OQ-17 | What retrieval recall@k does the vault COPY actually get with the current embedder? This is the base for "finding what's needed". | Owner-written retrieval questions with known answer notes |
| OQ-18 | Does the Antigravity repo-bus loop produce real laptop work? An outcome counts only when a second reader matches STATUS lines to committed work artifacts. A CLAIMED line only proves a status line was written, not that work happened on the laptop: commits are unsigned, and the author is "Second Brain System <secondbrain@local>". See L-0025 (still INCONCLUSIVE) and playbooks/agent-without-connector.md. | A second reader matches STATUS lines on `antigravity/status` to the commits that are the work artifacts |
| OQ-19 | Are PRs #2–4 against `main` to be closed or retargeted to `master`? Reported by gork (L-0033, UNVERIFIED): `main` was locked at 23:32 NZDT and those PRs are now unmergeable. | Undecided; do not merge them to `main`. |
| OQ-21 | What does `PINNED_HARNESS_SHA` hold right now? gork reports 665229f720c7b09df0e25ff3a634fe3fd3411a50 (browser read at 01:25 NZDT, 3 Dec 2026, plus the Builder's CI log); the Actions variable is not readable through the public API (L-0049, UNVERIFIED). | A second reader with authenticated access reads the variable, or a CI log of a later run prints the pin |
| OQ-22 | How will ledger ids be renumbered when the reason-core branch merges into master? reason-core carries its own L-0026 (the PR #26 sealed-clone entry, hash 81b976c1) while master's L-0026 is the PR #13 round-1 review; PR #9 (base master, 25 entries) has the same issue. | The Ledger Keeper renumbers with `buildlog.py add` at merge time; do not edit either L-0026 |

## Ledger record limits (cleanup, 10 Dec 2026; none changes a verdict)
| id | Limit or residual | Fix or answer |
|---|---|---|
| OQ-23 | L-0078 to L-0083 and L-0085 to L-0090 checks trust git, curl and python3 on PATH and match lines by substring (declared in L-0081 to L-0083 and L-0085 to L-0089). | A second bot re-runs on its own box; later, pin tools or use a clean container |
| OQ-24 | L-0081 to L-0083 run `rm -rf "$D"` only on success, leaving temp repos after a failure; L-0077 step 1 removes a fixed /tmp path (L-0086). | `mktemp -d` plus `trap 'rm -rf "$D"' EXIT` |
| OQ-25 | Line cites one below the heading: L-0080 line 70 (L-0087), L-0081 85, L-0082 65, L-0083 10-18. Ambiguous, not wrong. | Cite the heading line from now on |
| OQ-26 | Replacement heads have moved since drafting: L-0079's #123 506de058 is dd6d743d (API, 01:05 NZDT 10 Dec); L-0080 to L-0083's #125 90f2783e 'at 00:03' is b7c4d252 (01:05). The 00:03 stamp is not shown false (next head's CI began 00:03:51). | Rows do not pin replacement heads; read the API |
| OQ-27 | #123 (dd6d743d) carries a provisional L-0081; #108 took L-0084, so this PR adds L-0085 to L-0090; #129, #113 and #97 also add L-0085 (riskgate-128-b25d57d3.md finding 1). L-0081 to L-0083 also say #126 'open' as of 00:03 (merged 00:09:26), true when stamped. | The later ledger PR renumbers at merge-up with `buildlog.py add` |
| OQ-28 | `check` misses deleted tip rows: dropping L-0082 and L-0083 still gives '81 entries, 0 problems' (riskgate-103-5c1ab57e.md finding 5, cited by L-0077). | Compare count and last hash with the Overseer's POST-MERGE line, or anchor the tip hash elsewhere |
| OQ-31 | #108's vault-copy family (WORKED, REPRODUCED in L-0090; limits in L-0089): 'SymPy-free' holds only for code the family runs; a lazy import in an uncalled function, a self-hiding import and blocker-detecting code are missed. The M5 fail-first proof needs SymPy installed and the mutant script needs a git worktree. | A whole-module import check, with a test that fails first. The round-1 measurement txt needs no refresh (Overseer, pr128-b25d57d-review.md Q2) |

## Resolved
| id | Question | Answer |
|---|---|---|
| OQ-20 | Does CI go green under the second pin move (ea4f2628 to 665229f, the PR #26 path)? | Yes, with the pin value unverified: run 46870968716 attempt 2 on 08badffc concluded success, 10 of 10 jobs (API-verified). gork reports no rollback was needed. See L-0049, L-0051 and OQ-21. |
| OQ-29 | Should `ledger/drafts/test-all-uv-on-path.json` stay after L-0077? | No. Deleted in PR #128 on Overseer ruling R1(b) (overseer-rulings-2026-12-10.md); verified-wrong-rootcause.json, recorded as L-0076, is deleted too, with its reason (ruling R3). Both are named in L-0086; the playbook is the live copy. |
| OQ-30 | Do L-0081 to L-0083 cite a pr126-775785f-review.md hash (1df6d0ee) that no file has? | No. It was briefly cb626132 (00:16 NZDT), then restored to 1df6d0ee at 00:30 with later notes in pr126-775785f-postmerge.md (pr127-6920702-review.md line 13); 1df6d0ee at 00:50 NZDT. |
