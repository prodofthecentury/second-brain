#!/usr/bin/env python3
"""Re-runnable mutants for the reason_bench crash-hardening diff.

Usage (from the repo root, with the repo .venv):

    .venv/bin/python buildlog/tools/crash_hardening_mutants.py

The script copies the two harness files, applies one source mutant at a time,
runs LiveCrashHardeningTests, then restores the files. Exit 0 only when every
real mutant is killed. An equivalent mutant is printed and does not fail the
run. Numbers from this command are UNVERIFIED until a second reader re-runs it.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "scripts" / "reason_bench.py"
MODELS = ROOT / "scripts" / "reason_bench_models.py"
TESTS = [
    sys.executable,
    "-m",
    "unittest",
    "scripts.reason_bench_tests.LiveCrashHardeningTests",
    "-q",
]


def _mutants() -> list[tuple[str, Path, str, str, str]]:
    b, m = BENCH, MODELS
    reopen = """        previous = self.client
        self._stop.set()
        self._stop = threading.Event()
        self.client = httpx.Client(timeout=self.timeout)
        previous.close()
"""
    rows: list[tuple[str, Path, str, str, str]] = [
        ("noop_reopen", m, reopen, "        return\n", "real"),
        ("skip_previous_close", m, "        previous.close()\n", "", "real"),
        ("skip_stop_set", m, "        self._stop.set()\n        self._stop = threading.Event()\n", "", "real"),
        ("skip_stop_reset", m, "        self._stop.set()\n        self._stop = threading.Event()\n", "        self._stop.set()\n", "real"),
        ("skip_new_client", m, "        self.client = httpx.Client(timeout=self.timeout)\n        previous.close()\n", "        previous.close()\n", "real"),
        ("reopen_default_timeout", m, reopen, reopen.replace("timeout=self.timeout", ""), "real"),
        (
            "close_then_replace_equivalent",
            m,
            reopen,
            """        previous = self.client
        self._stop.set()
        self._stop = threading.Event()
        previous.close()
        self.client = httpx.Client(timeout=self.timeout)
""",
            "equivalent",
        ),
        ("drop_watchdog_timeout", b, "worker.join(hang_timeout_s)", "worker.join()", "real"),
        ("watchdog_join_zero", b, "worker.join(hang_timeout_s)", "worker.join(0)", "real"),
        ("cleanup_join_zero", b, "worker.join(HUNG_WORKER_JOIN_S)", "worker.join(0)", "real"),
        ("cleanup_join_removed", b, "                                worker.join(HUNG_WORKER_JOIN_S)\n", "", "real"),
        ("watchdog_calls_close", b, "client.reopen()", "client.close()", "real"),
        ("delete_refuse_call", b, "    refuse_output_dir(out)\n", "", "real"),
        ("ignore_symlink", b, "        if path.is_symlink():\n            raise BenchError(\"refusing symlink --out\")\n", "", "real"),
        ("ignore_plain_file", b, "        if path.exists() and path.is_file():\n            raise BenchError(\"refusing file --out\")\n", "", "real"),
        (
            "ignore_hidden_names",
            b,
            "                names = list(path.iterdir())\n",
            "                names = [item for item in path.iterdir() if not item.name.startswith('.')]\n",
            "real",
        ),
        ("ignore_unwritable", b, "            if not os.access(path, os.W_OK | os.X_OK):\n                raise BenchError(\"refusing unwritable --out\")\n", "", "real"),
        (
            "blacklist_baseline",
            b,
            "    if not _promotable_run(payload):\n        raise BenchError(\"refusing baseline of a run that is not verified\")\n",
            "    if isinstance(payload, dict) and payload.get(\"digest_check\") == \"failed\":\n        raise BenchError(\"refusing baseline of a run that is not verified\")\n",
            "real",
        ),
        ("accept_verified_false", b, "payload.get(\"verified\") is True", "payload.get(\"verified\") is not None", "real"),
        ("drop_digest_passed_requirement", b, " and payload.get(\"digest_check\") == \"passed\"", "", "real"),
        ("drop_isinstance_guard", b, "isinstance(payload, dict) and ", "", "real"),
        (
            "json_error_uncaught",
            b,
            """    except json.JSONDecodeError as exc:
        raise BenchError(\"refusing baseline: run.json is not valid JSON\") from exc
""",
            "",
            "real",
        ),
        (
            "missing_file_falls_through",
            b,
            """    if not path.is_file():
        raise BenchError(\"refusing baseline: run.json is missing\")
""",
            "",
            "real",
        ),
        ("regex_case_sensitive", b, 'r"(?i)(?:(?:https?|unix)://\\S+', 'r"(?:(?:https?|unix)://\\S+', "real"),
        ("regex_drops_unix", b, "(?:(?:https?|unix)://\\S+", "(?:(?:https?)://\\S+", "real"),
        ("regex_drops_percent", b, r"[a-z0-9][a-z0-9_.-]*(?::|%3a)\d{1,5}", r"[a-z0-9][a-z0-9_.-]*:\d{1,5}", "real"),
        ("regex_drops_underscore", b, "[a-z0-9_.-]", "[a-z0-9.-]", "real"),
        (
            "warmup_raw",
            b,
            'raise BenchError(redact_endpoints(f"model warm-up failed: {exc}")) from exc',
            'raise BenchError(f"model warm-up failed: {exc}") from exc',
            "real",
        ),
        ("digest_text_raw", b, "cleaned = redact_endpoints(str(exc))", "cleaned = str(exc)", "real"),
        ("items_not_redacted", b, "write_jsonl(out / \"items.jsonl\", redact_obj(records))", "write_jsonl(out / \"items.jsonl\", records)", "real"),
        (
            "finished_run_before_digest_check",
            b,
            "        client.assert_digest_unchanged()\n",
            "        (out / \"run.json\").write_text(canonical_json(run) + \"\\n\", encoding=\"utf-8\")\n        client.assert_digest_unchanged()\n",
            "real",
        ),
        ("failure_writes_finished_run", b, "_write_unverified_run(out)\n        raise BenchError(_digest_failure_text(exc))", "(out / \"run.json\").write_text(canonical_json(run) + \"\\n\", encoding=\"utf-8\")\n        raise BenchError(_digest_failure_text(exc))", "real"),
    ]
    return rows


def main() -> int:
    backup = Path(tempfile.mkdtemp(prefix="sb-mutants-"))
    shutil.copy(BENCH, backup / "reason_bench.py")
    shutil.copy(MODELS, backup / "reason_bench_models.py")
    killed: list[str] = []
    survived_real: list[str] = []
    survived_eq: list[str] = []
    errors: list[str] = []

    def restore() -> None:
        shutil.copy(backup / "reason_bench.py", BENCH)
        shutil.copy(backup / "reason_bench_models.py", MODELS)

    env = os.environ.copy()
    try:
        for label, path, old, new, kind in _mutants():
            restore()
            text = path.read_text(encoding="utf-8")
            count = text.count(old)
            if count != 1:
                errors.append(f"{label} count={count}")
                print(f"ERROR {label} count={count}")
                continue
            path.write_text(text.replace(old, new, 1), encoding="utf-8")
            try:
                proc = subprocess.run(TESTS, cwd=ROOT, env=env, text=True, capture_output=True, timeout=30)
                rc = proc.returncode
            except subprocess.TimeoutExpired:
                rc = 99
            if rc == 0:
                if kind == "equivalent":
                    survived_eq.append(label)
                    print(f"EQUIVALENT {label}")
                else:
                    survived_real.append(label)
                    print(f"SURVIVED {label}")
            else:
                killed.append(label)
                print(f"KILLED {label}")
    finally:
        restore()
        shutil.rmtree(backup, ignore_errors=True)
    total = len(_mutants())
    print(f"killed {len(killed)} real_survivors {len(survived_real)} equivalent {len(survived_eq)} errors {len(errors)} total {total}")
    if survived_real or errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
