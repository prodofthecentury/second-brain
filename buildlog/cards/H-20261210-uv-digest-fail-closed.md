# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261210-uv-digest-fail-closed
- Author bot: Cursor cloud agent
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on origin/master `a7028961d122742013a839eafc31ed099c1d4eab` -> 90 entries, 0 problems. `search uv digest sha256sum playbook` -> L-0078 (WORKED, the five uv 0.13.13 digests; not a retry), L-0086 (INCONCLUSIVE, playbook wording; pinned install still UNVERIFIED). `search test-all-needs-uv` -> L-0077 (WORKED for the four-suite delta only), L-0078, L-0086. Dead-ends read and not reopened: DE-14 (a failed bar must fail the run), DE-21 (do not pin an rc that was not observed; the unittest exits 0 only when the blocks do the right thing), DE-22 (the recorded command has no host PATH), DE-23 (the new test is on `test_all` SUITES, so CI's `test_all.py` step runs it, and on the pinned suite set in `system_safety_tests.py`). Patterns: PP-10 (fail closed), PP-12 (failing test first), PP-13 (pinned uv; this card does not re-run that install). The Overseer ruling is pr128-67e2c7e-postmerge-2.md, blob f7cdbb36. That file is not added here.

## 1. Hypothesis (one sentence)
If every platform install block in `buildlog/playbooks/test-all-needs-uv-on-path.md` starts with `set -euo pipefail` and chains the digest check to extraction (`sha256sum -c - && tar` or `&& unzip`; Windows PowerShell compares `Get-FileHash` and throws before `Expand-Archive`), then a tampered local archive exits non-zero and leaves no `uv` binary, while an archive whose digest matches the check still extracts one, and the four-suite claim in L-0077 is untouched.

## 2. Gates (fixed now; cannot be changed after code starts)
- G1 Tampered archive: for every platform row in the playbook table, the bash block is run in a directory from `mktemp` (no hard-coded temp path), with `curl` stubbed to a local file and no network. The block's exit is non-zero and no `uv`, `uvx`, `uv.exe`, or `uvx.exe` appears under `HOME`. The unittest exits 0 only when that is true. Observed exit codes are printed. They are not pinned to 1.
- G2 Positive control (must-not-fire neighbour): the same blocks, given a local archive whose digest matches the check, extract a `uv` binary. This kills a stub that never writes the archive.
- G3 Syntax: every bash install block's first line is `set -euo pipefail`, and the `sha256sum -c -` check is chained with `&&` to `tar` or `unzip` on that same line.
- G4 Windows PowerShell, because this playbook will contain it: `Get-FileHash`, then an `if (… -ne …) { throw … }` with no `catch`, then `Expand-Archive`. The bash zip block is always executed. The PowerShell block is executed when `powershell` or `pwsh` is on PATH.
- G5 Wiring: `scripts/uv_digest_fail_closed_tests.py` is one `test_all` SUITES row, and that id is in the `system_safety_tests.py` expected suite set, so CI runs it. No `ci.yml` edit.
- Measure: `python3 -m unittest scripts.uv_digest_fail_closed_tests -v` from the repo root. Dataset: the playbook text (its sha256 is recorded with the result, not a second gate). Machine: this box.
- Sample-size note: five constructed platforms and two archives each prove those cases only (H5). Not a rate. No SymPy mode: the playbook and this test do not import SymPy, and no engine rule is added.
- README index row stays unless its wording becomes false. It still says the install lines are UNVERIFIED.

## 3. Smallest change that tests it
This card. Then the test file, the one SUITES tuple, and the one expected-suite string. Then the playbook only (README only if G2's index sentence is now false). Then one ledger row via `buildlog.py add`. No other files. Aim well under 300 changed lines. No keyword lists.

## 4. How it could fool us
- Replacing the pinned digest inside the test copy proves control flow, not that the official bytes match L-0078. The pinned strings stay in the playbook.
- GNU tar can still write `uv` out of a gzip with a trailing byte. The tamper is that trailing byte, so a script that extracts anyway fails G1.
- A Linux box without PowerShell does not execute the PowerShell block. G4 still checks the text, and the Windows zip bash block is executed.
- A green run is UNVERIFIED until a different bot re-runs the command.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
