"""Fail-closed BRAIN_VAULT_DIR guard for evaluate_retrieval.py and speed_benchmark.py.

Run from test_all.py. Stdlib unittest only. Every child process gets decoy
HOME / XDG / LOCALAPPDATA / BRAIN_SECURITY_STATE_DIR folders whose vault-path.txt
points at a decoy vault, so even a broken guard can only reach the decoy.
SB_GUARD_TEST_ROOT points the suite at another checkout (used by the mutant runner).
"""

from __future__ import annotations

import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SB_GUARD_TEST_ROOT") or Path(__file__).resolve().parents[1])
SCRIPTS = ("evaluate_retrieval", "speed_benchmark")
FORMS = ("path", "module")
REFUSAL = "Refusing to run: BRAIN_VAULT_DIR is unset or blank"
WHITESPACE = " \t\n\r\x0b\x0c"
UNICODE_BLANK = ("\u00a0", "\u2003", "\u3000")  # str.strip() == ""; U+200B is not blank
VAULT_MODULES = {"config", "job_queue", "ollama_utils"}
POINTER = "vault-path.txt"


def refuse_values() -> list[str | None]:
    rng = random.Random(20261209)
    values: list[str | None] = [None, "", *WHITESPACE, *UNICODE_BLANK]
    for _ in range(8):
        values.append("".join(rng.choice(WHITESPACE) for _ in range(rng.randint(2, 4))))
    return values


def linux_strace_skip_reason(probe_log: Path) -> str | None:
    # Git-for-Windows ships a Cygwin strace.exe: present on PATH, but it does not write -o.
    if not sys.platform.startswith("linux"):
        return f"sys.platform={sys.platform!r} is not Linux; a strace on PATH is not Linux strace (no -o log)"
    if shutil.which("strace") is None:
        return "strace not installed: G3 zero-touch is not run here (card CI gap)"
    try:
        proc = subprocess.run(
            ["strace", "-f", "-qq", "-e", "trace=%file", "-o", str(probe_log), "true"],
            capture_output=True, text=True, timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"strace probe failed ({exc})"
    if not probe_log.is_file() or probe_log.stat().st_size == 0:
        return f"strace probe did not produce the -o log (rc={proc.returncode})"
    return None


def imported_modules(stderr: str) -> set[str]:
    names = set()
    for line in stderr.splitlines():
        if line.startswith("import time:") and line.count("|") == 2:
            names.add(line.rsplit("|", 1)[1].strip())
    return names


class BenchVaultEnvGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = Path(tempfile.mkdtemp(prefix="sb-guard-test-")).resolve()
        cls.decoy_vault = cls.tmp / "decoy-parent" / "decoy-vault"
        (cls.decoy_vault / "2-atoms").mkdir(parents=True)
        cls.state = cls.tmp / "decoy-state"
        cls.state.mkdir()
        (cls.state / "vault-path.txt").write_text(str(cls.decoy_vault) + "\n", encoding="utf-8")
        cls.home = cls.tmp / "decoy-home"
        cls.xdg_state = cls.tmp / "decoy-xdg-state"
        cls.xdg_data = cls.tmp / "decoy-xdg-data"
        cls.localappdata = cls.tmp / "decoy-localappdata"
        for path in (cls.home, cls.xdg_state, cls.xdg_data, cls.localappdata):
            path.mkdir()
        cls.copy = cls.tmp / "vault-copy"
        cls.copy.mkdir()
        cls.spaced = cls.tmp / "vault copy spaced"
        cls.spaced.mkdir()
        cls.strace_skip = linux_strace_skip_reason(cls.tmp / "strace-probe.log")

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def env_for(self, value: str | None) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("BRAIN_")}
        env.update(
            HOME=str(self.home),
            USERPROFILE=str(self.home),
            XDG_STATE_HOME=str(self.xdg_state),
            XDG_DATA_HOME=str(self.xdg_data),
            LOCALAPPDATA=str(self.localappdata),
            APPDATA=str(self.home / "AppData" / "Roaming"),
            BRAIN_SECURITY_STATE_DIR=str(self.state),
            PYTHONIOENCODING="utf-8",
        )
        if value is not None:
            env["BRAIN_VAULT_DIR"] = value
        return env

    def command(self, script: str, form: str) -> list[str]:
        target = [str(ROOT / "scripts" / f"{script}.py")] if form == "path" else ["-m", f"scripts.{script}"]
        return [sys.executable, "-X", "importtime", *target]

    def run_script(self, script: str, form: str, value: str | None, prefix: list[str] | None = None):
        return subprocess.run(
            [*(prefix or []), *self.command(script, form)],
            cwd=str(ROOT), env=self.env_for(value), capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=600,
        )

    def test_refuse_family_unset_empty_whitespace(self) -> None:
        for script in SCRIPTS:
            for form in FORMS:
                for value in refuse_values():
                    with self.subTest(script=script, form=form, value=value):
                        if value is not None:
                            self.assertEqual(value.strip(), "")
                        proc = self.run_script(script, form, value)
                        self.assertEqual(proc.returncode, 2, proc.stderr[-400:])
                        self.assertIn(REFUSAL, proc.stderr)
                        self.assertEqual(proc.stdout, "")
                        leaked = {n for n in imported_modules(proc.stderr)
                                  if n.startswith("scripts.") or n in VAULT_MODULES}
                        self.assertEqual(leaked, set())

    def test_must_not_fire_neighbours(self) -> None:
        values = (str(self.copy), f" {self.copy}\t", str(self.spaced))
        for script in SCRIPTS:
            for form in FORMS:
                for value in values:
                    with self.subTest(script=script, form=form, value=value):
                        proc = self.run_script(script, form, value)
                        self.assertNotIn(REFUSAL, proc.stderr)
                        self.assertIn("scripts.config", imported_modules(proc.stderr))
                        if script == "speed_benchmark":
                            self.assertEqual(proc.returncode, 0, proc.stderr[-400:])
                            self.assertIn('"jobs_claimed": 50', proc.stdout)
                        else:
                            self.assertIn("Evaluation unavailable", proc.stderr)

    def test_plain_import_does_not_refuse(self) -> None:
        for script in SCRIPTS:
            with self.subTest(script=script):
                proc = subprocess.run(
                    [sys.executable, "-c", f"import scripts.{script}"],
                    cwd=str(ROOT), env=self.env_for(None), capture_output=True, text=True, timeout=600,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr[-400:])
                self.assertNotIn(REFUSAL, proc.stderr)

    def test_refusal_touches_no_vault_path_under_strace(self) -> None:
        if self.strace_skip:
            self.skipTest(self.strace_skip)
        h = self.home
        forbidden = [
            self.decoy_vault, self.decoy_vault.parent, self.state, self.state / POINTER,
            self.xdg_state, self.xdg_data, self.localappdata, ROOT / "brain",
            h / ".second_brain", h / ".second_brain" / POINTER,
            h / ".local" / "state" / "SecondBrain" / "security" / POINTER,
            h / ".local" / "share" / "second-brain",
            h / "AppData" / "Roaming", h / "AppData" / "Roaming" / "SecondBrain" / "security" / POINTER,
            h / "AppData" / "Local", h / "AppData" / "Local" / "SecondBrain" / "security" / POINTER,
            h / "AppData" / "Local" / "SecondBrain" / "brain",
        ]
        home_dot = f'"{h}{os.sep}.second_brain'
        for script in SCRIPTS:
            for form in FORMS:
                for value in (None, "", " "):
                    with self.subTest(script=script, form=form, value=value):
                        log = self.tmp / f"strace-{script}-{form}.log"
                        prefix = ["strace", "-f", "-qq", "-e", "trace=%file", "-o", str(log)]
                        self.run_script(script, form, value, prefix=prefix)
                        trace = log.read_text(encoding="utf-8", errors="replace")
                        hits = [str(p) for p in forbidden if f'"{p}"' in trace or f'"{p}{os.sep}' in trace]
                        if home_dot in trace:
                            hits.append(str(h / ".second_brain*"))
                        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
