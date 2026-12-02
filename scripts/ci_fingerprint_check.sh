#!/bin/bash
# Fingerprint gate. Run the copy from the pinned harness, not the pull request.
# The pin is the Actions variable PINNED_HARNESS_SHA, or .github/harness-pin on
# the base ref. It is not a line inside ci.yml. A missing pin fails closed.
set -euo pipefail
export GIT_NO_REPLACE_OBJECTS=1
if ! command -v bwrap >/dev/null 2>&1; then
  sudo apt-get update -qq && sudo apt-get install -y -qq bubblewrap
fi

base_ref="${1:?base ref, for example origin/cursor/reason-core-2e0f}"
workspace="$(pwd)"

pin="${PINNED_HARNESS_SHA:-}"
if [ -z "$pin" ]; then
  pin="$(git show "${base_ref}:.github/harness-pin" 2>/dev/null | tr -d '[:space:]' || true)"
fi
if ! printf '%s' "$pin" | grep -Eq '^[0-9a-f]{40}$'; then
  echo "owner has not set PINNED_HARNESS_SHA for ${base_ref}; fail closed" >&2
  exit 2
fi
if ! git cat-file -e "${pin}^{commit}" 2>/dev/null; then
  echo "pinned harness ${pin} is not in this repository; fail closed" >&2
  exit 2
fi

protected=(
  scripts/ci_fingerprint_check.sh
  .github/workflows/ci.yml
  .github/owner-signing-fingerprint
  bench/reasoning/recall-floor.json
)
if git cat-file -e "${pin}:.github/owner-signing-key.asc" 2>/dev/null; then
  protected+=(".github/owner-signing-key.asc")
fi
while IFS= read -r path; do
  protected+=("$path")
done < <(git ls-tree -r --name-only "$pin" | grep -E '^scripts/reason_bench.*\.py$' || true)

for path in "${protected[@]}"; do
  if ! git cat-file -e "${pin}:${path}" 2>/dev/null; then
    echo "pinned harness ${pin} has no ${path}; fail closed" >&2
    exit 2
  fi
  if [ ! -f "$workspace/$path" ]; then
    echo "PR removed ${path} relative to pinned harness ${pin}" >&2
    exit 1
  fi
  recorded="$(git rev-parse "${pin}:${path}")"
  current="$(git hash-object "$workspace/$path")"
  if [ "$current" != "$recorded" ]; then
    echo "PR rewrote ${path} relative to pinned harness ${pin}" >&2
    exit 1
  fi
done

dest="${RUNNER_TEMP:-/tmp}/pinned-harness-$$"
rm -rf "$dest"
mkdir -p "$dest"
git archive "$pin" | tar -x -C "$dest"
# Import only the pinned owner key, when the pin publishes one. Never import the PR keyring.
owner_key="$(git show "${pin}:.github/owner-signing-key.asc" 2>/dev/null || true)"
if [ -n "$owner_key" ]; then
  export GNUPGHOME="${RUNNER_TEMP:-/tmp}/pinned-owner-gpg"
  rm -rf "$GNUPGHOME"
  mkdir -p "$GNUPGHOME"
  chmod 700 "$GNUPGHOME"
  printf '%s\n' "$owner_key" | gpg --batch --import
fi
# Fresh environment from the pinned lockfile. Removed when this script exits.
venv="$(mktemp -d)"
cleanup() { rm -rf "$dest" "$venv"; }
trap cleanup EXIT
export UV_PROJECT_ENVIRONMENT="$venv"
uv sync --frozen --extra math --project "$dest"
# The scorer must not import a copy of the engine. The worker loads the pull-request engine.
rm -f "$dest/scripts/reason_engine.py"
cd "$dest"
uv run --frozen --project "$dest" python -c '
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from scripts.reason_bench import gate_main
raise SystemExit(gate_main(Path(sys.argv[1]), sys.argv[2], sys.argv[3]))
' "$workspace" "$base_ref" "$pin"
