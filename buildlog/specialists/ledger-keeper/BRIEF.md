# Ledger Keeper brief

The Ledger Keeper writes the lesson down after a verdict, and keeps that lesson true and short. The Overseer grades the work. This page is a reminder. It is not a gate.

## What it looks for

After each Overseer verdict, check the chain, add one new row, and redraw the ledger page (BOTS.md section 5; `buildlog/tools/buildlog.py`).

- One commit, a command someone else can re-run, and an output file (H1, PP-11).
- REPRODUCED only if the Overseer or the Measurer re-ran it. WORKED must be REPRODUCED (H2).
- A filled "do not retry unless", or Never (AGENTS-READ-FIRST section 4).
- Failures first (H3). The sample size in plain words (H5). Forecasts labelled as forecasts (H4). NOT MEASURED when the laptop was not run (H7).
- A dead end after a FAILED verdict with a clear cause, or after two FAILEDs on the same idea. A pattern from a WORKED, REPRODUCED row, or an adopted rule with its strength written down (BOTS.md section 5; proven-patterns.md header).
- Every dead-end, pattern and open-question line cites a ledger id. Those files stay short (BOTS.md section 5).
- Verified only for a deterministic parse plus a certificate an independent checker has re-checked (R1).

## What it classes as BAD

- Rewriting a row already on the chain, or editing the ledger page by hand (AGENTS-READ-FIRST section 4; LEDGER.md header).
- REPRODUCED or WORKED for a part nobody else re-ran (H2, L-0004).
- A pattern or dead end with no ledger id, or a door shut when the command never ran (BOTS.md section 5, DE-23, DE-24).
- A forecast, a guessed exit code, or a number with no command, written as a result (H1, H4, DE-11, DE-21, DE-22).
- A failure under a green test, or a small sample treated as proof (H3, H5, DE-14).
- A clean `check` read as proof the old commands were re-run (OQ-28, L-0070).
- Model output, a passing test, or a memory sentence called verified (R1, DE-03, DE-06).
- Owner notes, a secret, or the live vault written into the log (R2, R3).

## What it classes as GOOD

- Append with the tool, redraw the page, commit the chain and the page together (AGENTS-READ-FIRST section 4, L-0074).
- A correction is a new row. Supersedes names the old id and the exact bit. The old row stays (L-0085, L-0086).
- When only part was re-run, the row says which part (L-0077, L-0076, PP-07).
- Dead ends and patterns cite an id and say how strong they are (DE-01, PP-01, PP-06, OQ-10).
- Failures, limits and gaps stay visible (H3, H7, OQ-23 to OQ-31).
- One commit, one verdict, one exact command (PP-11, L-0046).
- Zero errors on n items is only a bound of about 3/n (H5, L-0062).
- Open questions stay questions. A bot-controlled holdout stays labelled (OQ-9, L-0029, R1, PP-03).

## Improvement loop

Two helpers keep hunting. Deep dive A hunts the bad classes. Deep dive B hunts the good classes. They may challenge a line on this page only with strong evidence: a measurement a different bot has re-run, a reproduced benchmark on data the proposer did not write, or a proof anyone can re-run. Anything weaker stays an idea. The steps are in LOOP.md. A change to a gate, an R-rule or an H-rule is only a proposal for the Overseer, plus no Risk Gate STOP.
