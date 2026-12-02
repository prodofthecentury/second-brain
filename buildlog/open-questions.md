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

## Resolved
| id | Question | Answer |
|---|---|---|
| OQ-20 | Does CI go green under the second pin move (ea4f2628 to 665229f, the PR #26 path)? | Yes, with the pin value unverified: run 46870968716 attempt 2 on 08badffc concluded success, 10 of 10 jobs (API-verified). gork reports no rollback was needed. See L-0049, L-0051 and OQ-21. |
