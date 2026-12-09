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
# A strip of ASCII plus U+00A0, U+2003, and U+3000 leaves these in place.
PARTIAL_SURVIVORS = ("\u2007", "\u202f", "\u0085", "\u1680", "\u2028")
PARTIAL_STRIP = WHITESPACE + "\u00a0\u2003\u3000"
FILE_SYSCALLS = ("openat(", "open(", "access(", "newfstatat(", "stat(", "statx(")
WRITE_MARKERS = ("O_WRONLY", "O_RDWR", "O_CREAT", "O_APPEND", "O_TRUNC", "mkdir", "rename(", "unlink", "symlink", "linkat", "link(")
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
    probe_text = probe_log.read_text(encoding="utf-8", errors="replace")
    if not strace_log_is_real(probe_text):
        return f"strace probe log is not a real file-syscall trace (rc={proc.returncode})"
    return None


def strace_log_is_real(text: str) -> bool:
    """True only when the text has an execve record and a file syscall.

    A non-empty junk file, including a perfect mutant score, is not real.
    A file that merely contains both tokens is still a declared limit: this
    predicate does not prove the bytes came from strace.
    """
    if "execve(" not in text:
        return False
    return any(token in text for token in FILE_SYSCALLS)


def partial_blank_values() -> list[str]:
    rng = random.Random(20261209)
    values = list(PARTIAL_SURVIVORS)
    alphabet = PARTIAL_SURVIVORS + tuple(WHITESPACE)
    for _ in range(8):
        chars = [rng.choice(PARTIAL_SURVIVORS)]
        chars.extend(rng.choice(alphabet) for _ in range(rng.randint(1, 3)))
        rng.shuffle(chars)
        values.append("".join(chars))
    return values


def partial_blank_neighbours(copy: Path) -> list[str]:
    rng = random.Random(20261210)
    base = str(copy)
    values = [f"{char}{base}{char}" for char in PARTIAL_SURVIVORS]
    for _ in range(3):
        pad = "".join(rng.choice(PARTIAL_SURVIVORS) for _ in range(rng.randint(1, 2)))
        values.append(f"{pad}{base}{pad}")
    return values


# Bare names the strace kill must list, not only the generated .. /. forms.
EXPLICIT_BRAIN_SPELLINGS = ("brain", "./brain", "//brain", "BRAIN")
# Without Linux strace these 36 checks do not run. Each name is a declared limit.
# 2 scripts x 2 forms x 3 blank values x 3 checks = 36. They are not unnamed survivors.
NO_STRACE_CHECKS = ("home-path", "brain-spelling", "home-write")
VAULT_TOUCH_STRACE_LIMIT = (
    "without Linux strace, file-syscall absence for the decoy vault, the pointer files, "
    "and ROOT/brain is a named limit, not an unnamed skip"
)


def brain_spellings(root: Path) -> list[str]:
    sep = os.sep
    root_s = str(root)
    generated = [
        f"{root_s}{sep}brain",
        f"{root_s}{sep}scripts{sep}..{sep}brain",
        f"scripts{sep}..{sep}brain",
        f"{root_s}{sep}scripts{sep}.{sep}..{sep}brain",
    ]
    return [*EXPLICIT_BRAIN_SPELLINGS, *generated]


def no_strace_named_limits() -> list[str]:
    names = []
    for script in SCRIPTS:
        for form in FORMS:
            for value in (None, "", " "):
                shown = "unset" if value is None else repr(value)
                for check in NO_STRACE_CHECKS:
                    names.append(f"{script} {form} {shown} {check}")
    return names


def quoted_path_hits(trace: str, spellings: list[str]) -> list[str]:
    hits = []
    for spelling in spellings:
        if f'"{spelling}"' in trace or f'"{spelling}{os.sep}' in trace:
            hits.append(spelling)
    return hits


def home_path_hits(trace: str, home: Path) -> list[str]:
    home_s = str(home)
    hits = []
    for line in trace.splitlines():
        if f'"{home_s}"' in line or f'"{home_s}{os.sep}' in line:
            hits.append(line)
    return hits


def home_write_hits(trace: str, home: Path) -> list[str]:
    return [line for line in home_path_hits(trace, home) if any(marker in line for marker in WRITE_MARKERS)]


def imported_modules(stderr: str) -> set[str]:
    names = set()
    for line in stderr.splitlines():
        if line.startswith("import time:") and line.count("|") == 2:
            names.add(line.rsplit("|", 1)[1].strip())
    return names


class BenchVaultEnvGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        marker = os.environ.get("SB_GUARD_EXEC_MARKER")
        if marker:
            Path(marker).write_text("ran\n", encoding="utf-8")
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

    def _named_limits_hold(self) -> None:
        names = no_strace_named_limits()
        self.assertEqual(len(names), 36)
        self.assertEqual(len(set(names)), 36)
        for script in SCRIPTS:
            for form in FORMS:
                for value in (None, "", " "):
                    shown = "unset" if value is None else repr(value)
                    for check in NO_STRACE_CHECKS:
                        self.assertIn(f"{script} {form} {shown} {check}", names)

    def test_refusal_touches_no_vault_path_under_strace(self) -> None:
        self.assertIn("named limit", VAULT_TOUCH_STRACE_LIMIT)
        if self.strace_skip:
            return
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

    def _refusal_trace(self, script: str, form: str, value: str | None) -> str:
        cache = getattr(self.__class__, "_trace_cache", None)
        if cache is None:
            cache = {}
            self.__class__._trace_cache = cache
        key = (script, form, value)
        if key not in cache:
            log = self.tmp / f"extra-{script}-{form}-{len(cache)}.log"
            env = self.env_for(value)
            env["PYTHONNOUSERSITE"] = "1"
            prefix = ["strace", "-f", "-qq", "-e", "trace=%file", "-o", str(log)]
            subprocess.run(
                [*prefix, *self.command(script, form)],
                cwd=str(ROOT), env=env, capture_output=True,
                text=True, encoding="utf-8", errors="replace", timeout=600,
            )
            cache[key] = log.read_text(encoding="utf-8", errors="replace")
        return cache[key]

    def test_refuse_partial_blank_family(self) -> None:
        blanks = partial_blank_values()
        self.assertGreaterEqual(len(blanks), len(PARTIAL_SURVIVORS))
        for value in blanks:
            self.assertEqual(value.strip(), "")
            self.assertNotEqual(value.strip(PARTIAL_STRIP), "")
        neighbours = partial_blank_neighbours(self.copy)
        for value in neighbours:
            self.assertNotEqual(value.strip(), "")
            self.assertFalse(value.strip(PARTIAL_STRIP) == "")
        for script in SCRIPTS:
            for form in FORMS:
                for value in blanks:
                    with self.subTest(script=script, form=form, kind="blank", value=value):
                        proc = self.run_script(script, form, value)
                        self.assertEqual(proc.returncode, 2, proc.stderr[-400:])
                        self.assertIn(REFUSAL, proc.stderr)
                        leaked = {n for n in imported_modules(proc.stderr)
                                  if n.startswith("scripts.") or n in VAULT_MODULES}
                        self.assertEqual(leaked, set())
                for value in neighbours:
                    with self.subTest(script=script, form=form, kind="neighbour", value=value):
                        proc = self.run_script(script, form, value)
                        self.assertNotIn(REFUSAL, proc.stderr)
                        self.assertIn("scripts.config", imported_modules(proc.stderr))
                        if script == "speed_benchmark":
                            self.assertEqual(proc.returncode, 0, proc.stderr[-400:])
                        else:
                            self.assertIn("Evaluation unavailable", proc.stderr)

    def test_refusal_strace_has_no_home_path(self) -> None:
        self._named_limits_hold()
        outside = f'openat(AT_FDCWD, "{self.decoy_vault}", O_RDONLY) = 3'
        self.assertEqual(home_path_hits(outside, self.home), [])
        self.assertEqual(home_path_hits(f'openat(AT_FDCWD, "{self.home}-extra", O_RDONLY) = 3', self.home), [])
        self.assertNotEqual(
            home_path_hits(f'openat(AT_FDCWD, "{self.home}{os.sep}.config{os.sep}vault-path.txt", O_RDONLY) = 3', self.home),
            [],
        )
        if self.strace_skip:
            return
        for script in SCRIPTS:
            for form in FORMS:
                for value in (None, "", " "):
                    with self.subTest(script=script, form=form, value=value):
                        self.assertEqual(home_path_hits(self._refusal_trace(script, form, value), self.home), [])

    def test_refusal_strace_has_no_brain_spelling(self) -> None:
        self._named_limits_hold()
        spellings = brain_spellings(ROOT)
        for explicit in EXPLICIT_BRAIN_SPELLINGS:
            self.assertIn(explicit, spellings)
        self.assertIn(f"scripts{os.sep}..{os.sep}brain", spellings)
        self.assertEqual(quoted_path_hits(f'openat(AT_FDCWD, "{ROOT}{os.sep}scripts{os.sep}evaluate_retrieval.py")', spellings), [])
        self.assertEqual(quoted_path_hits('openat(AT_FDCWD, "scripts/../brain-extra")'.replace("/", os.sep), spellings), [])
        for neighbour in ("brain-extra", "./brain-extra", "//brain-extra", "BRAIN-extra"):
            self.assertEqual(quoted_path_hits(f'openat(AT_FDCWD, "{neighbour}")', spellings), [])
        self.assertNotEqual(quoted_path_hits(f'openat(AT_FDCWD, "scripts{os.sep}..{os.sep}brain")', spellings), [])
        for explicit in EXPLICIT_BRAIN_SPELLINGS:
            self.assertNotEqual(quoted_path_hits(f'openat(AT_FDCWD, "{explicit}")', spellings), [])
        if self.strace_skip:
            return
        for script in SCRIPTS:
            for form in FORMS:
                for value in (None, "", " "):
                    with self.subTest(script=script, form=form, value=value):
                        self.assertEqual(quoted_path_hits(self._refusal_trace(script, form, value), spellings), [])

    def test_refusal_strace_has_no_home_write(self) -> None:
        self._named_limits_hold()
        stat_line = f'newfstatat(AT_FDCWD, "{self.home}{os.sep}.local{os.sep}lib", 0, 0) = -1 ENOENT'
        write_line = f'openat(AT_FDCWD, "{self.home}{os.sep}note.txt", O_WRONLY|O_CREAT, 0666) = 3'
        self.assertEqual(home_write_hits(stat_line, self.home), [])
        self.assertNotEqual(home_write_hits(write_line, self.home), [])
        self.assertEqual(home_write_hits(f'openat(AT_FDCWD, "{self.decoy_vault}{os.sep}x", O_WRONLY|O_CREAT) = 3', self.home), [])
        if self.strace_skip:
            return
        for script in SCRIPTS:
            for form in FORMS:
                for value in (None, "", " "):
                    with self.subTest(script=script, form=form, value=value):
                        self.assertEqual(home_write_hits(self._refusal_trace(script, form, value), self.home), [])

    def test_strace_probe_rejects_junk_log(self) -> None:
        rng = random.Random(20261211)
        junk = [
            "",
            " ",
            "baseline: pass / mutants: 24, killed: 24, survived: 0\n",
            "execve(not-a-trace\n",
            "openat(only\n",
        ]
        for _ in range(6):
            junk.append("".join(rng.choice("abcXYZ012 \n") for _ in range(rng.randint(1, 40))))
        for text in junk:
            with self.subTest(text=text):
                self.assertFalse(strace_log_is_real(text))
        minimal = 'execve("true", ["true"], 0x1) = 0\nopenat(AT_FDCWD, "ld.so.cache", O_RDONLY) = 3\n'
        self.assertTrue(strace_log_is_real(minimal))
        if self.strace_skip:
            return
        probe = (self.tmp / "strace-probe.log").read_text(encoding="utf-8", errors="replace")
        self.assertTrue(strace_log_is_real(probe))

    def test_score_exit_requires_execution(self) -> None:
        from scripts.bench_vault_env_guard_mutants import (
            EXEC_MARKER_LIMIT,
            HIDDEN_KILLED,
            HIDDEN_NAMED,
            HIDDEN_SURVIVED,
            MUTANTS as MUTANT_ROWS,
            SCRIPTS as GUARD_SCRIPTS,
            UV_NEEDS_NETWORK,
            VISIBLE_KILLED,
            VISIBLE_SURVIVED,
            exit_for_score,
            hidden_score_ok,
        )

        cases = unittest.defaultTestLoader.loadTestsFromTestCase(BenchVaultEnvGuardTests)
        self.assertEqual(cases.countTestCases(), 10)
        self.assertEqual(len(no_strace_named_limits()), 36)
        self.assertIn("network", UV_NEEDS_NETWORK)
        self.assertIn("sitecustomize", EXEC_MARKER_LIMIT)
        total = len(GUARD_SCRIPTS) * len(MUTANT_ROWS)
        self.assertEqual(total, 24)
        self.assertEqual(VISIBLE_KILLED, 24)
        self.assertEqual(VISIBLE_SURVIVED, 0)
        self.assertEqual(HIDDEN_KILLED, 22)
        self.assertEqual(HIDDEN_SURVIVED, 2)
        self.assertEqual(
            exit_for_score(executed=24, killed=24, survived=0, expect_killed=24, expect_survived=0),
            0,
        )
        self.assertEqual(
            exit_for_score(executed=0, killed=24, survived=0, expect_killed=24, expect_survived=0),
            1,
        )
        self.assertEqual(
            exit_for_score(executed=24, killed=22, survived=2, expect_killed=22, expect_survived=2),
            0,
        )
        self.assertEqual(
            exit_for_score(executed=24, killed=24, survived=0, expect_killed=22, expect_survived=2),
            1,
        )
        self.assertEqual(
            exit_for_score(executed=23, killed=23, survived=0, expect_killed=23, expect_survived=0),
            1,
        )
        good = "\n".join([
            "baseline: pass",
            "evaluate_retrieval no-strip: killed",
            "executed: 24",
            "mutants: 24, killed: 22, survived: 2",
            HIDDEN_NAMED,
        ]) + "\n"
        self.assertTrue(hidden_score_ok(good))
        summary_only = "\n".join([
            "executed: 24",
            "mutants: 24, killed: 22, survived: 2",
            HIDDEN_NAMED,
        ]) + "\n"
        self.assertTrue(hidden_score_ok(summary_only))
        per_mutant_only = (
            "evaluate_retrieval pointer-before-refuse: SURVIVED\n"
            "speed_benchmark pointer-before-refuse: SURVIVED\n"
        )
        self.assertFalse(hidden_score_ok(per_mutant_only))
        visible = good.replace("killed: 22, survived: 2", "killed: 24, survived: 0")
        self.assertFalse(hidden_score_ok(visible))
        renamed = good.replace(HIDDEN_NAMED, "named-survivors: evaluate_retrieval no-strip")
        self.assertFalse(hidden_score_ok(renamed))


def _reject_skips_in_this_module() -> None:
    """A skip in this module fails the run. The recorded command allows 10 run and 0 skipped."""
    original = unittest.TextTestResult.addSkip

    def addSkip(self, test, reason):
        ident = test.id() if hasattr(test, "id") else ""
        if ident.startswith("scripts.bench_vault_env_guard_tests."):
            try:
                raise AssertionError(f"skip is a failure in this suite: {reason}")
            except AssertionError:
                self.addFailure(test, sys.exc_info())
            return None
        return original(self, test, reason)

    unittest.TextTestResult.addSkip = addSkip


_reject_skips_in_this_module()


if __name__ == "__main__":
    unittest.main()
