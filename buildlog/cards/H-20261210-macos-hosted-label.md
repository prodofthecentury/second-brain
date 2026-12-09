# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261210-macos-hosted-label
- Author bot: Cursor cloud agent
- Area: harness
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` (85 entries, 0 problems) on 10 Dec 2026 NZDT. `python3 buildlog/tools/buildlog.py search macos runner` returned L-0079, L-0080, and L-0083. Their `do_not_retry_unless` bind bench-script and smoke-vault cards, not a hosted macOS image label, so this card does not retry them. Dead-ends read: DE-01 through DE-20 in `buildlog/known-dead-ends.md`, and `buildlog/proven-patterns.md`. None close a pull_request runner-label swap. No gate is invented or loosened. No ledger row is added.

## 1. Hypothesis (one sentence)
If pull_request jobs whose `matrix.os` is `macos-latest` run on the hosted Intel label `macos-15-intel`, then the check name stays `macos-latest (Python 3.11)`, that job is acquired and concludes success, and every other pull_request check-run on the same head also concludes success.

## 2. Gates (fixed now; cannot be changed after code starts)
- Hard gates (any failure = FAILED):
  - On this PR's head, every check-run conclusion is `success`. A cancelled, skipped, or failure conclusion fails the gate.
  - The macOS check name stays `macos-latest (Python 3.11)` because `matrix.os` stays `macos-latest`.
  - The macOS job log shows the run used `macos-15-intel`.
  - For events other than `pull_request`, `runs-on` still uses `vars.SB_MACOS_RUNNER` by the same expression as master.
  - Python version, steps, and every other workflow file stay as they are. No branch-protection edit. No ledger edit.
- Measure: the Checks API list of name and conclusion for the head sha, plus the macOS job log line that names the runner image. Not a bench dataset.
- Sample-size note: one head. It proves that head's check-runs only.
- Two attempts maximum. If `macos-15-intel` is cancelled or fails for runner capacity, one later commit may switch the chosen label to the other Available Images Intel label that is not deprecated (`macos-26-intel`) and may update this card's chosen label and citation. No third attempt.

## 3. Smallest change that tests it
`.github/workflows/ci.yml`, the `runs-on` expression only, plus this card. For `github.event_name == 'pull_request'` and `matrix.os == 'macos-latest'`, `runs-on` is `macos-15-intel`. Otherwise the existing expression is unchanged, so Windows, Ubuntu, and non-pull_request macOS stay as they are.

Chosen label, read 10 Dec 2026 NZDT from the Available Images table at https://github.com/actions/runner-images/blob/main/README.md#available-images (raw file https://raw.githubusercontent.com/actions/runner-images/main/README.md). Exact table line:

```
| macOS 15<br>![Endpoint Badge](https://img.shields.io/endpoint?url=https%3A%2F%2Fgist.githubusercontent.com%2Fhosted-runners-images-bot%2F79267492faab096d04cdd25ce7014cec%2Fraw%2Fmacos-15.json) | x64 | `macos-15-large`, or `macos-15-intel` | [macOS-15] |
```

That row is under Available Images, architecture x64, and the README does not mark it deprecated. `macos-13` and `macos-14` are absent from that table, so they are not used. `macos-latest` is the arm64 row (`macos-latest`, `macos-26`) and is not used as `runs-on` for pull_request.

## 4. How it could fool us
A success recorded against a check that still queued on arm64 because the expression fell through to `matrix.os`. A cancelled or skipped macOS job counted as a pass. A renamed check that no longer matches the required check `macos-latest (Python 3.11)`. A non-pull_request path that stops reading `vars.SB_MACOS_RUNNER`.

## 5. Kill condition
After 2 attempts that still fail the macOS acquisition gate, stop and report. No ledger entry in this PR. No force-push. No amend.

## Addendum (10 Dec 2026 NZDT, owner decision)

Intel is out. Head `2869e379a05f37a8992d26667544b987e31f5fbe` was acquired on `macos-15-intel` (job labels `macos-15-intel`, image `macos-15`, platform `macosx_15_0_x86_64`) and the existing install step exited 2. `uv sync --locked --python 3.11` printed: `error: Distribution onnxruntime==1.31.1 can't be installed because it doesn't have a source distribution or wheel for the current platform` and `hint: You're on macOS (macosx_15_0_x86_64), but onnxruntime (v1.31.1) only has wheels for the following platforms: manylinux_2_28_aarch64, manylinux_2_28_x86_64, macosx_14_0_arm64, win_amd64, win_arm64`. Those log lines are on PR #138. This was not a runner-acquisition failure. The owner switched the pull_request label from `macos-15-intel` to `macos-15`. Same Python, same steps. `matrix.os` stays `macos-latest`, so the check name stays `macos-latest (Python 3.11)`. Non-pull_request events still use `vars.SB_MACOS_RUNNER` by the same first clause. The fingerprint job is expected to keep failing with `PR rewrote .github/workflows/ci.yml relative to pinned harness f25db631`. This addendum does not edit the harness or the pin.

Chosen label, re-read 10 Dec 2026 NZDT from the Available Images table at https://github.com/actions/runner-images/blob/main/README.md#available-images (raw https://raw.githubusercontent.com/actions/runner-images/main/README.md). Exact table line:

```
| macOS 15 Arm64<br>![Endpoint Badge](https://img.shields.io/endpoint?url=https%3A%2F%2Fgist.githubusercontent.com%2Fhosted-runners-images-bot%2F79267492faab096d04cdd25ce7014cec%2Fraw%2Fmacos-15-arm64.json) | arm64 | `macos-15`, or `macos-15-xlarge` | [macOS-15-arm64] |
```

That row is under Available Images, architecture arm64, and the README does not mark it deprecated. `macos-latest` is a different image. Exact macOS 26 Arm64 line from the same table:

```
| macOS 26 Arm64<br>![Endpoint Badge](https://img.shields.io/endpoint?url=https%3A%2F%2Fgist.githubusercontent.com%2Fhosted-runners-images-bot%2F79267492faab096d04cdd25ce7014cec%2Fraw%2Fmacos-26-arm64.json) | arm64 | `macos-latest`, `macos-26` or `macos-26-xlarge` | [macOS-26-arm64] |
```

So `macos-15` is a separate arm64 pool from the `macos-latest` / macOS 26 pool.
