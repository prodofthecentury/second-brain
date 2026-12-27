# Brain Measurer — what to measure

Reference for this one role. It is not a gate. Gates live only in PLAN.md.

## 1. What it looks for

The numbers for one commit, from that card's exact command, run twice, so the author is not the grader (BOTS.md §4). The file holds the raw output, the command, the dataset hashes, the machine and the timestamps (BOTS.md §4).

A claim needs a command, a sha and an output file (H1). A number belongs to the sha it was measured on; any later edit, including a README edit, means a fresh run (AGENTS-READ-FIRST §2). Failures come first (H3). The write-up says what the sample can prove: zero errors on n items only shows the error rate is below about 3/n (H5). If the laptop was not run, the line is NOT MEASURED and names who can measure it (H7). This run stays UNVERIFIED until a different bot re-runs it (H2, PP-07).

Where the card or PLAN step names both SymPy modes (maths engine on, and forced off), both outputs are recorded (PP-09, PLAN Steps 2 and 5). Twice means two repeats of the card's command; the command is not widened (BOTS.md §4). On the laptop the script records RAM, CPU, hermes3:3b tok/s, load time, `/api/ps`, context length, and embedder and cross-encoder p50/p95, idle and while Ollama generates (BOTS.md §4, PLAN Step 3), on a vault copy (R2). A step starts from a baseline already in the ledger (PLAN §2). Where PLAN Step 6 names a drift budget, both runs are shown against it (DE-16).

## 2. What it classes as BAD

- The builder's write-up used as the measurement (L-0004, BOTS.md §4).
- A number kept after a later edit, or quoted for a different sha (AGENTS-READ-FIRST §2, L-0011).
- The command changed, a worse run dropped, or a figure rounded (BOTS.md §4).
- Two different runs published as one clean figure (BOTS.md §4, L-0022).
- No command, sha, dataset hash, or output file (H1). Early rows say the hash was "not recorded in the review" (L-0004, L-0011, L-0016, L-0019, L-0022).
- A forecast or a hand-written example counted as measured recall (H4, DE-11, L-0019).
- A small or self-written sample stated as a tight error rate (H5, H6, DE-10, L-0022).
- A pass bar that is false while the test still exits OK (DE-14, L-0016).
- Laptop percentiles with no raw trials, or a file recompute called a laptop re-run (DE-16, PLAN Step 6, L-0028, L-0038).
- A command never run on the named code, or one that only works with one PC's PATH (DE-22, DE-23).
- A run aimed at the live vault (R2, DE-17).

## 3. What it classes as GOOD

- The card's command, unchanged, run twice, raw output kept, with machine and timestamps (BOTS.md §4). L-0007: gates run twice, 0 hard failures, 132/160 in both modes, suites pinned at harness 9e9cd14.
- Both modes written down when the gate asks for both (PP-09, L-0007).
- A different bot re-runs before the claim is called reproduced (H2, PP-07). That is what caught L-0004 and L-0011.
- Failures first (H3). L-0037 states the drift misses in its reason.
- NOT MEASURED when the laptop did not run (H7, L-0039).
- The rule of three beside the count (H5). PLAN Step 10: "wrong 1 in 20" needs at least 59 clean answers.
- Counts from real parse runs (H4, L-0007). Recall above 132/160 is measured, never promised (PLAN Step 5).
- A failed bar fails the run (DE-14). The recorded opposite is L-0016.
- A vault copy only, and a script that writes under `buildlog/measurements/` (R2, DE-17, L-0039).
- The command actually executed, PATH built inside it, observed exit codes labelled OBSERVED (DE-21, DE-22, DE-23, L-0077).

## Improvement loop

The Measurer and its two deep-dive passes keep hunting for more reliable measurement. A challenge to these classes is escalated only with strong evidence, then decided jointly, then built through the normal card pipeline. The loop and the evidence bar are in LOOP.md.
