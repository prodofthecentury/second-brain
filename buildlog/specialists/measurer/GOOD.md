Evidence bar: a challenge to these classes needs a measured result a different bot has reproduced, a reproduced benchmark on data the proposer did not write, or a deterministic proof anyone can re-run. Opinions, forecasts, and single unreproduced runs stay ideas and are not escalated (H1, H2, H4, H5, H6, DE-10).

# Good measurement — what to keep

A good number is one a second person can re-run. The command, the commit, the data, and the machine are all on the page.

### The card's command, twice, raw output kept

**Plain description.** The Measurer runs the card's exact command twice on that commit and keeps both outputs. If they disagree, the file says so.

**How to spot it.** Two logs, or two labelled runs. No kinder run picked out.

**Example.** L-0077 (WORKED, REPRODUCED): the Overseer ran the same comparison twice on `e2a0de64`. With `uv` on PATH the suite was 44/45. Without it, 40/45. The same four suites dropped both times. BOTS.md §4 names the file `measure-<pr>-<sha>.txt`. No file of that name is in this checkout. Saved runs live under `buildlog/measurements/` with other names.

**Rule.** BOTS.md §4, H1.

### Command, sha, data, machine, and time written down

**Plain description.** Every number says what was run, which commit, which data or its hash, which machine, and when.

**How to spot it.** A header or a JSON block before the figures.

**Example.** `buildlog/measurements/speed-benchmark-2026-12-03-q010-run1.txt` names a clean detached worktree, short sha `ae48a69`, and `2026-12-03T11:43:32+13:00` to `11:43:36+13:00`. `buildlog/measurements/smoke-test-2026-12-03.txt` records sha `ef54a666571d1f1e9019bcaeb199dc4d177d6fa0`, command `python scripts/smoke_test.py`, and exit code 0. L-0037 records the laptop (Windows, i7-6700HQ, 15.91 GiB, Ollama 0.40.10) and dataset hash `4088555d8d6c516382a29c5fc651c9d5ab7bcf39d2a97f563d7f2838c09b57e5` over 368 markdown files. That row stays UNVERIFIED.

**Rule.** BOTS.md §4, H1, AGENTS-READ-FIRST §5.

### Both maths-engine modes when the gate names both

**Plain description.** When the card or the PLAN step asks for SymPy on and SymPy forced off, both outputs are kept and compared as text. Twice means two repeats of the card's command. It does not add a mode the card left out.

**How to spot it.** Recall and hard-failure counts for both modes.

**Example.** L-0007 (WORKED, REPRODUCED): 0 hard failures, 132/160 with the maths engine on and 132/160 with it off. Suites pinned at harness `9e9cd14`. L-0051 (WORKED, REPRODUCED): after the Overseer re-ran PR #26 at `08badffc`, the gates held at 0 hard failures and 132/160 in both modes.

**Rule.** PP-09, PLAN Step 2, BOTS.md §4, L-0007, L-0051.

### A different bot re-runs before anyone says reproduced

**Plain description.** The author's number stays UNVERIFIED until the Overseer or the Measurer runs the same command again.

**How to spot it.** Claim status is split when only part was re-run. The re-run's author is a different role.

**Example.** L-0077: the Overseer reproduced the 44/45 to 40/45 drop. The playbook's install lines stay UNVERIFIED. L-0004 and L-0011 are the cases where that re-run showed the author's report was false.

**Rule.** H2, PP-07, BOTS.md §5.

### Failures first, and NOT MEASURED when the laptop did not run

**Plain description.** The first lines say what failed or what was not run. A cloud machine does not invent laptop numbers.

**How to spot it.** The miss sits above the success detail. NOT MEASURED names who can measure it.

**Example.** L-0037's reason leads with the drift misses. Card `buildlog/cards/H-20261203-reason-bench-venv-pin.md` says "Laptop run: NOT MEASURED." L-0039 and L-0040 use the same words for laptop timings.

**Rule.** H3, H7, AGENTS-READ-FIRST §5, PLAN Step 3.

### What the sample size can prove

**Plain description.** Zero errors on n tries only shows the error rate is below about 3/n. The n and the bound sit next to the count.

**How to spot it.** A sample-size note on the card, in plain arithmetic.

**Example.** `buildlog/cards/H-20261202-laptop-baseline.md`: at n=30, zero errors only bounds the failure rate below about 10% (3/30). `buildlog/cards/H-20261203-q010-speed-drift.md`: n=20 bounds a per-run failure to about 15% (3/20). PLAN Step 10: "wrong 1 in 20" needs at least 59 clean answers.

**Rule.** H5, PLAN Step 10.

### Real runs, on a copy of the vault

**Plain description.** Gates use harness or parser runs on fixed data. The live vault is not the target. A forecast is labelled FORECAST.

**How to spot it.** The ledger cites a command and an output. The vault argument is a copy.

**Example.** L-0007 is the reasoning baseline from gate runs, not from a sketch (the sketch miss is L-0019, DE-11). PLAN Step 5: recall above 132/160 is measured, never promised. `smoke-test-2026-12-03.txt`: 30 of 30 checks, SMOKE_TEST_OK, copy cleanup DELETED_VERIFIED. Card `H-20261203-q005-smoke-vault-copy.md` had estimated 28 checks. The file records the 30 the run found. L-0032 (WORKED) followed Q-003 being blocked so it would not hit the live vault (DE-17, R2).

**Rule.** H4, R2, DE-17, PLAN §2 and Step 5, L-0007.

### The command was really run, and PATH was built inside it

**Plain description.** The recorded line has been executed at that sha. PATH is assembled inside the command. Outside CI, `scripts/test_all.py` needs a real `uv` program on PATH.

**How to spot it.** A fresh-shell script that creates its own folders, then runs. Observed exit codes labelled OBSERVED.

**Example.** L-0077's setup clones at `e2a0de64`, runs `uv sync --locked --python 3.11`, and builds a PATH with no `uv` for the second run (PP-13). The contrast, one PC's PATH pasted into the card, is L-0079 (DE-22).

**Rule.** PP-13, DE-21, DE-22, DE-23, L-0077.

### The measure line was copied before the run

**Plain description.** The hypothesis card is committed first. Thresholds are copied from PLAN or the queue and then left alone. When the runs miss, the row says so.

**How to spot it.** The card says the gates cannot change after the run starts. The files match that command.

**Example.** `buildlog/cards/H-20261203-q010-speed-drift.md` copies drift at or under 0.10 and spread at or under 0.20 on four keys. Twenty files, `speed-benchmark-2026-12-03-q010-run1.txt` through `run20.txt`, are in `buildlog/measurements/`. The laptop baseline card required two runs inside 20% before anyone saw the numbers. L-0037 missed that cap and says INCONCLUSIVE (DE-14).

**Rule.** PP-06, AGENTS-READ-FIRST §1, PLAN §2, DE-14.

### A failed bar fails the run, and sealed data stays sealed

**Plain description.** A false pass bar fails the process. A gate is not judged on data the builder wrote. A bot-controlled holdout is labelled that way and cannot, alone, be called verified.

**How to spot it.** The test exits non-zero when the bar is missed. The report does not say "verified" for model text or for a holdout an agent could see.

**Example.** The enforced-bar laptop retest is not in the ledger yet. The recorded miss is L-0016 (DE-14): BAR_MET was false and the test still exited OK. L-0010 is the recorded miss for an agent-visible held-out set (DE-10, H6). L-0029 is the labelling rule: holdout results are "bot-controlled holdout" and cannot by themselves reach verified (R1, PP-05).

**Rule.** DE-14, DE-10, H6, PP-05, R1, L-0016, L-0029.

### Numbers only, from a baseline already in the ledger

**Plain description.** The Measurer fills counts, times, and exit codes. A later step starts from a baseline already in the ledger.

**How to spot it.** The file is raw tool output plus a provenance header. The baseline row is older than the feature change.

**Example.** The Q-010 speed files are a header and then JSON milliseconds. L-0007 is the reasoning baseline later engine cards are checked against (PLAN §2). A full seven-line §5 report, every required change mapped to a commit, a test, and an output file, has no single merged example in this note. L-0013 (FAILED, REPRODUCED) is the incomplete checklist: required changes 1–4, 6, and 7 were not addressed.

**Rule.** BOTS.md §4, PLAN §2, AGENTS-READ-FIRST §5, L-0013.

## Ideas that do not meet the evidence bar

These stay ideas. They are not challenges.

- A CI job that writes `measure-<pr>-<sha>.txt` on every pull request (general practice, not yet tested in this repo). No reproduced drop in over-claims.
- One checksum over the twenty Q-010 JSON files (general practice, not yet tested in this repo). OQ-18's second-reader match is not done.
- Pinning the tools in recorded bash, and deleting temp folders when a run fails (OQ-23, OQ-24). No WORKED entry shows that form is more reproducible.
- The rule-of-three bound on every "zero failures" ledger line (general practice, not yet tested in this repo). No ledger-wide re-run.
