---
name: break-it-edge-case-checklist
description: Use when adding or changing a rule, parser, guard, or test, or when a narrow fix might reopen a neighbouring failure.
---

# Break-it edge-case checklist

A fix that only makes the known item pass is not a fix. Attack the change before you trust it.

## Before you claim the change works

1. Write the failing case first when you can. Show it fail, then show the fix.
2. Every new rule gets a generated family test, including must-not-fire neighbours. No keyword lists, no strings copied from the test corpus, no item-specific rules.
3. Run both SymPy modes when the engine or harness is in play. Compare outputs string for string.
4. Probe neighbours: empty input, extra words, rewordings, off-by-one, missing rows, and the case that must stay declined.
5. For guards and paths: unresolved vs resolved paths, symlinks, junctions, case, and the live vault vs a copy.
6. For the harness: decline-everything, missing rows, stdout injection, and a result that looks green because the bar is not enforced.
7. A failed bar must fail the run. A reported bar that still exits 0 is a dead end (DE-14).
8. Record the exact command, the sha, and the counts. 0 errors on n items only shows the error rate is below about 3/n.

## After two failed fix rounds

Stop. Log FAILED. Do not ship a third narrow patch.
