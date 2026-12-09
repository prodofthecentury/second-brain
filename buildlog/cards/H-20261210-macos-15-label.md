# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261210-macos-15-label
- Author bot: cursor writer bot (replacement for closed #138)
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py search macos runner` on master `6ab91f7ebba30f2cfe2281baba8d5cfd3e7992c0` matched L-0079, L-0080, L-0083, L-0092, L-0093. Their `do_not_retry_unless` clauses name smoke-test and bench-script successor cards. None of those clauses covers this `macos-15` arm64 label. Dead-ends checked: DE-19 (this writer does not move the pin), DE-21 through DE-24 (card committed before code; gates not edited after; no stale count; no owner attribution). No `buildlog/HALT` in the worktree or on `origin/master`.

## 1. Hypothesis (one sentence)

Pull-request macOS jobs run on hosted `macos-15` (arm64), the Available Images label.

Overseer and bot record, not an owner decision. gork's brief is not the owner's words. No decision in this card is attributed to the owner.

- The `macos-latest` arm64 pool (now the macOS 26 pool) keeps failing to acquire a runner.
- Prior attempt #138 at `2869e379a05f37a8992d26667544b987e31f5fbe`, hypothesis `macos-15-intel`, is FALSIFIED. The job was acquired, then `uv sync` exited 2 because onnxruntime 1.31.1 has no macOS x86_64 wheel, only `macosx_14_0_arm64`. That falsification is an Overseer and bot result from the job log.
- Citation, fetched live from https://raw.githubusercontent.com/actions/runner-images/main/README.md (page https://github.com/actions/runner-images/blob/main/README.md#available-images) on 10 Dec 2026 NZDT. `macos-15` is a separate arm64 image pool from `macos-latest`. Exact Available Images rows:

```
| macOS 15 Arm64<br>![Endpoint Badge](https://img.shields.io/endpoint?url=https%3A%2F%2Fgist.githubusercontent.com%2Fhosted-runners-images-bot%2F79267492faab096d04cdd25ce7014cec%2Fraw%2Fmacos-15-arm64.json) | arm64 | `macos-15`, or `macos-15-xlarge` | [macOS-15-arm64] |
| macOS 26 Arm64<br>![Endpoint Badge](https://img.shields.io/endpoint?url=https%3A%2F%2Fgist.githubusercontent.com%2Fhosted-runners-images-bot%2F79267492faab096d04cdd25ce7014cec%2Fraw%2Fmacos-26-arm64.json) | arm64 | `macos-latest`, `macos-26` or `macos-26-xlarge` | [macOS-26-arm64] |
```

- Prior attempts: 93 entries. Command `python3 buildlog/tools/buildlog.py check` on this master sha, before this card, printed `93 entries, 0 problems`. Matching L-numbers from the search above: L-0079, L-0080, L-0083, L-0092, L-0093.
- Fallback, stated before any code: if `macos-15` cannot be acquired, STOP and report. No further label changes inside this PR.

## 2. Gates (fixed now, copied from the Overseer review pr138-1b81c55-review.md; cannot be changed after code starts)

- The diff is label-only (`ci.yml` `runs-on` only).
- `macos-latest (Python 3.11)` is success and the job was acquired on `macos-15`.
- The 11 non-fingerprint checks are success.
- `hard-failure-fingerprint` is green ONLY through the Overseer's pin procedure: conditional WORKED, then gork sets the pin to the named sha, then an empty re-trigger, then 12/12, then FINAL. This writer does not perform that pin procedure. Pin stays `f25db631d41e2df622a2c53b42a91b139866c6de`.
- A cancelled, skipped, or failure check is not a pass. Not 12/12 until that pin procedure.
- A new Red-team gate with an explicit harness-diff review is required and has not been issued by this writer.
- Measure: GitHub Actions check-runs and the macOS job log on the head sha. This card is committed before the `ci.yml` line.

## 3. Smallest change that tests it

One expression in `.github/workflows/ci.yml` `runs-on`: insert `(github.event_name == 'pull_request' && matrix.os == 'macos-latest' && 'macos-15')` before `|| matrix.os`. `matrix.os` stays `macos-latest`. Non-pull_request events still use `vars.SB_MACOS_RUNNER` by the original first clause. Same Python, same steps. Expected numstat: 1 line in `ci.yml`, plus this card.

## 4. How it could fool us

Counting a cancelled or skipped macOS job as a pass. Calling 11 success plus a red fingerprint 12/12. Acquiring a different image than `macos-15`. Editing this card after the code commit. Attributing the label, the Intel falsification, or the close of #138 to the owner.

## 5. Kill condition

If `macos-15` cannot be acquired, stop. No second label in this PR. After 2 fix rounds that still fail a gate, log FAILED and write a new card.
