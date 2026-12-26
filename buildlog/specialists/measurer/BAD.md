Evidence bar: a challenge to these classes needs a measured result a different bot has reproduced, a reproduced benchmark on data the proposer did not write, or a deterministic proof anyone can re-run. Opinions, forecasts, and single unreproduced runs stay ideas and are not escalated (H1, H2, H4, H5, H6, DE-10).

# Bad measurement — what to refuse

A number can look finished and still fail the measurement rules. Spot it in the report, the ledger row, or the measurement file before anyone treats it as a gate.

### Grading your own homework

**Plain description.** The person who wrote the change also runs the command and calls the result good.

**How to spot it.** One author owns the code, the command, and the claim. No second run by the Measurer or the Overseer.

**Example.** L-0004 (FAILED, REPRODUCED): the pull-request text was treated as the record. The Overseer found both cited claims false. Only two tool items had been run on a live model.

**Rule.** BOTS.md §4, PP-07, H2, L-0004.

### A number from the wrong commit

**Plain description.** The code moved, including a README edit, and the old figure is still quoted.

**How to spot it.** The sha in the report is not the pull-request head, or a file changed after the run.

**Example.** L-0011 (FAILED, REPRODUCED): the author said commit 2157660 was green with 0 hard failures. The Overseer re-ran the gates twice. Both runs exited 1. A README edit had landed after the manifest lock. L-0011 calls the re-run rule H3. It is AGENTS-READ-FIRST §2. H3 is "failures first" (see README).

**Rule.** AGENTS-READ-FIRST §2, L-0011.

### A changed command, a dropped run, or a rounded figure alone

**Plain description.** The command is no longer the one on the card, only the kinder attempt is shown, or a smoothed percentile is the only number kept.

**How to spot it.** The ledger command does not match the card. Several runs exist and only one is shown. A p95 has no trial list in the same file.

**Example.** L-0038 (FAILED, REPRODUCED), gate 4: the drift list left out metrics over 20%, including idle notes search p95 at 45.04%. L-0037: the embed, search, and cross-encoder trial arrays were not saved, so those percentiles come from `stats_summary` only. `tools/measure_laptop.py` rounds summaries to three decimal places. A rounded line counts only when the raw trials are in the same file (BOTS.md §4).

**Rule.** BOTS.md §4, H1, L-0037, L-0038.

### Two different runs published as one clean figure

**Plain description.** The command is run twice. When the outputs differ, the file says so. It does not average them into a pass.

**How to spot it.** One "pass" hides a flip between the two runs, or a spread wider than the budget the card already named.

**Example.** L-0022 (INCONCLUSIVE, REPRODUCED): the same check scored 7/8, then 8/8.

**Rule.** BOTS.md §4, L-0022. Laptop timings use the budget PLAN or the card already states (PLAN Step 6, DE-16).

### No command, no sha, no dataset hash, or no output file

**Plain description.** A claim with no way for someone else to run it again is not a measurement.

**How to spot it.** The command is vague, the dataset hash says "not recorded", or a laptop gate has no file under `buildlog/measurements/`.

**Example.** L-0016, L-0004, L-0011, L-0019, and L-0022 each say the dataset hash was "not recorded in the review". BOTS.md §4 asks for `measure-<pr>-<sha>.txt`. This checkout has no file of that name.

**Rule.** H1, AGENTS-READ-FIRST §5, BOTS.md §4.

### A forecast counted as measured recall

**Plain description.** A sketch, a hand-written example, or "should reach 156" is not a parse run.

**How to spot it.** The write-up can express the answer and never shows the engine reading the question. OQ-12 calls 156 a forecast only.

**Example.** L-0019 (FAILED, REPRODUCED): `ir_proto.py` scored hand-written terms against the gold answers. There was no parser. "28/28" only showed the form could express the answers.

**Rule.** H4, DE-11, L-0019, OQ-12, PLAN §2.

### A small or self-written sample stated as a tight rate

**Plain description.** Zero errors on a handful of items, or a threshold tuned on data the builder wrote, is not a gate.

**How to spot it.** No rule-of-three line (zero errors on n only shows a rate below about 3/n). The questions were written by the people tuning the engine.

**Example.** L-0022: eight items, thresholds tuned on agent-written dev data. L-0010 (FAILED, REPRODUCED): the held-out set was plaintext in the public repo, written by the agents who tune the engine.

**Rule.** H5, H6, DE-10, PP-05, PLAN Step 10, L-0022, L-0010.

### Called a laptop run when the laptop did not run

**Plain description.** A review on another machine, or a recompute from saved files, is not a new laptop measurement.

**How to spot it.** The machine line says "box" or "Overseer", the text says the laptop was not re-run, or the row says NOT MEASURED.

**Example.** L-0038 recomputed percentiles from `laptop-2026-12-02-run1.txt` and `run2.txt`. The laptop was not re-run. L-0039 and L-0040 record laptop timings as NOT MEASURED.

**Rule.** H7, BOTS.md §4, DE-16, PLAN Step 6, L-0038, L-0039.

### A failed bar that still exits success

**Plain description.** If the pass bar is false, the command exits with a failure.

**How to spot it.** A flag such as BAR_MET is false and the test still exits 0.

**Example.** L-0016 (INCONCLUSIVE, UNVERIFIED): "BAR_MET false for both, yet the unittest still exits OK."

**Rule.** DE-14, L-0016.

### A laptop timing that cannot be checked

**Plain description.** Latency needs the trial list, enough trials that the 95th percentile is not the single slowest one, and a repeat inside the card's drift budget.

**How to spot it.** Only p50 and p95. A tiny n. Spread over the 20% the card required. A during-generation time used for an idle-only gate.

**Example.** L-0037 (INCONCLUSIVE, UNVERIFIED): warm load-time p95 was 16.805 ms against 124.08 ms (86.46% drift, n=5, so that percentile is the maximum). While generating, the 12-doc cross-encoder was 785.585 ms against 469.462 ms, both over 400 ms. Idle on the same files was 228.926 ms and 204.841 ms, at sha d3fec62. PLAN Step 6 still wants three runs, n at least 20, raw arrays saved, and drift at or under 20%. Those re-runs are not here (DE-16).

**Rule.** PLAN Steps 3 and 6, DE-16, L-0037.

### A command never run, or one that only runs on one PC

**Plain description.** The line on the card must have been run against the code it names. PATH is built inside the command.

**How to spot it.** A placeholder PATH, the author's own PATH pasted in, or a test command that collects zero tests.

**Example.** L-0079 (FAILED, REPRODUCED), PR #115: three card lines hard-code the author's PATH, including `/exec-daemon` and a Node path. L-0082 (FAILED, REPRODUCED), PR #116: the locked mutant command runs 0 tests (exit 5) because it names a script. On another commit the script form killed 51 of 51.

**Rule.** DE-21, DE-22, DE-23, L-0079, L-0082.

### A run aimed at the live vault

**Plain description.** Measurement uses a copy of the vault. The default live path is refused.

**How to spot it.** A retrieval or smoke command with no vault-copy argument.

**Example.** L-0031 (FAILED): Q-003 left OPEN would have run unattended against the default live vault (DE-17).

**Rule.** R2, DE-17, L-0031.

### A verdict written into the numbers

**Plain description.** The Measurer records counts, times, and exit codes. Whether the result is good enough is the Overseer's ruling.

**How to spot it.** The measurement file adds a product conclusion, with no separate review.

**Example.** No `measure-<pr>-<sha>.txt` in this checkout carries that prose. Speed-benchmark files under `buildlog/measurements/` keep a provenance header and then the JSON. Who may say INCONCLUSIVE is in README.

**Rule.** BOTS.md §4.

## Ideas that do not meet the evidence bar

These stay ideas. They are not challenges.

- A CI job that writes `measure-<pr>-<sha>.txt` on every card (general practice, not yet tested in this repo). No second bot has measured a drop in over-claims.
- Trusting a laptop number only after a second reader matches the STATUS line to the file (OQ-18). L-0025 is still INCONCLUSIVE.
- The three controlled cross-encoder re-runs in PLAN Step 6 (DE-16). They are not in this checkout.
- Pinning `tools/measure_laptop.py` after three controlled passes (L-0038 gate 2). Those passes are not a WORKED laptop result.
