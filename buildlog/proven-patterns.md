# Proven patterns

Use these by default. A pattern needs a WORKED, REPRODUCED chain row, or a rule adopted after repeated failures. Thin evidence says so. Check on this pass: `93 entries, 0 problems` (L-0001 through L-0093).

| id | Pattern | Evidence | Strength |
|---|---|---|---|
| PP-01 | Decline by default. 0 HARD at 82.5% recall beats more recall with wrong "verified" answers | L-0007: 0 HARD, 132/160 in both modes | Strong (harness-measured) |
| PP-02 | Whole-parse routing. A tool fires only when the whole question parses. Anything extra declines | L-0005: pens 0/26 wrong, old hijacks 0/60 | Strong |
| PP-03 | Copy-only memory claims. A stored fact is a verbatim span. The 3B only ranks, titles and flags | L-0015: 28/28 by byte equality | Medium. Span selection still open |
| PP-04 | A generated family test for every rule, with must-not-fire neighbours, in both SymPy modes | Inverse of L-0006 | Adopted rule |
| PP-05 | Held-out data for gates is committed and hashed before the code freeze | L-0010, L-0018. L-0029: bots hold the set; label bot-controlled holdout | Adopted rule |
| PP-06 | One-page card, gates fixed before code, at most 2 fix rounds | Inverse of L-0006, L-0013, L-0017 | Adopted rule. Untested as a process (OQ-10) |
| PP-07 | A different bot re-runs every claim. WORKED requires REPRODUCED | L-0004 and L-0011: the author's claims were false | Strong |
| PP-08 | Attack the harness (decline-everything, write-into-scorer, missing rows, stdout injection) before trusting it | L-0012 | Strong |
| PP-09 | Run both SymPy modes and compare the outputs | L-0005; L-0007 (both-modes tuple matched) | Adopted rule. Strong for the L-0007 tuple |
| PP-10 | Fail closed. An error stops the step and returns the error | L-0008 FAILED / REPRODUCED (fail-open). L-0024 names the Windows log and is INCONCLUSIVE / UNVERIFIED | Adopted rule. The fix is not REPRODUCED |
| PP-11 | One red gate, then a narrow fix with no force-push, then a new review of that sha only | L-0042; L-0043; L-0045; L-0046 (FAILED at f686e075, WORKED at 84be5db6). All WORKED / REPRODUCED | Medium. Docs cases only |
| PP-12 | Failing test first. Resolve the base to a commit sha before the sealed clone | L-0051 (fails at 052ca895, passes at 665229f). Fixes L-0048 | Medium. One case |
| PP-13 | A real `uv` on PATH before `scripts/test_all.py` outside CI. `python3 -m uv` is not enough | L-0077 WORKED / REPRODUCED: 44/45 → 40/45 on e2a0de64, same four suites. Limits in L-0086. L-0078 is the digest note only | Medium. Install lines UNVERIFIED |
| PP-14 | An import ban proven in a fresh process that blocks `sys.meta_path` before import, with a mutant the old check misses | L-0090 WORKED / REPRODUCED. L-0089: only code that actually runs; a self-hiding import evades it | Medium. One PR |
