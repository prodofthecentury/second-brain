# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-bench-scripts-fail-closed
- Author bot: Cloud Agent (cursor/bench-scripts-fail-closed-660b)
- Area: harness (vault safety of two allowlisted benchmark scripts; not the reason_bench harness or scorer)
- Prior attempts checked: `buildlog.py search "fail closed"`, `search BRAIN_VAULT_DIR` -> L-0072/L-0073 (PRs #66/#67 FAILED: a realpath/path-comparison guard touched the vault, a swap race, a meta_path bypass, mutants survived, the gate was edited after code). DE-17, DE-18, DE-20, DE-05 read. Pins checked: neither script is in `scripts/ci_fingerprint_check.sh`'s protected list, the pinned `scripts/reason_bench*.py` set or the `loop-allowlist.txt` sha256 import closure (that closure pins `scripts/config.py`, which this change does NOT touch). Only `scripts/cli.py:1122` imports `evaluate_retrieval`. No CI step or test_all suite runs either script (CI's test step sets `BRAIN_VAULT_DIR`, ci.yml:123).

## 1. Hypothesis (one sentence)
If `scripts/evaluate_retrieval.py` and `scripts/speed_benchmark.py` check `BRAIN_VAULT_DIR` first, using the standard library only and before the import bootstrap, whenever they run as `__main__` (`python scripts/X.py` or `python -m scripts.X`), then with it unset, empty or whitespace-only they exit 2 with one stderr line, import no `scripts.*` module and touch no vault path. With it set to a temp vault, they behave exactly as on master.

## 2. Gates (fixed now; cannot change after code starts)
DE-20 choice, made up front: **zero-touch of the refusal path**. The guard resolves no path, so DE-18 (realpath both sides) does not apply: nothing is compared.
- G1 refuse family (generated): env unset, `""`, and whitespace values. The whitespace values are all 6 single ASCII whitespace chars plus 8 seeded-random strings of 2-4 whitespace chars. Each runs for both scripts in both invocation forms. All must give exit 2, the refusal message, and no `scripts.` module in `-X importtime` output.
- G2 must-not-fire neighbours: `BRAIN_VAULT_DIR` = a temp vault, the same path padded with whitespace, and a temp path containing a space, for both scripts in both forms. All must NOT print the refusal message. `speed_benchmark` must exit 0 with its JSON. `evaluate_retrieval` must import `scripts.config` and reach its own `Evaluation unavailable` path. Plus a plain import of each module with the env unset must not refuse (keeps `second-brain eval-retrieval` working).
- G3 zero-touch: under `strace -f -e trace=%file`, the refusal path never names the decoy vault, its parent, the decoy state dir (its `vault-path.txt` points at the decoy vault) or the decoy XDG default dirs. **CI gap, stated as a gate:** G3 runs only where `strace` exists (Linux with strace). In CI without strace, G1's importtime check is the zero-touch evidence. Every test sets decoy HOME/XDG/LOCALAPPDATA/state dirs, so even a broken guard can only reach a decoy.
- G4 fail-first: G1 and G3 fail on unmodified master code (output saved before the fix).
- G5 mutants: 0 survivors out of a fixed list of 10 mutants per script, using `python scripts/bench_vault_env_guard_mutants.py`, which the Overseer can re-run.
- G6 at most 300 changed code/test lines; `test_all` suites touched still pass; `buildlog.py check` clean; no force-push; no ci.yml, gate, harness, QUEUE or allowlist edit.
- Sample-size note (H5): the families are generated, not sampled from real data. Passing shows the listed classes are handled; it does not prove the absence of other bypasses.

## 3. Smallest change that tests it
An inline 6-line guard in each script, `scripts/bench_vault_env_guard_tests.py`, the mutant runner, and one `test_all.py` SUITES entry. No new rule beyond "env must be non-blank", no keyword lists.

## 4. How it could fool us / threat model / known limits
- Threat: an accidental run (owner, laptop loop, other bots) with `BRAIN_VAULT_DIR` unset, which today silently resolves the live vault via `vault-path.txt` (config.py:198-201). Not defended: same-user tampering (DE-05), i.e. `sitecustomize`, `.pth` or meta_path hooks run before any script code and can bypass any in-script guard. `BRAIN_VAULT_DIR` set TO the live vault is also not detected; the queue rules and vault-copy markers own that. No race: the guard reads one env var and resolves nothing.
- Not covered: `second-brain eval-retrieval` (cli.py imports `scripts.config` before calling `main()`).
- Effect to declare: the allowlisted laptop `benchmark-local` commands run with `BRAIN_VAULT_DIR` unset, so after merge they will refuse until a reviewed allowlist change authorises a vault-copy `BRAIN_VAULT_DIR`. That narrows what the laptop can run and needs an Overseer ruling; this PR does not edit the allowlist.

## 5. Kill condition
2 fix rounds failing a gate -> log FAILED; do not edit gates after code.
