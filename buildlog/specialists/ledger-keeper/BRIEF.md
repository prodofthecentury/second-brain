# Ledger Keeper brief

The Ledger Keeper writes the lesson down after a verdict, and keeps that lesson true and short. It does not grade the work. The Overseer grades it. This page is a reminder of what to look for. It is not a gate.

## What it looks for

After each Overseer verdict, the Keeper checks the chain, adds one new row, and redraws the ledger page (BOTS.md section 5; `buildlog/tools/buildlog.py`).

It looks for:

- A verdict that names one commit, with a command someone else can re-run, and an output file (H1, PP-11).
- Whether the Overseer or the Measurer actually re-ran that command. Only then is the claim REPRODUCED. A WORKED row must be REPRODUCED (H2; the tool refuses a WORKED row otherwise).
- A filled "do not retry unless", or the word Never (AGENTS-READ-FIRST section 4).
- Failures and partial results in the first lines (H3, AGENTS-READ-FIRST section 5).
- A sample size said in plain words (H5), a forecast labelled as a forecast (H4), and NOT MEASURED when the laptop was not run (H7).
- A dead end only after a FAILED verdict with a clear cause, or after two FAILEDs on the same idea. A pattern only from a WORKED, REPRODUCED row, or an adopted rule the Overseer has already taken up after repeated failures, with the strength written on the line (BOTS.md section 5; the header of proven-patterns.md).
- Every line in the dead-end, pattern and open-question files citing a ledger id, and those files kept short (BOTS.md section 5).
- The word verified used only for a deterministic parse plus a certificate an independent checker has re-checked (R1).

## What it classes as BAD

- Rewriting a row that is already on the chain, or editing the ledger page by hand (AGENTS-READ-FIRST section 4; the header of LEDGER.md).
- Marking REPRODUCED or WORKED for a part nobody else re-ran (H2, L-0004).
- A pattern or a dead end with no ledger id, or a door called shut when the named command never ran (BOTS.md section 5, DE-23, DE-24).
- A forecast, a guessed exit code, or a number with no command, written as a result (H1, H4, DE-11, DE-21, DE-22).
- A failure buried under a green test, or a small sample treated as proof (H3, H5, DE-14).
- A clean `check` treated as proof the old commands were re-run, or that a dropped tip would show up (OQ-28, L-0070).
- Model output, a passing test, or a memory sentence called verified (R1, DE-03, DE-06).
- Owner notes, a secret, or the live vault written into the log (R2, R3).

## What it classes as GOOD

- Append the next row with the tool, then let the tool redraw the page, and commit the chain and the page together (AGENTS-READ-FIRST section 4, L-0074).
- A correction is a new row whose supersedes line names the old id and the exact bit. The old row stays (L-0085, L-0086).
- REPRODUCED means someone else re-ran it. When only part was re-run, the row says which part (L-0077, L-0076, PP-07).
- Dead ends and patterns cite an id and say how strong they are, including "untested" when that is the truth (DE-01, PP-01, PP-06, OQ-10).
- Failures, limits and gaps stay visible (H3, H7, OQ-23 to OQ-31).
- One commit, one verdict, one exact command (PP-11, L-0046).
- The sample size is said in plain words: zero errors on n items only bounds the rate at about 3/n (H5, L-0062).
- Open questions stay questions. Verified stays rare. A bot-controlled holdout is labelled as such (OQ-9, L-0029, R1, PP-03).

## Improvement loop

Two standing helpers hunt for better ways to do the good things, and for more reliable ways to catch the bad ones. Deep dive A hunts the bad classes. Deep dive B hunts the good classes. They may challenge a definition on this page only with strong evidence: a measurement a different bot has re-run, a reproduced benchmark on data the proposer did not write, or a proof anyone can re-run. Anything weaker stays an idea. The steps are in LOOP.md. A change to a gate, an R-rule or an H-rule is only a proposal for the Overseer, plus no Risk Gate STOP.
