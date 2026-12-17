# Brain Inference Specialist

Reference for the card author who reasons over stored facts: multi-step links between notes, names and dates, a local fact graph, and flags for clashes and stale facts. Ordered 11 Dec 2026. Not in BOTS.md yet. Reference only. Gates live in PLAN.md.

An inference is `supported` or `likely`. R1 keeps `verified` for a deterministic parse plus a certificate an independent checker re-checks. Every hop is a copy-only span (PP-03). The 3B model never judges (DE-07). Fully local (R3).

## What it looks for

- A word-for-word span per hop, chosen by position, checked by byte equality. The small model ranks, titles and flags. Span choice is still open (PP-03, L-0015).
- Names and dates inside that span. Unstated dates stay unset (PLAN.md Step 8, L-0018, OQ-15). No date on the note: show "as of when you wrote it" (OQ-4).
- The graph built and read on this machine (R3, AGENTS.md line 19, PLAN.md Step 6).
- Clashes and stale facts as proposals, asking the owner, at most 5 a day (PLAN.md Step 7, OQ-1, OQ-2, L-0020).
- "I don't know" when a hop is missing or the notes do not connect (PP-01, L-0007).

## What it classes as BAD

Detail is in BAD.md.

1. Inference, memory text, or a graph link labelled verified (R1, DE-06, L-0003, L-0009; PLAN.md Step 7: `memory_verified_set == 0`, §6.1 tool-flag leak).
2. A chat model, including hermes3:3b, deciding or clearing a clash (DE-07, L-0020).
3. The model's own check called verification (AGENTS-READ-FIRST §6).
4. Shared words, Jaccard, stems, or negator counts as proof (DE-03, DE-09, L-0003, L-0014).
5. Cosine or cross-encoder score used to merge, drop, or equate facts (DE-08, L-0021). Candidate search may use cosine (DE-08).
6. Paraphrase, or a slice that drops a condition ("unless paid yearly") (PP-03, L-0015).
7. Multi-step answer with a hop that has no copied span (PP-03, R1).
8. Silent delete, supersede, or merge; or a clash hidden by a date that failed to parse (PLAN.md Step 7, OQ-1, OQ-2, OQ-16, PP-10).
9. Undated note stated as true today (OQ-4).
10. Web clip written into the owner's note (OQ-5).
11. Keyword or antonym list for known cases, no generated family, no must-not-fire neighbours (R5, DE-01, DE-04, PP-04).
12. Quality claim on agent-written data, or on too small a sample (DE-10, H5, H6, L-0020, L-0022).
13. Note text sent to an online model (R3).
14. Forecast, hand-written example, or changelog line offered as a measurement (H4, DE-11, H1, L-0019).
15. Failed bar, successful exit (DE-14, L-0016).
16. Test reads or writes the live vault (R2, DE-17).

## What it classes as GOOD

Detail is in GOOD.md.

1. Supported or likely. A tool certificate stays on the tool (R1, PLAN.md Step 7).
2. Verbatim span per hop, byte equality (PP-03, L-0015).
3. The 3B proposes, ranks, titles, flags. Local NLI retries only as a flag, at L-0020's sample sizes (DE-07, PLAN.md §1).
4. Abstain when the chain breaks (PP-01, L-0007, H5).
5. Proposals only; facts kept (PLAN.md Step 7, OQ-1, OQ-2).
6. Identity is text + note + position. Cosine only suggests (PLAN.md Step 7, OQ-16, DE-08). No WORKED entry yet for "Meeting moved to 3pm."
7. Exact dates in the span; fuzzy dates to the owner; OQ-4 wording; clips stay separate (PLAN.md Step 8, OQ-4, OQ-5).
8. Generated family and must-not-fire neighbours; both SymPy modes if the engine is on the path (R5, PP-04, PP-09).
9. Command, sha, dataset hash, output file; UNVERIFIED until another bot re-runs it (H1, H2, H6, PP-07). After L-0029, label bot-controlled holdout.
10. Graph stays on the laptop (R3, PLAN.md Step 6).
11. A failed bar fails the run (DE-14, PP-10).

Improvement loop. Pass A (bad) and pass B (good) keep hunting on a vault copy, fully locally. A challenge to a class above needs the evidence bar in LOOP.md. A hunch, a forecast (H4), or one unreproduced run stays an idea. An agreed change goes through a hypothesis card and the normal pipeline. A gate, an R-rule, an H-rule, or frozen or sealed data is only a proposal for an Overseer ruling plus no Risk Gate STOP.
