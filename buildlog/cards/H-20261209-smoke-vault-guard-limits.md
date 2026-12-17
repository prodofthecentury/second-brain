# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-vault-guard-limits
- Hypothesis name: H-smoke-vault-guard-limits
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search smoke vault` on master fae707a5 (after #133). L-0072 and L-0073 FAILED (DE-20). L-0080 through L-0083 FAILED card-only redesigns; those cards are not edited. L-0091 and L-0092 on this master are FAILED smoke-vault rows and are not this PR. Dead-ends checked: DE-18, DE-20, DE-23, DE-24. Successor: PR #131 closed unmerged after FAILED at 224b3eb943364f4d423e73387ad4a852c92e65c1 on the DE-20 size gate. 31f4d69a was never gated. Sources named by the Overseer, not re-hashed here: pr131-224b3eb-review.md (74ba895d), pr131-224b3eb-ruling.md (d8c4bf73), ruling fc0ab252.

## 1. Hypothesis (one sentence)
If this card names the threat and the two known limits, and every later code card cites it and picks only the DE-18 realpath gate, then a smoke run that would write into the pointer vault is refused by comparing resolved paths, and zero-touch is not treated as a gate.

## 2. Gates (fixed now; cannot be changed after code starts)
- Threat: a smoke run can write into the pointer vault.
- Known limits, not proofs: a temp symlink swapped after the check (the race), and a meta_path hook that skips the guard.
- Every code card picks the DE-18 realpath gate (both sides resolved through symlinks and junctions before compare). Zero-touch is not a gate. There is no CI strace proof on this card.
- Order, so later cards can cite this one: (1) this card, H-smoke-vault-guard-limits, (2) H-unmarked-and-equal-vault, (3) H-temp-realpath-overlap, (4) H-disposable-copy-mark, (5) H-resolved-temp-pin, (6) H-case-and-exact-allow.
- Card 4 owns G1 (decoy pointer, and an OS-home pointer via Path.home() and pwd plus USERPROFILE, with HOME-only and USERPROFILE-only tests) and G2 (the RUNNER_TEMP / sb-ci-vault exemption removed, with a local-RUNNER_TEMP refusing test). Card 4's marker is written only inside a disposable copy the runner itself created, never in a vault it did not create.
- Card 6 owns G7 (an allowed run asserts rc 0 and SMOKE_TEST_OK).
- Every code card owns G4 for its own code: 0 surviving mutants, no dead branches. Declared survivors do not satisfy DE-20. Mutant commands belong on the code cards, not this card. DE-23: this card records no mutant command, because it ships no code and no command has been run.
- Measure: NONE. This card is text only. Fake worlds only for later tests. No live vault.
- Sample-size note: this card proves no rate. It names limits.

## 3. Smallest change that tests it
This file only. No code, no tests, no ledger row. Later code cards each stay at or under 300 added lines, and their tests count toward that cap. No keyword lists.

## 4. How it could fool us
- Calling the race or the meta_path hook closed because they are named here.
- Treating zero-touch, or SMOKE_TEST_OK, as proof the pointer vault was not written.
- Putting a mutant command on this card that was never run (DE-23), or quoting a ruling as verbatim without the named source (DE-24).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
