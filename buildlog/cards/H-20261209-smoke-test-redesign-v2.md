# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-smoke-test-redesign-v2
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: fetched origin/master, now `917795182b3d18dbb3987114c2dc9002e3660986` (it was `aedc3df9` when this task was written; #112 has since merged). `python3 buildlog/tools/buildlog.py check`: 76 entries, 0 problems. `search vault guard` and `search smoke refusal`: L-0034 FAILED (DE-18), L-0040/L-0045 resolve-both, L-0053 smoke on a vault copy, L-0072/L-0073 FAILED (DE-20), L-0075 `VaultCopyRefusalFamilyTests` INCONCLUSIVE UNVERIFIED. Dead-ends read: DE-04, DE-05, DE-17, DE-18, DE-20. This card replaces closed FAILED PR #98. Read only to cite what is replaced, at `050f01891185f3c6330e1cf34b27d3041ce4e862`: `buildlog/cards/H-20261209-smoke-vault-guard-v2.md` and `buildlog/cards/H-20261209-smoke-vault-guard-v2-update-b.md` (marker-anywhere, then Update B's own temp vault). Those files are not edited. PR #98 is not reopened. `cursor/smoke-test-redesign-660b` at `e407e582` is a different card: its criteria text is the smoke-guard L-0076 sentences, and it does not name `riskgate-98-050f0189.md`. That branch is not edited. This card does not carry an L-0076 or L-0077 id. On this master, L-0076 is the Q-017 verified-wrong diagnosis (WORKED), a different entry. The wording compared below is the smoke-guard L-0076 `do_not_retry_unless` at `050f018` (added in `1fa22ade3f34df8074137db27e1316d51de40aac`).

## 1. Hypothesis (one sentence)
If `smoke_test` refuses with exit 2 before any write unless the run meets the Overseer's binding v2 criteria (a)-(f) and the refusal tests in section 2, then every named refusal case exits 2 with no write on constructed temp fixtures, a temp copy that `resolve_vault_copy` allows still reaches SMOKE_TEST_OK, and `VaultCopyRefusalFamilyTests` does not get worse.

## 2. Gates (fixed now, copied from the Overseer; cannot be changed after code starts)
Binding v2 criteria, word for word. Cite the Red-team report by name: `riskgate-98-050f0189.md` (sha256 83560fd2…8ebf8).

(a) A random-token marker plus state kept outside the vault.
(b) After realpath, refuse a path that equals, is inside, or contains the live vault.
(c) A missing or malformed pointer refuses.
(d) The temp rule stays as an extra check, a strict child of the realpath temp root.
(e) Symlinks are refused, there's a re-check before each write, and a TOCTOU race test of 200 or more runs.
(f) The CI line stamps no arbitrary folder.

Wording comparison: those six sentences are not the smoke-guard L-0076 `do_not_retry_unless` at `050f018`. The difference, letter by letter: L-0076 (a) is an env-proof pointer, not a random-token marker with state outside the vault; (b) is the existing `.sb-vault-copy` marker and temp roots not taken from the vault env, not realpath equal, inside, or contains; (c) is pinning `BRAIN_VAULT_DIR` before `scripts.config` is imported, not a missing or malformed pointer refusing; (d) is stripping `\\?\` and `\\?\UNC\` and casefolding on Windows only, not the temp rule as an extra check and a strict child of the realpath temp root; (e) is one failing-first test per finding 1-5 plus a generated family in both SymPy modes, not symlink refusal, a re-check before each write, and a TOCTOU race test of 200 or more runs; (f) is obeying DE-20, not the CI line stamping no arbitrary folder. L-0076's sentences are not the criteria. The six sentences above are binding. Because the wording differs, both sources are not cited as the same list.

DE-20 pick, fixed before code: criterion (b) is the identity gate (DE-18 realpath on both sides). A whole-run zero-touch strace of a passing smoke is not that gate. Reading the pointer to resolve the live vault is allowed. The refusal path has its own hard gate: no write of any kind, including the tempfile probe, before a refusal. Threat model: same-user env misdirection, not a hostile same-user process (DE-05). Known limit: a `meta_path` or `.pth` hook that fakes `scripts.config` stays outside that threat model (DE-05).

Tests this card requires (any failure = FAILED):

- The 18 pointer variants are 9 pointer states, each run with TMPDIR set to scratch and with TMPDIR set to the vault's parent: missing, empty, garbage, relative path, non-existent target, points to a file, two lines, symlink, chmod 000. Every one must refuse (fail closed) before any write.
- The bare-vault temp case: TMPDIR, TEMP or TMP set to a vault with no 2-atoms/ or 0-raw/ layout. Cover the exact vault, a path inside it, and a symlink to it. Each must refuse, with zero vault syscalls, including tempfile's writability probe.
- Per-step re-check mutants M17 and M18 survived in #98. This card's tests must kill them. No measurement sha for that survival was found in this repo.
- The embed-cache.sqlite3 write into the state folder is refused.
- Realpath containment against the pointer-resolved live vault, failing closed on an unreadable or malformed pointer.
- No write of any kind, including the tempfile probe, before a refusal.
- Refusal of TMPDIR, TEMP and TMP at, inside or containing the live vault, with or without 2-atoms/ or 0-raw/.
- Mutants that kill deletion of the per-step `verify_pinned` and `verify_config`.
- Generated family, must-not-fire neighbours included, both SymPy modes, equal summaries (R5, DE-04). A temp copy that `resolve_vault_copy` allows reaches SMOKE_TEST_OK.
- Criterion (f) stands: the CI line stamps no arbitrary folder. The code PR does not edit `ci.yml` or `release.yml` to stamp a folder.
- Scope is `smoke_test` only. No QUEUE, allowlist, AGENTS.md, harness pin, scorer, frozen id, sealed data, or ledger edit in the code PR. At most 300 changed lines excluding tests. 0 surviving mutants, including M17, M18, and the `verify_pinned` / `verify_config` deletions, by a command named in the code PR that the Overseer can re-run.

Carry-overs, in scope, with no measurement sha found in this repo. UNVERIFIED / NOT MEASURED. No sha is invented: 16 outside spellings; 213/213 TOCTOU refusals; #95 fixes 1, 2, 4 and 5. The finding text for those four, in the smoke-guard L-0076 `why` at `050f018`, is ledger text and not a measurement: env-controlled pointer location and temp roots; a symlinked, unreadable, or two-line pointer failing open; the guard checking the resolved path while `scripts.config` keeps the unresolved symlink; Windows `path_key` keeping the extended-length prefix.

Measure (the code PR, not this commit): `uv run --frozen python -m unittest` on the new `smoke_test` refusal tests, and `python3 -m pytest scripts/measure_laptop_guard_tests.py -k VaultCopyRefusalFamily -q`. Dataset: NONE (constructed temp dirs).
Sample-size note: these cases prove those cases only. 0 errors on n items only shows the error rate is below about 3/n at 95% (H5). Criterion (e) requires a TOCTOU race test of 200 or more runs; 0 misses in 200 runs only bounds the miss rate under about 1.5%.

## 3. Smallest change that tests it
A pre-config refusal call in `scripts/smoke_test.py`, one new module used only by `smoke_test`, and new tests. It may import `refuse_vault_relations` and `resolve_vault_copy` from `tools/measure_laptop.py`, the helpers `VaultCopyRefusalFamilyTests` already calls. That family is #92, head `ab1849c420474d56b31016d0fbea824e48ec12ee`, ledger L-0075, UNVERIFIED, 27 cases (18 must-fire, 9 must-not-fire). This is its own card and its own PR. `tools/measure_laptop.py` is not edited. No new marker name inside the vault: criterion (a) is a random-token marker plus state kept outside the vault.

Code waits until #105's replacement merges. Line 54 exiting 2 is acceptable fail-closed behaviour until then. Do not change line 54. This commit is the card only, so `scripts/smoke_test.py` line 54 on this master (the `answer_policy` import) and allowlist line 54 are unchanged.

## 4. How it could fool us
A test that calls `refuse_vault_relations` and never `smoke_test`. A tempfile probe or `embed-cache.sqlite3` created and then deleted before the assertion. A mutant run that never deletes the per-step `verify_pinned` and `verify_config`. Copying the nine pointer labels into the engine as item-specific strings. A CI line that stamps whatever folder `BRAIN_VAULT_DIR` already names. Treating 16 outside spellings or 213/213 as a measured result.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card.
