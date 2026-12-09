# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-default-vault-guard
- Author bot: Cursor cloud agent
- Area: security
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on origin/master `ec4cacf931dd0089a9432f890d8465328a6bb8c8`: 76 entries, 0 problems. `search smoke vault` / `search vault guard`: L-0034 FAILED (DE-18), L-0053/L-0057/L-0062/L-0065 smoke on a vault copy, L-0072/L-0073 FAILED (DE-20), L-0075 family INCONCLUSIVE. Dead-ends: DE-17, DE-18, DE-20. This card does not retry the L-0072/L-0073 combined guard. Closed #105 (`cursor/allowlist-drop-smoke-test-660b`, card `H-20261209-allowlist-drop-smoke-test.md`) does not cover the reproduction below; that branch is not edited. No ledger id is named as this card's entry.

## 1. Hypothesis (one sentence)
If `scripts/smoke_test.py` refuses at entry, before any vault write and before `scripts.config` is imported, on a plain default run with no env, then that run does not write `.sidecar/`, `vector-rebuild.lock`, or `embed-cache` into the vault the pointer names.

## Overseer reproduction (binding)
On master, in a fake world: a PLAIN default smoke_test run, with no env set, writes into the vault the pointer names (.sidecar/, vector-rebuild.lock, embed-cache), and allowlist line 53 permits it.

Allowlist line 53, quoted from `buildlog/loop-allowlist.txt` on `ec4cacf` (four leading spaces, then the command):

```
    python scripts/smoke_test.py
```

The fix refuses those writes on a plain default run with no env. This PR does not edit `buildlog/loop-allowlist.txt`. Line 53 stays as quoted. The smoke_test refusal is the fix. The allowlist is not widened.

This PR is the front of the merge order, ahead of #103 and #108.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard: a plain default `python scripts/smoke_test.py` (no `BRAIN_VAULT_DIR`) exits 2 before any vault write. The vault the pointer names does not gain `.sidecar/`, `vector-rebuild.lock`, or `embed-cache`.
- Tests run only in a fake world: fake `HOME`, `XDG_STATE_HOME`, and `BRAIN_SECURITY_STATE_DIR`, each a directory created under `/tmp`, not the real home, not the real XDG state, and not a live vault. Before any such run the test prints the three env values and the resolved pointer path and refuses to run if any of them is outside `/tmp`.
- Generated family, both SymPy modes, equal summaries. Must-fire: `BRAIN_VAULT_DIR` unset, empty, or whitespace. Must-not-fire neighbours: `BRAIN_VAULT_DIR` set to a generated disposable directory that is not the pointer vault. No keyword list and no item string from a corpus.
- Departs from DE-18 and from DE-20's two options on purpose: this gate is the entry refusal on a plain default run, not realpath-of-the-live-vault and not a zero-touch strace. Zero-touch strace is not a gate. The CI gap is stated here: this PR does not add a strace job and does not edit `ci.yml`.
- No QUEUE, gate, harness, scorer, frozen id, sealed data, or live-vault edit. No new `test_all` suite id. Aim under 300 changed lines.
- Measure: `python3 -m unittest scripts.smoke_default_vault_guard_tests -v` in the fake world. Dataset: NONE. Laptop: NOT MEASURED (n=0).
- Sample-size note: constructed cases only. They show those cases, not a rate.

## 3. Smallest change that tests it
The refusal at the `smoke_test` entry, before `scripts.config` is imported. New unittest module. This card, committed alone first. One ledger entry added only with `python3 buildlog/tools/buildlog.py add` after the measurement (the tool assigns the id).

## 4. How it could fool us / threat model / known limits
Threat model: a plain default invocation, same OS user, no `BRAIN_VAULT_DIR`. Not a hostile same-user process (DE-05). Known limits, not gates: an explicit `BRAIN_VAULT_DIR` that names the pointer vault; a race or `meta_path` hook that skips the entry check; reading the pointer file. Fooling risks: a test that calls the predicate and never runs `scripts/smoke_test.py`; a run that writes the three names and deletes them before the assertion; unsetting `HOME`, `XDG_STATE_HOME`, or `BRAIN_SECURITY_STATE_DIR` to watch a real pointer.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
