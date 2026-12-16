# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261216-surfacing-date-baseline
- Author bot: Brain Surfacing Specialist
- Area: memory
- Status: revised to the Overseer gate ruling of 16 Dec 2026 (ruling sha256 49e20043fca69318f88a1a7806563ccb35f9bddeee2b679b51a40c39affa2405). Draft commit 07b35372a8f6497123cff85612e834927e8dc602, card sha256 3ed3e158cde1e97712f78f1147fad579892626401615956ee3eb0a53ad12bef3. This is a gate ruling, not a PR verdict, and it adds no ledger entry.
- Prior attempts checked: on origin/master `6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0`, `python3 buildlog/tools/buildlog.py check` -> `93 entries, 0 problems`. `search surfacing`, `search nudge`, `search proactive`, `search reminder`, `search upcoming` -> no entries. `search contradiction` -> L-0017, L-0020, L-0021. `search stale` matched unrelated rows, none about a stale fact. Dead-ends checked: DE-01, DE-03, DE-07, DE-08, DE-10, DE-14, DE-17, DE-18, DE-21, DE-22, DE-23. PLAN.md has no surfacing step. No surfacing baseline is in the ledger.

## 1. Hypothesis (one sentence)
If we add a read-only local scan of a marked vault COPY that, for one fixed as-of date, lists notes containing an explicit ISO date (`YYYY-MM-DD`) on or after that date, and shows at most 5 of them, soonest date first and then note path, each as a byte-equal span plus the source note, then the baseline counts can be recorded from a generated family. Baseline: NOT MEASURED. This card does not claim the nudges are useful.

## 2. Gates (fixed now; cannot be changed after code starts)
Copied lines that apply, from the Overseer ruling:
- PLAN.md section 2: "Measure first. No step starts until its baseline number is in the ledger."
- PLAN.md Step 6: "memory never calls online models."
- PLAN.md Step 7: `memory_verified_set == 0`, only as: this scan emits no `verified` label. R1 still applies.
- PLAN.md Step 7: "Supersession is a *proposal* to you, using your answers to OQ-1, OQ-2 and OQ-4."

Quoted context, does not apply to this card (not waived for Step 6 itself):
- PLAN.md Step 6: "first measure the baseline recall@5 and @10 on the owner "find the note" set over the vault COPY."
- PLAN.md Step 6 exit: "recall@5 improves over the ledger baseline beyond the noise for that n (state the n)" and "laptop read p95 ≤ 400 ms".

Proposed gates for this card, because PLAN.md has no surfacing step. In force only with no Red-team STOP, and recorded via buildlog.py add:
- S1: every shown nudge is a byte-equal span of its source note, and names that note. Span or source misses == 0.
- S2: at most 5 nudges shown for one as-of date. A sixth qualifying date is not shown.
- S3: only explicit YYYY-MM-DD dates on or after the fixed --as-of date are picked. Notes with no ISO date, and dates before --as-of, are not shown. Order is soonest date first, then note path, with no shuffle.
- S4: the scan is read-only. Every note's bytes and the file list are identical before and after, and no shown-nudge log is written (OQ-6 off).
- S5: the vault copy must be refused when it is the live vault, including through a symlink, or when it lacks the copy marker (DE-17, DE-18). No vault path goes in the repo.
- S6: a generated family test (PP-04) with a recorded seed, including every must-not-fire neighbour the card lists, asserts its counts and fails the run on any miss (DE-14). It is a rule check, not an owner held-out gate.
- S7: no regression on the frozen reasoning suites: 0 HARD in both SymPy modes, and the recall count.
- No model call, no keyword list.

The cap of 5 is this card's proposed cap. It is borrowed from OQ-1, whose default of 5/day is about supersession proposals. It is not an owner decision about nudges.
Other constraints: nothing is auto-edited; fully local (no cloud, no external APIs, no notifications through online services); vault COPY only (R2); sealed owner data is not read (H6).
Out of this card: related-note surfacing, stale facts, and contradictions. L-0020: never use the 3B model as a contradiction judge. L-0021: cosine may find candidates, never drop or merge facts. OQ-2 default: always ask.

- Measure: NOT MEASURED. No surfacing script exists on this master. Proposed command, not run (DE-23): `python3 scripts/surface_dates.py --vault-copy <VAULT_COPY> --as-of <YYYY-MM-DD>`. Dataset hash: NOT MEASURED, because the generated family does not exist yet. Do not use owner notes or sealed data.
- Sample-size note: 0 errors on n items only shows the error rate is below about 3/n (95%). n is not known until the generated family exists. The baseline counts and usefulness on the owner's notes stay NOT MEASURED. A pass on the generated family is not evidence the owner would want the nudge (OQ-9, DE-10, H6).

## 3. Smallest change that tests it
Builder only, after this revised card is committed alone, before any code, in the PR that carries it: one read-only script `scripts/surface_dates.py` and a generated family with a recorded seed and must-not-fire neighbours (a note with no ISO date, a date before the as-of date, a sixth qualifying date that must not be shown, an undated note). Aim under 300 changed lines. No keyword lists, no corpus strings, no model call, no write to any note, no log of what was shown, no online notification. Each nudge is a byte-equal span (PP-03) and names its source note. Claims stay UNVERIFIED.

## 4. How it could fool us
- Counting a date the scan invented, or a paraphrased span, as a cited nudge.
- Reading the live vault, or a sealed set, and calling that the baseline.
- Writing a shown-nudge log while OQ-6 is OFF, or shuffling the order.
- Showing more than 5 for one as-of date, or editing a note.
- Treating a generated family as proof the owner would want the nudge.
- Using hermes3:3b to decide that two notes contradict (L-0020).
- Treating Step 6 recall@5 or the 400 ms read gate as a gate for this card.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.

## do_not_retry_unless
Retry this date-baseline idea only if a later card keeps the scan read-only on a marked vault COPY, keeps this card's proposed cap of 5 for one as-of date, cites a source note on every nudge, writes no shown-nudge log while OQ-6 is OFF, and does not use the 3B model as a judge. Do not retry it as a contradiction judge or as an automatic edit.
