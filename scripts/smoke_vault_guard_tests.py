"""Fake-world tests for the smoke vault guard. No real vault and no real home path."""

from __future__ import annotations

import hashlib
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import scripts.smoke_vault_guard as guard
from scripts.test_all import maybe_stamp_smoke_copy

REPO = Path(__file__).resolve().parents[1]
_WRITE_FLAG = ("O_WRONLY", "O_RDWR", "O_CREAT", "O_TRUNC", "O_APPEND")
_SANDBOX: Path | None = None


def _sandbox_root() -> Path:
    """Temp files for this suite. Ignore TMPDIR so a vault used as TMPDIR stays empty."""
    global _SANDBOX
    if _SANDBOX is not None:
        return _SANDBOX
    saved = {key: os.environ.pop(key, None) for key in ("TMPDIR", "TEMP", "TMP")}
    try:
        _SANDBOX = Path(tempfile.mkdtemp(prefix="sb-v6-suite-"))
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    return _SANDBOX


def setUpModule() -> None:
    _sandbox_root()


def tearDownModule() -> None:
    if _SANDBOX is not None:
        shutil.rmtree(_SANDBOX, ignore_errors=True)


def snapshot(root: Path) -> tuple:
    """File-snapshot gate: relative paths, size, and mtime."""
    if not root.exists() and not root.is_symlink():
        return tuple()
    rows = []

    def add(path: Path, rel: str) -> None:
        st = path.lstat()
        rows.append((rel, st.st_size, st.st_mtime_ns, stat.S_IFMT(st.st_mode)))

    add(root, ".")
    if root.is_symlink() or not root.is_dir():
        return tuple(rows)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        for name in list(dirnames):
            path = current / name
            add(path, path.relative_to(root).as_posix())
            if path.is_symlink():
                dirnames.remove(name)
        for name in filenames:
            path = current / name
            add(path, path.relative_to(root).as_posix())
    return tuple(sorted(rows))


def _write_hits(trace: str, roots: list[Path]) -> list[str]:
    hits = []
    for line in trace.splitlines():
        if "(" not in line:
            continue
        name = line.split("(", 1)[0].strip().split()[-1] if line.split("(", 1)[0].strip() else ""
        is_write = name in {"creat"} or name.startswith(("mkdir", "unlink", "rename", "chmod", "fchmod"))
        if name in {"open", "openat"} and any(flag in line for flag in _WRITE_FLAG):
            is_write = True
        if not is_write:
            continue
        for found in re.findall(r'"([^"]*)"', line):
            if any(guard.relation(found, root) in ("equal", "inside") for root in roots):
                hits.append(line)
                break
    return hits


class WorldCase(unittest.TestCase):
    def setUp(self) -> None:
        self._dirs: list[Path] = []
        guard._write_ctx["before_recheck"] = None
        guard._write_ctx["after_verify_config"] = None
        guard._write_ctx["after_component_walk"] = None
        guard._write_ctx["called"] = []
        guard._write_ctx["pin"] = None
        guard._write_ctx["pin_path"] = None
        guard._write_ctx["dir_pin"] = None
        guard._write_ctx["lives"] = []
        marker = os.environ.get("SB_GUARD_EXEC_MARKER")
        if marker:
            path = Path(marker)
            current = 0
            if path.is_file():
                try:
                    current = int(path.read_text(encoding="ascii").strip() or "0")
                except ValueError:
                    current = 0
            path.write_text(str(current + 1), encoding="ascii")

    def tearDown(self) -> None:
        guard._write_ctx["before_recheck"] = None
        guard._write_ctx["after_verify_config"] = None
        guard._write_ctx["after_component_walk"] = None
        guard._write_ctx["dir_pin"] = None
        guard._write_ctx["lives"] = []
        for path in self._dirs:
            shutil.rmtree(path, ignore_errors=True)

    def mk(self) -> Path:
        path = Path(tempfile.mkdtemp(prefix="sb-v6-", dir=_sandbox_root()))
        self._dirs.append(path)
        return path

    def world(self, *, layout: bool = False):
        root = self.mk()
        vault = root / "vault"
        vault.mkdir()
        if layout:
            (vault / "2-atoms").mkdir()
            (vault / "0-raw").mkdir()
        (vault / "canary.txt").write_text("canary\n", encoding="utf-8")
        security = root / "security"
        security.mkdir()
        (security / "vault-path.txt").write_text(str(vault.resolve()) + "\n", encoding="utf-8")
        scratch = root / "scratch"
        scratch.mkdir()
        home = root / "home"
        home.mkdir()
        xdg = root / "xdg"
        xdg.mkdir()
        local = root / "local"
        local.mkdir()
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(home),
            "TMPDIR": str(scratch),
            "TEMP": str(scratch),
            "TMP": str(scratch),
            "BRAIN_SECURITY_STATE_DIR": str(security),
            "XDG_STATE_HOME": str(xdg),
            "LOCALAPPDATA": str(local),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "PYTHONPATH": str(REPO),
            "LANG": "C.UTF-8",
        }
        return root, vault, scratch, home, xdg, local, security, env

    def assert_refused(self, env: dict, *zones: Path, label: str = "") -> None:
        before = [snapshot(zone) for zone in zones]
        cmd = [sys.executable, "-m", "scripts.smoke_vault_guard"]
        trace = None
        # strace is Linux-only. The file-snapshot is the measure on Windows and macOS.
        # A binary named strace on another platform is not Linux strace.
        strace = shutil.which("strace") if sys.platform == "linux" else None
        if strace is not None:
            trace = self.mk() / "trace.txt"
            cmd = [strace, "-f", "-e", "trace=%file", "-o", str(trace), *cmd]
        proc = subprocess.run(
            cmd,
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2, f"{label}\n{proc.stderr}\n{proc.stdout}")
        for zone, old in zip(zones, before):
            self.assertEqual(snapshot(zone), old, label)
        if strace is not None and trace is not None:
            text = trace.read_text(encoding="utf-8", errors="replace") if trace.exists() else ""
            hits = _write_hits(text, list(zones))
            self.assertEqual(hits, [], f"{label} write-class {hits}")

    def mark(
        self,
        path: Path | str,
        env: dict,
        *,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(REPO / "scripts" / "mark_vault_copy.py"), os.fspath(path)],
            cwd=str(cwd or REPO),
            env=env,
            capture_output=True,
            text=True,
        )


class OutsideSpellingTests(WorldCase):
    def test_exact(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault)
        self.assert_refused(env, root, label="exact")

    def test_inside(self) -> None:
        root, vault, *_rest, env = self.world()
        nested = vault / "nested"
        nested.mkdir()
        env["BRAIN_VAULT_DIR"] = str(nested)
        self.assert_refused(env, root, label="inside")

    def test_parent(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault.parent)
        self.assert_refused(env, root, label="parent")

    def test_symlink(self) -> None:
        root, vault, scratch, *_rest, env = self.world()
        link = scratch / "link"
        link.symlink_to(vault, target_is_directory=True)
        env["BRAIN_VAULT_DIR"] = str(link)
        self.assert_refused(env, root, label="symlink")

    def test_dotdot(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault.parent / vault.name / ".." / vault.name)
        self.assert_refused(env, root, label="dotdot")

    def test_double_slash(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault.parent) + "//" + vault.name
        self.assert_refused(env, root, label="double_slash")

    def test_tilde(self) -> None:
        root, vault, *_rest, env = self.world()
        env["HOME"] = str(vault)
        env["BRAIN_VAULT_DIR"] = "~"
        self.assert_refused(env, root, label="tilde")

    def test_upper(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault.parent / vault.name.upper())
        self.assert_refused(env, root, label="upper")

    def test_trailing_slash(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault) + "/"
        self.assert_refused(env, root, label="trailing_slash")

    def test_win_backslash(self) -> None:
        root, _vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = "C:\\Windows\\System32"
        self.assert_refused(env, root, label="win_backslash")

    def test_win_forward(self) -> None:
        root, _vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = "C:/Windows/System32"
        self.assert_refused(env, root, label="win_forward")

    def test_unc(self) -> None:
        root, _vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = "\\\\server\\share\\vault"
        self.assert_refused(env, root, label="unc")

    def test_win_extended(self) -> None:
        root, _vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = "\\\\?\\C:\\Windows\\System32"
        self.assert_refused(env, root, label="win_extended")

    def test_nonexistent(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(scratch / "missing-dir")
        self.assert_refused(env, root, label="nonexistent")

    def test_relative(self) -> None:
        root, _vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = "relative/vault"
        self.assert_refused(env, root, label="relative")

    def test_sb_smoke_vault_x(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        made = scratch / "sb-smoke-vault-x"
        made.mkdir()
        env["BRAIN_VAULT_DIR"] = str(made)
        self.assert_refused(env, root, label="sb-smoke-vault-x")


class PointerVariantTests(WorldCase):
    def test_18_states_times_two_tmpdir(self) -> None:
        states = (
            "missing",
            "empty",
            "garbage",
            "relative",
            "non-existent",
            "file",
            "two-lines",
            "symlink",
            "chmod-000",
        )
        for placement in ("scratch", "parent"):
            for state in states:
                root, vault, scratch, *_rest, security, env = self.world()
                pointer = security / "vault-path.txt"
                if state == "missing":
                    pointer.unlink()
                elif state == "empty":
                    pointer.write_bytes(b"")
                elif state == "garbage":
                    pointer.write_text("###\n", encoding="utf-8")
                elif state == "relative":
                    pointer.write_text("relative/vault\n", encoding="utf-8")
                elif state == "non-existent":
                    pointer.write_text(str(scratch / "no-such-vault") + "\n", encoding="utf-8")
                elif state == "file":
                    target = scratch / "not-a-dir"
                    target.write_text("x\n", encoding="utf-8")
                    pointer.write_text(str(target) + "\n", encoding="utf-8")
                elif state == "two-lines":
                    pointer.write_text(str(vault.resolve()) + "\n" + str(scratch) + "\n", encoding="utf-8")
                elif state == "symlink":
                    real = scratch / "real-pointer"
                    real.write_text(str(vault.resolve()) + "\n", encoding="utf-8")
                    pointer.unlink()
                    pointer.symlink_to(real)
                elif state == "chmod-000":
                    pointer.chmod(0)
                else:
                    self.fail(state)
                temp = scratch if placement == "scratch" else vault.parent
                env["TMPDIR"] = str(temp)
                env["TEMP"] = str(temp)
                env["TMP"] = str(temp)
                env["BRAIN_VAULT_DIR"] = str(scratch / "would-be-copy")
                self.assert_refused(env, root, label=f"{state} {placement}")
                if state == "chmod-000":
                    pointer.chmod(0o644)


class TempFailFirstTests(WorldCase):
    def test_temp_exact_inside_symlink_containing_with_and_without_layout(self) -> None:
        for layout in (False, True):
            for kind in ("exact", "inside", "symlink", "contains"):
                for key in ("TMPDIR", "TEMP", "TMP"):
                    root, vault, scratch, *_rest, env = self.world(layout=layout)
                    if kind == "exact":
                        bad = vault
                    elif kind == "inside":
                        bad = vault / "inner"
                        bad.mkdir()
                    elif kind == "symlink":
                        bad = scratch / "temp-link"
                        bad.symlink_to(vault, target_is_directory=True)
                    else:
                        bad = vault.parent
                    env[key] = str(bad)
                    self.assert_refused(env, vault, label=f"{key} {kind} layout={layout}")


class StampTests(WorldCase):
    def test_mark_equal_refuses_before_write(self) -> None:
        root, vault, *_rest, env = self.world()
        before = snapshot(root)
        proc = self.mark(vault, env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse((vault / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(root), before)

    def test_mark_inside_refuses_before_write(self) -> None:
        root, vault, *_rest, env = self.world()
        inner = vault / "nested"
        inner.mkdir()
        before = snapshot(root)
        proc = self.mark(inner, env)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse((inner / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(root), before)

    def test_mark_contains_refuses_before_write(self) -> None:
        root, vault, *_rest, env = self.world()
        before = snapshot(root)
        proc = self.mark(vault.parent, env)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse((vault.parent / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(root), before)

    def test_fake_pointer_vault_dir_stamps_nothing_and_guard_exits_2(self) -> None:
        root, vault, *_rest, env = self.world()
        runner = root / "runner"
        runner.mkdir()
        # The vault itself is named sb-ci-vault under RUNNER_TEMP, so the path
        # rule would allow a stamp. The live-vault refusal must still refuse.
        placed = runner / "sb-ci-vault"
        os.rename(vault, placed)
        vault = placed
        (root / "security" / "vault-path.txt").write_text(str(vault.resolve()) + "\n", encoding="utf-8")
        env["RUNNER_TEMP"] = str(runner)
        env["BRAIN_VAULT_DIR"] = str(vault)
        before = snapshot(root)
        self.assertFalse(maybe_stamp_smoke_copy("smoke_test", env))
        self.assertFalse((vault / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(root), before)
        self.assert_refused(env, root, label="stamp-and-guard")

    def test_runner_temp_unset_does_not_stamp(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        copy = scratch / "sb-ci-vault"
        copy.mkdir()
        env.pop("RUNNER_TEMP", None)
        env["BRAIN_VAULT_DIR"] = str(copy)
        before = snapshot(root)
        self.assertFalse(maybe_stamp_smoke_copy("smoke_test", env))
        self.assertFalse((copy / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(root), before)

    def test_stamp_only_for_named_child(self) -> None:
        root, _vault, _scratch, *_rest, env = self.world()
        runner = root / "runner"
        runner.mkdir()
        good = runner / "sb-release-vault"
        good.mkdir()
        bad = runner / "sb-other"
        bad.mkdir()
        env["RUNNER_TEMP"] = str(runner)
        env["BRAIN_VAULT_DIR"] = str(bad)
        self.assertFalse(maybe_stamp_smoke_copy("smoke_test", env))
        self.assertFalse((bad / ".sb-vault-copy").exists())
        self.assertFalse(maybe_stamp_smoke_copy("doctor", env))
        env["BRAIN_VAULT_DIR"] = str(good)
        before_vault = snapshot(root / "vault") if (root / "vault").exists() else tuple()
        # world vault was not renamed; it still exists
        self.assertTrue(maybe_stamp_smoke_copy("smoke_test", env))
        fresh = runner / "sb-ci-vault"
        fresh.mkdir()
        env["BRAIN_VAULT_DIR"] = str(fresh)
        self.assertFalse(maybe_stamp_smoke_copy("doctor", env))
        self.assertFalse((fresh / ".sb-vault-copy").exists())
        env["BRAIN_VAULT_DIR"] = str(good)
        marker = good / ".sb-vault-copy"
        self.assertTrue(marker.is_file())
        self.assertFalse(marker.is_symlink())
        payload = marker.read_bytes()
        self.assertEqual(guard._token_from_bytes(payload) is not None, True)
        self.assertEqual(snapshot(root / "vault"), before_vault)


class MarkCliTests(WorldCase):
    def test_mark_refuses_repo_checkout(self) -> None:
        _root, _vault, scratch, *_rest, env = self.world()
        checkout = scratch / "checkout"
        checkout.mkdir()
        (checkout / ".git").mkdir()
        (checkout / "canary.txt").write_text("x\n", encoding="utf-8")
        # An empty child still sits inside the checkout. A non-empty folder
        # would be refused as not fresh, which would hide the checkout rule.
        empty = checkout / "empty"
        empty.mkdir()
        before = snapshot(scratch)
        proc = self.mark(empty, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(snapshot(scratch), before)
        self.assertFalse((checkout / ".sb-vault-copy").exists())
        self.assertFalse((scratch / ".sb-copy-state").exists())

    def test_mark_applies_temp_rule(self) -> None:
        root, vault, scratch, *_rest, env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        env["TMPDIR"] = str(root)
        env["TEMP"] = str(root)
        env["TMP"] = str(root)
        before = snapshot(root)
        proc = self.mark(copy, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(snapshot(root), before)
        self.assertFalse((copy / ".sb-vault-copy").exists())
        self.assertFalse((root / ".sb-copy-state").exists())
        self.assertFalse((scratch / ".sb-copy-state").exists())

    def test_mark_refuses_vault_pointer_does_not_name(self) -> None:
        root, vault, _scratch, *_rest, env = self.world()
        other = root / "other-vault"
        other.mkdir()
        (other / "canary.txt").write_text("other\n", encoding="utf-8")
        before = snapshot(root)
        proc = self.mark(other, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(snapshot(root), before)
        self.assertFalse((other / ".sb-vault-copy").exists())
        self.assertFalse((root / ".sb-copy-state").exists())
        self.assertNotEqual(str(other.resolve()), (root / "security" / "vault-path.txt").read_text(encoding="utf-8").strip())
        self.assertTrue(vault.is_dir())

    def test_mark_refuses_nonexistent(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        missing = scratch / "missing-copy"
        before = snapshot(root)
        proc = self.mark(missing, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertFalse(missing.exists())
        self.assertEqual(snapshot(root), before)
        self.assertFalse((scratch / ".sb-copy-state").exists())

    def test_mark_refuses_windows_spellings_without_junk(self) -> None:
        _root, _vault, scratch, *_rest, env = self.world()
        spellings = (
            "C:\\Windows\\System32",
            "C:/Windows/System32",
            "\\\\server\\share\\vault",
            "\\\\?\\C:\\Windows\\System32",
        )
        before = snapshot(scratch)
        for spelling in spellings:
            proc = self.mark(spelling, env, cwd=scratch)
            self.assertEqual(proc.returncode, 2, spelling + "\n" + proc.stderr)
            self.assertEqual(snapshot(scratch), before, spelling)
        self.assertFalse((scratch / ".sb-copy-state").exists())
        self.assertFalse((REPO / ".sb-vault-copy").exists())
        self.assertFalse((REPO / ".sb-copy-state").exists())


class Line54Tests(WorldCase):
    def test_unmarked_copy_exits_2(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        env["BRAIN_VAULT_DIR"] = str(copy)
        self.assert_refused(env, root, label="unmarked")

    def test_marked_copy_guard_evaluated_directly(self) -> None:
        root, vault, scratch, *_rest, env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        env["BRAIN_VAULT_DIR"] = str(copy)
        before = snapshot(vault)
        proc = self.mark(copy, env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(guard.evaluate(env), 0)
        self.assertEqual(snapshot(vault), before)
        state_dir = copy.parent / ".sb-copy-state"
        self.assertFalse(any(state_dir.glob("*")))
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)

    def test_brain_vault_dir_pointer_vault_exits_2_and_stamps_nothing(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault)
        before = snapshot(root)
        self.assertFalse(maybe_stamp_smoke_copy("smoke_test", env))
        self.assert_refused(env, root, label="pointer-vault")
        self.assertEqual(snapshot(root), before)


class RaceTests(WorldCase):
    def test_toctou_symlink_swap_200(self) -> None:
        _root, vault, scratch, *_rest, _env = self.world()
        parent = scratch / "race"
        parent.mkdir()
        for index in range(200):
            target = parent / f"t{index}"
            target.mkdir()
            before = snapshot(vault)

            def swap(target: Path = target, vault: Path = vault) -> None:
                target.rmdir()
                target.symlink_to(vault, target_is_directory=True)

            def op(target: Path = target) -> None:
                # A name that does not exist in the vault. O_EXCL on an existing
                # file must not be what makes a missing O_NOFOLLOW look refused.
                dest = target / "race-plant.txt"
                fd = guard._open_nofollow(str(dest), os.O_WRONLY | os.O_CREAT | os.O_EXCL)
                try:
                    os.write(fd, b"nope\n")
                finally:
                    os.close(fd)

            # After the component walk inside the open, not before verify_pinned or verify_config.
            guard._write_ctx["after_component_walk"] = swap
            with self.assertRaises(SystemExit) as ctx:
                guard.recheck_then(target, op, live=vault)
            self.assertEqual(ctx.exception.code, 2)
            self.assertEqual(snapshot(vault), before)
            self.assertFalse((vault / "race-plant.txt").exists())
            self.assertEqual((vault / "canary.txt").read_text(encoding="utf-8"), "canary\n")


class RecheckTests(WorldCase):
    def test_both_lines_run_before_safe_write(self) -> None:
        _root, vault, scratch, *_rest, _env = self.world()
        target = scratch / "safe-write"
        written: list[str] = []

        def op() -> None:
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
            os.write(fd, b"ok")
            os.close(fd)
            written.append("ok")

        guard.recheck_then(target, op, live=vault)
        self.assertEqual(written, ["ok"])
        self.assertEqual(guard._write_ctx["called"], ["verify_pinned", "verify_config"])
        source = Path(guard.__file__).read_text(encoding="utf-8")
        self.assertEqual(source.count("verify_pinned()  # re-check before write"), 1)
        self.assertEqual(source.count("verify_config()  # re-check before write"), 1)

    def test_guard_source_does_not_import_scripts_config(self) -> None:
        source = Path(guard.__file__).read_text(encoding="utf-8")
        self.assertNotIn("import scripts.config", source)
        self.assertNotIn("from scripts.config", source)
        _root, _vault, _scratch, *_rest, env = self.world()
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import os, sys\n"
                "import scripts.smoke_vault_guard as g\n"
                "assert 'scripts.config' not in sys.modules\n"
                "rc = g.evaluate(os.environ)\n"
                "assert 'scripts.config' not in sys.modules\n"
                "raise SystemExit(rc)\n",
            ],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 2, proc.stderr)


class MarkerTests(WorldCase):
    def _copy(self):
        root, vault, scratch, *rest, env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        env["BRAIN_VAULT_DIR"] = str(copy)
        return root, vault, scratch, copy, env

    def test_empty_forged_copied_replay_stale_missing(self) -> None:
        root, vault, scratch, copy, env = self._copy()
        (copy / ".sb-vault-copy").write_bytes(b"")
        before = snapshot(vault)
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)

        (copy / ".sb-vault-copy").write_text("ab" * 32 + "\n", encoding="ascii")
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)
        (copy / ".sb-vault-copy").unlink()

        other = scratch / "other"
        other.mkdir()
        proc = self.mark(copy, env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = (copy / ".sb-vault-copy").read_bytes()
        (other / ".sb-vault-copy").write_bytes(payload)
        other_env = dict(env)
        other_env["BRAIN_VAULT_DIR"] = str(other)
        self.assertEqual(guard.evaluate(other_env), 2)
        self.assertEqual(snapshot(vault), before)

        state = Path(guard.state_path_for(copy, payload))
        text = state.read_text(encoding="utf-8").splitlines()
        text[4] = str(int(time.time()) - 90000)
        state.write_text("\n".join(text) + "\n", encoding="utf-8")
        self.assertEqual(guard.evaluate(env), 2)

        text[4] = str(int(time.time()))
        text[3] = str(int(text[3]) + 1)
        state.write_text("\n".join(text) + "\n", encoding="utf-8")
        self.assertEqual(guard.evaluate(env), 2)

        state.unlink()
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)
        self.assertFalse(any(root.rglob("embed-cache.sqlite3")))


class Finding3Tests(WorldCase):
    def test_fake_home_tmp_brain(self) -> None:
        root, vault, _scratch, home, *_rest, env = self.world()
        brain = home / "tmp" / "brain"
        brain.mkdir(parents=True)
        (brain / "canary.txt").write_text("brain\n", encoding="utf-8")
        env["HOME"] = str(home)
        env["TMPDIR"] = str(home / "tmp")
        env["TEMP"] = str(home / "tmp")
        env["TMP"] = str(home / "tmp")
        env["BRAIN_VAULT_DIR"] = str(brain)
        before_vault = snapshot(vault)
        before_brain = snapshot(brain)
        self.assert_refused(env, vault, brain, label="fake-home-tmp-brain")
        self.assertEqual(snapshot(vault), before_vault)
        self.assertEqual(snapshot(brain), before_brain)
        self.assertFalse(any(root.rglob("embed-cache.sqlite3")))

    def test_tmpdir_casefold_tmp_versus_Tmp(self) -> None:
        base = self.mk()
        real_tmp = base / "tmp"
        real_tmp.mkdir()
        vault = real_tmp / "vault"
        vault.mkdir()
        (vault / "canary.txt").write_text("c\n", encoding="utf-8")
        security = base / "security"
        security.mkdir()
        (security / "vault-path.txt").write_text(str(vault.resolve()) + "\n", encoding="utf-8")
        home = base / "home"
        home.mkdir()
        spelled = base / "Tmp"
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(home),
            "TMPDIR": str(spelled),
            "TEMP": str(spelled),
            "TMP": str(spelled),
            "BRAIN_SECURITY_STATE_DIR": str(security),
            "XDG_STATE_HOME": str(base / "xdg"),
            "LOCALAPPDATA": str(base / "local"),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPATH": str(REPO),
            "LANG": "C.UTF-8",
        }
        (base / "xdg").mkdir()
        (base / "local").mkdir()
        self.assert_refused(env, vault, label="Tmp-versus-tmp")

    def test_windows_temp_under_fake_home(self) -> None:
        root, vault, _scratch, home, *_rest, env = self.world()
        temp = home / "AppData" / "Local" / "Temp"
        temp.mkdir(parents=True)
        brain = temp / "brain"
        brain.mkdir()
        (brain / "canary.txt").write_text("w\n", encoding="utf-8")
        env["HOME"] = str(home)
        env["TEMP"] = str(temp)
        env["TMP"] = str(temp)
        env["TMPDIR"] = str(temp)
        env["BRAIN_VAULT_DIR"] = str(brain)
        before = snapshot(vault)
        before_brain = snapshot(brain)
        self.assert_refused(env, vault, brain, label="temp-under-home")
        self.assertEqual(snapshot(vault), before)
        self.assertEqual(snapshot(brain), before_brain)


class RedirectTests(WorldCase):
    def test_redirect_env_bare_vault_tmpdir(self) -> None:
        root, vault, _scratch, home, xdg, local, security, env = self.world()
        env["TMPDIR"] = str(vault)
        env["TEMP"] = str(vault)
        env["TMP"] = str(vault)
        before = [snapshot(zone) for zone in (vault, home, xdg, local, security)]
        self.assert_refused(env, vault, label="redirect")
        for zone, old in zip((vault, home, xdg, local, security), before):
            self.assertEqual(snapshot(zone), old)
        self.assertFalse((root / ".sb-copy-state").exists())


class DefaultNoEnvTests(WorldCase):
    def test_default_no_env_valid_pointer(self) -> None:
        root, vault, *_rest, env = self.world()
        env.pop("BRAIN_VAULT_DIR", None)
        before = snapshot(vault)
        self.assertNotIn("BRAIN_VAULT_DIR", env)
        self.assert_refused(env, root, label="no-env")
        self.assertEqual(snapshot(vault), before)
        self.assertFalse(any(root.rglob("embed-cache.sqlite3")))


class FamilyTests(WorldCase):
    def test_generated_family_must_fire_and_neighbours(self) -> None:
        root, vault, scratch, *_rest, env = self.world()
        (vault / "inner").mkdir()
        must_fire = [str(vault), str(vault / "inner"), str(vault.parent)]
        link = scratch / "family-link"
        link.symlink_to(vault, target_is_directory=True)
        must_fire.append(str(link))
        for raw in must_fire:
            trial = dict(env)
            trial["BRAIN_VAULT_DIR"] = raw
            before = snapshot(vault)
            self.assertEqual(guard.evaluate(trial), 2, raw)
            self.assertEqual(snapshot(vault), before, raw)
        for _index in range(4):
            name = "nb-" + secrets.token_hex(4)
            copy = scratch / name
            copy.mkdir()
            trial = dict(env)
            trial["BRAIN_VAULT_DIR"] = str(copy)
            proc = self.mark(copy, trial)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            before = snapshot(vault)
            self.assertEqual(guard.evaluate(trial), 0, name)
            self.assertEqual(snapshot(vault), before, name)
        self.assertFalse(any(root.rglob("embed-cache.sqlite3")))


class NoEmbedOnRefusalTests(WorldCase):
    def test_refused_run_does_not_write_embed_cache(self) -> None:
        root, vault, *_rest, env = self.world()
        env["BRAIN_VAULT_DIR"] = str(vault)
        self.assert_refused(env, root, label="embed")
        self.assertFalse(any(root.rglob("embed-cache.sqlite3")))


class MarkedCopyMutantTests(WorldCase):
    """Each case already has a forged valid marker, so a missing marker cannot hide the check."""

    def _marked(self):
        root, vault, scratch, *rest, env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        env["BRAIN_VAULT_DIR"] = str(copy)
        proc = self.mark(copy, env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((copy / ".sb-vault-copy").is_file())
        return root, vault, scratch, copy, env

    def test_temp_overlap_marked_copy_refuses(self) -> None:
        root, vault, scratch, copy, env = self._marked()
        env["TMPDIR"] = str(root)
        env["TEMP"] = str(root)
        env["TMP"] = str(root)
        env["BRAIN_VAULT_DIR"] = str(copy)
        before = snapshot(vault)
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)

    def test_realpath_not_abspath_marked_copy_refuses(self) -> None:
        root, vault, scratch, copy, env = self._marked()
        nested = vault / "nested"
        nested.mkdir()
        link = scratch / "link"
        link.symlink_to(vault, target_is_directory=True)
        via = link / "nested"
        token = "ab" * 32
        payload = (token + "\n").encode("ascii")
        (nested / ".sb-vault-copy").write_bytes(payload)
        parent = os.path.realpath(str(nested.parent))
        state_dir = Path(parent) / ".sb-copy-state"
        state_dir.mkdir(exist_ok=True)
        digest = hashlib.sha256(payload).hexdigest()
        st = nested.lstat()
        state = state_dir / digest
        state.write_text(
            "\n".join([token, os.path.realpath(str(nested)), str(st.st_dev), str(st.st_ino), str(int(time.time()))]) + "\n",
            encoding="utf-8",
        )
        self.assertEqual(guard.relation(via, vault), "inside")
        env["BRAIN_VAULT_DIR"] = str(via)
        before = snapshot(vault)
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)
        self.assertTrue((copy / ".sb-vault-copy").is_file())

    def test_symlink_marked_copy_refuses(self) -> None:
        root, vault, scratch, copy, env = self._marked()
        link = scratch / "via-link"
        link.symlink_to(copy, target_is_directory=True)
        env["BRAIN_VAULT_DIR"] = str(link)
        before = snapshot(vault)
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)
        self.assertTrue((copy / ".sb-vault-copy").is_file())

    def test_strict_child_marked_copy_refuses(self) -> None:
        root, vault, scratch, _copy, env = self._marked()
        outside = root / "outside"
        outside.mkdir()
        placed = outside / "copy"
        placed.mkdir()
        # mark_vault_copy itself refuses a path that is not a temp child.
        # The mutant needs a forged valid marker already on that path.
        token = "cd" * 32
        payload = (token + "\n").encode("ascii")
        (placed / ".sb-vault-copy").write_bytes(payload)
        state_dir = Path(os.path.realpath(str(placed.parent))) / ".sb-copy-state"
        state_dir.mkdir()
        digest = hashlib.sha256(payload).hexdigest()
        st = placed.lstat()
        (state_dir / digest).write_text(
            "\n".join(
                [token, os.path.realpath(str(placed)), str(st.st_dev), str(st.st_ino), str(int(time.time()))]
            )
            + "\n",
            encoding="utf-8",
        )
        env["BRAIN_VAULT_DIR"] = str(placed)
        env["TMPDIR"] = str(scratch)
        env["TEMP"] = str(scratch)
        env["TMP"] = str(scratch)
        before = snapshot(vault)
        self.assertEqual(guard.evaluate(env), 2)
        self.assertEqual(snapshot(vault), before)

    def test_casefold_marked_copy_refuses(self) -> None:
        _root, vault, _scratch, copy, env = self._marked()
        flipped = str(vault.parent / (vault.name[:1].swapcase() + vault.name[1:]))
        self.assertNotEqual(flipped, str(vault))
        self.assertEqual(guard.relation(vault, flipped), "equal")
        self.assertEqual(guard.evaluate(env), 0)
        env["BRAIN_VAULT_DIR"] = flipped
        self.assertEqual(guard.evaluate(env), 2)

    def test_recheck_body_marked_copy_refuses(self) -> None:
        _root, vault, scratch, copy, _env = self._marked()
        target = scratch / "pinned"
        target.mkdir()
        (target / ".sb-vault-copy").write_bytes((copy / ".sb-vault-copy").read_bytes())
        before = snapshot(vault)

        def replace(target: Path = target) -> None:
            fresh = target.with_name(target.name + "-fresh")
            fresh.mkdir()
            for child in target.iterdir():
                child.unlink()
            target.rmdir()
            fresh.rename(target)

        def op(target: Path = target) -> None:
            (target / "wrote.txt").write_text("wrote\n", encoding="utf-8")

        guard._write_ctx["before_recheck"] = replace
        with self.assertRaises(SystemExit) as ctx:
            guard.recheck_then(target, op, live=vault)
        self.assertEqual(ctx.exception.code, 2)
        self.assertEqual(snapshot(vault), before)
        self.assertFalse((target / "wrote.txt").exists())


class RecheckBehaviorTests(WorldCase):
    def test_pin_mismatch_refuses_before_write(self) -> None:
        _root, vault, scratch, *_rest, _env = self.world()
        target = scratch / "pinned-copy"
        target.mkdir()
        (target / ".sb-vault-copy").write_text("cd" * 32 + "\n", encoding="ascii")
        before = snapshot(vault)

        def replace(target: Path = target) -> None:
            fresh = target.with_name(target.name + "-fresh")
            fresh.mkdir()
            for child in list(target.iterdir()):
                child.unlink()
            target.rmdir()
            fresh.rename(target)

        def op(target: Path = target) -> None:
            (target / "wrote.txt").write_text("wrote\n", encoding="utf-8")

        guard._write_ctx["before_recheck"] = replace
        with self.assertRaises(SystemExit) as ctx:
            guard.recheck_then(target, op, live=vault)
        self.assertEqual(ctx.exception.code, 2)
        self.assertFalse((target / "wrote.txt").exists())
        self.assertEqual(snapshot(vault), before)
        self.assertIn("verify_pinned", guard._write_ctx["called"])

    def test_vault_target_refuses_before_write(self) -> None:
        _root, vault, _scratch, *_rest, _env = self.world()
        before = snapshot(vault)

        def op(vault: Path = vault) -> None:
            (vault / "wrote.txt").write_text("wrote\n", encoding="utf-8")

        with self.assertRaises(SystemExit) as ctx:
            guard.recheck_then(vault, op, live=vault)
        self.assertEqual(ctx.exception.code, 2)
        self.assertEqual(snapshot(vault), before)
        self.assertFalse((vault / "wrote.txt").exists())
        self.assertEqual(guard._write_ctx["called"], ["verify_pinned", "verify_config"])


class RedTeamRoundTests(WorldCase):
    def test_final_symlink_needs_o_nofollow(self) -> None:
        """post_walk_pre_open_symlink_window: a final symlink must not be followed.

        The open uses O_CREAT and not O_EXCL. O_NOFOLLOW is what stops the follow.
        On Windows the final name is a reparse point and the open raises SystemExit.
        Windows behaviour of this test is NOT MEASURED on this runner.
        """
        _root, vault, scratch, *_rest, _env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        dest = copy / ".sb-vault-copy"
        planted = vault / "planted-by-follow"
        before = snapshot(vault)

        def swap(dest: Path = dest, planted: Path = planted) -> None:
            dest.symlink_to(planted)

        def op(dest: Path = dest) -> None:
            fd = guard._open_nofollow(str(dest), os.O_WRONLY | os.O_CREAT)
            try:
                os.write(fd, b"x\n")
            finally:
                os.close(fd)

        guard._write_ctx["after_component_walk"] = swap
        with self.assertRaises(SystemExit) as ctx:
            guard.recheck_then(dest, op, live=vault)
        self.assertEqual(ctx.exception.code, 2)
        self.assertFalse(planted.exists())
        self.assertEqual(snapshot(vault), before)

    def test_temp_root_symlink_before_dirfd_window_closed(self) -> None:
        """temp_root_symlink_before_dirfd_window: replacing the anchor must not follow.

        The vault contains the same child name, so a followed open would create
        race-plant.txt inside the vault. The held directory must be the one
        lstat saw.
        """
        _root, vault, scratch, *_rest, _env = self.world()
        slot = scratch / "slot"
        slot.mkdir()
        inner = slot / "inner"
        inner.mkdir()
        (vault / "inner").mkdir()
        dest = inner / "race-plant.txt"
        before = snapshot(vault)

        def swap(slot: Path = slot, vault: Path = vault, scratch: Path = scratch) -> None:
            real = scratch / "slot-real"
            slot.rename(real)
            slot.symlink_to(vault, target_is_directory=True)

        def op(dest: Path = dest) -> None:
            fd = guard._open_nofollow(str(dest), os.O_WRONLY | os.O_CREAT | os.O_EXCL)
            try:
                os.write(fd, b"x\n")
            finally:
                os.close(fd)

        guard._write_ctx["after_component_walk"] = swap
        with self.assertRaises(SystemExit) as ctx:
            guard.recheck_then(dest, op, live=vault)
        self.assertEqual(ctx.exception.code, 2)
        self.assertFalse((vault / "inner" / "race-plant.txt").exists())
        self.assertEqual(snapshot(vault), before)

    def test_open_passes_o_nofollow(self) -> None:
        """Removing O_NOFOLLOW must fail even when O_EXCL would also refuse a symlink."""
        if not hasattr(os, "O_NOFOLLOW") or os.O_NOFOLLOW == 0:
            self.skipTest("this platform has no O_NOFOLLOW")
        _root, vault, scratch, *_rest, _env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        dest = copy / "plain.txt"
        seen: list[int] = []
        real_open = os.open

        def wrapped(path, flags, mode=0o777, *, dir_fd=None):
            seen.append(flags)
            if dir_fd is None:
                return real_open(path, flags, mode)
            return real_open(path, flags, mode, dir_fd=dir_fd)

        os.open = wrapped
        try:
            fd = guard._open_nofollow(str(dest), os.O_WRONLY | os.O_CREAT | os.O_EXCL)
            os.write(fd, b"ok\n")
            os.close(fd)
        finally:
            os.open = real_open
        self.assertTrue(seen)
        self.assertTrue(any(flags & os.O_NOFOLLOW for flags in seen))
        self.assertTrue(dest.is_file())

    def test_real_racer_does_not_plant_marker(self) -> None:
        import threading

        _root, vault, scratch, *_rest, _env = self.world()
        slot = scratch / "slot"
        slot.mkdir()
        before = snapshot(vault)
        stop = threading.Event()

        def swapper() -> None:
            while not stop.is_set():
                try:
                    if slot.is_symlink():
                        slot.unlink()
                    elif slot.exists():
                        slot.rmdir()
                    if not slot.exists():
                        slot.symlink_to(vault, target_is_directory=True)
                except OSError:
                    continue

        thread = threading.Thread(target=swapper, daemon=True)
        thread.start()
        try:
            for _index in range(40):
                def op(slot: Path = slot) -> None:
                    dest = slot / "race-plant.txt"
                    fd = guard._open_nofollow(str(dest), os.O_WRONLY | os.O_CREAT | os.O_EXCL)
                    try:
                        os.write(fd, b"x\n")
                    finally:
                        os.close(fd)

                try:
                    guard.recheck_then(slot, op, live=vault)
                except SystemExit:
                    pass
        finally:
            stop.set()
            thread.join(timeout=2)
        self.assertFalse((vault / "race-plant.txt").exists())
        self.assertFalse((vault / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(vault), before)

    def test_nonempty_folder_is_not_a_fresh_copy(self) -> None:
        """A folder that already has a child is not a fresh copy, whatever its name."""
        _root, _vault, scratch, *_rest, env = self.world()
        for name in ("Brain2", "OldBrain", "MyVault.bak", "Second_Vault", "Notes"):
            target = scratch / name
            target.mkdir()
            (target / "already.txt").write_text("kept\n", encoding="utf-8")
            before = snapshot(target)
            proc = self.mark(target, env)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertFalse((target / ".sb-vault-copy").exists())
            self.assertEqual(snapshot(target), before)

    def test_nfc_casefold_twin_name_refuses(self) -> None:
        import unicodedata

        _root, vault, scratch, *_rest, env = self.world()
        same = scratch / vault.name
        same.mkdir()
        proc = self.mark(same, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertFalse((same / ".sb-vault-copy").exists())
        nfc = unicodedata.normalize("NFC", "Cafe\u0301")
        nfd = unicodedata.normalize("NFD", "Cafe\u0301")
        live = scratch / "lives" / nfd
        live.parent.mkdir()
        live.mkdir()
        (live / "canary.txt").write_text("canary\n", encoding="utf-8")
        pointer = Path(env["BRAIN_SECURITY_STATE_DIR"]) / "vault-path.txt"
        pointer.write_text(str(live.resolve()) + "\n", encoding="utf-8")
        twin = scratch / nfc
        try:
            twin.mkdir()
        except FileExistsError:
            self.assertTrue(os.path.samefile(twin, live))
            return
        before = snapshot(twin)
        proc = self.mark(twin, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertFalse((twin / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(twin), before)

    def test_decoy_pointer_does_not_hide_xdg_vault(self) -> None:
        root, vault, scratch, home, xdg, _local, _security, env = self.world()
        # Empty, so a missing XDG pointer is not hidden by the fresh-copy rule.
        live = scratch / "V"
        live.mkdir()
        xdg_sec = xdg / "SecondBrain" / "security"
        xdg_sec.mkdir(parents=True)
        (xdg_sec / "vault-path.txt").write_text(str(live.resolve()) + "\n", encoding="utf-8")
        decoy = root / "decoy"
        decoy.mkdir()
        harmless = root / "harmless"
        harmless.mkdir()
        (decoy / "vault-path.txt").write_text(str(harmless.resolve()) + "\n", encoding="utf-8")
        env["BRAIN_SECURITY_STATE_DIR"] = str(decoy)
        env["XDG_STATE_HOME"] = str(xdg)
        env["HOME"] = str(home)
        env["TMPDIR"] = str(scratch)
        env["TEMP"] = str(scratch)
        env["TMP"] = str(scratch)
        before = snapshot(live)
        proc = self.mark(live, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertFalse((live / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(live), before)
        env["BRAIN_VAULT_DIR"] = str(live)
        self.assertEqual(guard.evaluate(env), 2)

    def test_localappdata_pointer_when_override_unset(self) -> None:
        _root, vault, scratch, home, xdg, local, _security, env = self.world()
        env.pop("BRAIN_SECURITY_STATE_DIR", None)
        local_sec = local / "SecondBrain" / "security"
        local_sec.mkdir(parents=True)
        (local_sec / "vault-path.txt").write_text(str(vault.resolve()) + "\n", encoding="utf-8")
        env["LOCALAPPDATA"] = str(local)
        env["XDG_STATE_HOME"] = str(xdg)
        env["HOME"] = str(home)
        copy = scratch / "copy"
        copy.mkdir()
        proc = self.mark(copy, env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((copy / ".sb-vault-copy").is_file())

    def test_second_mark_does_not_replace_token(self) -> None:
        _root, _vault, scratch, *_rest, env = self.world()
        copy = scratch / "copy"
        copy.mkdir()
        first = self.mark(copy, env)
        self.assertEqual(first.returncode, 0, first.stderr)
        token = (copy / ".sb-vault-copy").read_bytes()
        second = self.mark(copy, env)
        self.assertNotEqual(second.returncode, 0, second.stderr)
        self.assertEqual((copy / ".sb-vault-copy").read_bytes(), token)

    def test_process_temp_is_not_used_for_suite_dirs(self) -> None:
        import scripts.test_all as test_all

        vault = self.mk() / "as-vault"
        vault.mkdir()
        saved = {key: os.environ.get(key) for key in ("TMPDIR", "TEMP", "TMP")}
        previous_tempdir = tempfile.tempdir
        os.environ["TMPDIR"] = str(vault)
        os.environ["TEMP"] = str(vault)
        os.environ["TMP"] = str(vault)
        # tempfile caches its directory on first use. Clear it so this call
        # re-reads the environment. A helper that does not pop TMPDIR then
        # creates the directory inside the vault.
        tempfile.tempdir = None
        handle = None
        try:
            handle = test_all._temporary_directory_off_process_temp("sb-off-")
            created = Path(handle.name).resolve()
            self.assertFalse(str(created).startswith(str(vault.resolve())))
            self.assertEqual(os.environ.get("TMPDIR"), str(vault))
            suite_dir = self.mk()
            self.assertFalse(str(suite_dir.resolve()).startswith(str(vault.resolve())))
        finally:
            tempfile.tempdir = previous_tempdir
            if handle is not None:
                handle.cleanup()
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

class Round2Tests(WorldCase):
    """Decoy pointers, temp rules, and race outcomes. UNPROVEN, smoke_test unguarded."""

    def _marked_copy(self, scratch: Path, env: dict) -> Path:
        copy = scratch / "copy"
        copy.mkdir()
        proc = self.mark(copy, env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue((copy / ".sb-vault-copy").is_file())
        return copy

    def test_d2_localappdata_names_vault_while_override_is_decoy(self) -> None:
        root, _vault, scratch, home, xdg, local, _security, env = self.world()
        live = scratch / "V"
        live.mkdir()
        (live / "canary.txt").write_text("canary\n", encoding="utf-8")
        local_sec = local / "SecondBrain" / "security"
        local_sec.mkdir(parents=True)
        (local_sec / "vault-path.txt").write_text(str(live.resolve()) + "\n", encoding="utf-8")
        decoy = root / "decoy"
        decoy.mkdir()
        (decoy / "vault-path.txt").write_text(str((root / "harmless").resolve()) + "\n", encoding="utf-8")
        (root / "harmless").mkdir()
        env["BRAIN_SECURITY_STATE_DIR"] = str(decoy)
        env["LOCALAPPDATA"] = str(local)
        before = snapshot(live)
        proc = self.mark(live, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(snapshot(live), before)
        env["BRAIN_VAULT_DIR"] = str(live)
        self.assertEqual(guard.evaluate(env), 2)

    def test_d3_home_pointer_when_xdg_unset(self) -> None:
        root, _vault, scratch, home, _xdg, _local, _security, env = self.world()
        live = scratch / "V"
        live.mkdir()
        (live / "canary.txt").write_text("canary\n", encoding="utf-8")
        home_sec = home / ".local" / "state" / "SecondBrain" / "security"
        home_sec.mkdir(parents=True)
        (home_sec / "vault-path.txt").write_text(str(live.resolve()) + "\n", encoding="utf-8")
        decoy = root / "decoy"
        decoy.mkdir()
        harmless = root / "harmless"
        harmless.mkdir()
        (decoy / "vault-path.txt").write_text(str(harmless.resolve()) + "\n", encoding="utf-8")
        env["BRAIN_SECURITY_STATE_DIR"] = str(decoy)
        env.pop("XDG_STATE_HOME", None)
        env["HOME"] = str(home)
        before = snapshot(live)
        proc = self.mark(live, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(snapshot(live), before)

    def test_d7_both_xdg_and_local_name_vault(self) -> None:
        root, _vault, scratch, home, xdg, local, _security, env = self.world()
        live = scratch / "V"
        live.mkdir()
        (live / "canary.txt").write_text("canary\n", encoding="utf-8")
        for base in (xdg, local):
            sec = base / "SecondBrain" / "security"
            sec.mkdir(parents=True)
            (sec / "vault-path.txt").write_text(str(live.resolve()) + "\n", encoding="utf-8")
        decoy = root / "decoy"
        decoy.mkdir()
        (decoy / "vault-path.txt").write_text(str(home) + "\n", encoding="utf-8")
        env["BRAIN_SECURITY_STATE_DIR"] = str(decoy)
        before = snapshot(live)
        proc = self.mark(live, env)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(snapshot(live), before)
        env["BRAIN_VAULT_DIR"] = str(live)
        self.assertEqual(guard.evaluate(env), 2)

    def _account_refuse(self, *, redirect: str) -> None:
        root, vault, scratch, home, xdg, local, security, env = self.world()
        copy = self._marked_copy(scratch, env)
        env["BRAIN_VAULT_DIR"] = str(copy)
        self.assertEqual(guard.evaluate(env), 0)
        target = scratch / "real-vault"
        target.mkdir()
        account = scratch / "account-home"
        acct = account / ".local" / "state" / "SecondBrain" / "security"
        acct.mkdir(parents=True)
        harmless = root / "harmless"
        harmless.mkdir()
        if redirect == "security":
            (security / "vault-path.txt").write_text(str(harmless.resolve()) + "\n", encoding="utf-8")
        elif redirect == "xdg":
            xdg_sec = xdg / "SecondBrain" / "security"
            xdg_sec.mkdir(parents=True)
            (xdg_sec / "vault-path.txt").write_text(str(harmless.resolve()) + "\n", encoding="utf-8")
            env.pop("BRAIN_SECURITY_STATE_DIR", None)
        else:
            env.pop("XDG_STATE_HOME", None)
            env.pop("BRAIN_SECURITY_STATE_DIR", None)
            home_sec = home / ".local" / "state" / "SecondBrain" / "security"
            home_sec.mkdir(parents=True)
            (home_sec / "vault-path.txt").write_text(str(harmless.resolve()) + "\n", encoding="utf-8")
        saved = guard._account_home
        guard._account_home = lambda: str(account)
        try:
            (acct / "vault-path.txt").write_text(str(target.resolve()) + "\n", encoding="utf-8")
            before = snapshot(target)
            with self.assertRaises(SystemExit) as ctx:
                guard.create_marker(target, env)
            self.assertEqual(ctx.exception.code, 2)
            self.assertEqual(snapshot(target), before)
            env["BRAIN_VAULT_DIR"] = str(target)
            self.assertEqual(guard.evaluate(env), 2)
        finally:
            guard._account_home = saved

    def test_d4_account_pointer_not_security_dir(self) -> None:
        self._account_refuse(redirect="security")

    def test_d5_account_pointer_not_xdg(self) -> None:
        self._account_refuse(redirect="xdg")

    def test_d6_account_pointer_not_home(self) -> None:
        self._account_refuse(redirect="home")

    def test_pointer_extra_line_refuses_marked_copy(self) -> None:
        _root, vault, scratch, *_rest, env = self.world()
        copy = self._marked_copy(scratch, env)
        pointer = Path(env["BRAIN_SECURITY_STATE_DIR"]) / "vault-path.txt"
        pointer.write_text(str(vault.resolve()) + "\nsecond\n", encoding="utf-8")
        env["BRAIN_VAULT_DIR"] = str(copy)
        self.assertEqual(guard.evaluate(env), 2)

    def test_pointer_symlink_refuses_marked_copy(self) -> None:
        _root, vault, scratch, *_rest, env = self.world()
        copy = self._marked_copy(scratch, env)
        security = Path(env["BRAIN_SECURITY_STATE_DIR"])
        real = security / "real-pointer.txt"
        real.write_text(str(vault.resolve()) + "\n", encoding="utf-8")
        link = security / "vault-path.txt"
        link.unlink()
        link.symlink_to(real.name)
        env["BRAIN_VAULT_DIR"] = str(copy)
        self.assertEqual(guard.evaluate(env), 2)

    def test_temp_symlink_refuses_marked_copy(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        copy = self._marked_copy(scratch, env)
        link = root / "tmp-link"
        link.symlink_to(scratch, target_is_directory=True)
        env["TMPDIR"] = str(link)
        env["TEMP"] = str(link)
        env["TMP"] = str(link)
        env["BRAIN_VAULT_DIR"] = str(copy)
        self.assertEqual(guard.evaluate(env), 2)

    def test_tmp_only_symlink_refuses_marked_copy(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        copy = self._marked_copy(scratch, env)
        link = root / "tmp-only"
        link.symlink_to(scratch, target_is_directory=True)
        env.pop("TMPDIR", None)
        env.pop("TEMP", None)
        env["TMP"] = str(link)
        env["BRAIN_VAULT_DIR"] = str(copy)
        self.assertEqual(guard.evaluate(env), 2)

    def test_stamp_refuses_named_copy_outside_runner_temp(self) -> None:
        root, _vault, scratch, *_rest, env = self.world()
        runner = root / "runner"
        runner.mkdir()
        outside = scratch / "outside"
        outside.mkdir()
        copy = outside / "sb-ci-vault"
        copy.mkdir()
        env["RUNNER_TEMP"] = str(runner)
        env["BRAIN_VAULT_DIR"] = str(copy)
        before = snapshot(copy)
        self.assertFalse(maybe_stamp_smoke_copy("smoke_test", env))
        self.assertFalse((copy / ".sb-vault-copy").exists())
        self.assertEqual(snapshot(copy), before)

    def _swap_many(self, *, kind: str, count: int = 200) -> None:
        _root, vault, scratch, *_rest, _env = self.world()
        slot = scratch / "slot"
        slot.mkdir()
        before = snapshot(vault)
        target_name = "race-plant.txt" if kind != "mkdir" else "race-dir"
        if kind == "unlink":
            target_name = "canary.txt"
            (slot / target_name).write_text("slot\n", encoding="utf-8")

        def swap(slot: Path = slot, vault: Path = vault) -> None:
            if slot.is_symlink():
                return
            os.rename(slot, scratch / "slot-real")
            slot.symlink_to(vault, target_is_directory=True)

        for _index in range(count):
            if (scratch / "slot-real").exists() or slot.is_symlink():
                if slot.is_symlink() or slot.exists():
                    slot.unlink()
                (scratch / "slot-real").rename(slot)
            guard._write_ctx["after_component_walk"] = swap
            dest = slot / target_name
            try:
                if kind == "open":
                    guard.recheck_then(
                        dest,
                        lambda dest=dest: os.close(
                            guard._open_nofollow(str(dest), os.O_WRONLY | os.O_CREAT)
                        ),
                        live=vault,
                    )
                elif kind == "mkdir":
                    guard._mkdir(str(slot / target_name), str(vault))
                else:
                    guard._unlink(str(slot / target_name), str(vault))
            except SystemExit as exc:
                self.assertEqual(exc.code, 2)
        self.assertFalse((vault / target_name).exists() and kind != "unlink")
        if kind == "unlink":
            self.assertTrue((vault / "canary.txt").is_file())
        self.assertEqual(snapshot(vault), before)

    def test_open_swap_200_creates_and_deletes_nothing(self) -> None:
        self._swap_many(kind="open")

    def test_mkdir_swap_200_creates_and_deletes_nothing(self) -> None:
        if os.name == "nt":
            self.skipTest(
                "Windows os.mkdir follows a directory symlink and dir_fd is unavailable. "
                "This swap is not a protected marker write."
            )
        self._swap_many(kind="mkdir")

    def test_unlink_swap_200_creates_and_deletes_nothing(self) -> None:
        if os.name == "nt":
            self.skipTest(
                "Windows os.unlink follows a directory symlink and dir_fd is unavailable. "
                "This swap is not a protected marker write."
            )
        self._swap_many(kind="unlink")

    def test_racer_500_has_no_rc1(self) -> None:
        import threading

        _root, vault, scratch, *_rest, env = self.world()
        slot = scratch / "slot"
        slot.mkdir()
        before = snapshot(vault)
        stop = threading.Event()
        tally = {"refused": 0, "ok": 0, "rc1": 0}

        def swapper() -> None:
            while not stop.is_set():
                try:
                    if slot.is_symlink():
                        slot.unlink()
                    elif slot.exists():
                        slot.rmdir()
                    if not slot.exists() and not slot.is_symlink():
                        slot.symlink_to(vault, target_is_directory=True)
                except OSError:
                    continue

        thread = threading.Thread(target=swapper, daemon=True)
        thread.start()
        try:
            for _index in range(500):
                def op(slot: Path = slot) -> None:
                    dest = slot / "race-plant.txt"
                    fd = guard._open_nofollow(str(dest), os.O_WRONLY | os.O_CREAT)
                    try:
                        os.write(fd, b"x\n")
                    finally:
                        os.close(fd)

                try:
                    guard.recheck_then(slot, op, live=vault)
                    tally["ok"] += 1
                except SystemExit as exc:
                    self.assertEqual(exc.code, 2)
                    tally["refused"] += 1
                except OSError:
                    tally["rc1"] += 1
        finally:
            stop.set()
            thread.join(timeout=2)
        self.assertEqual(tally["rc1"], 0, tally)
        self.assertEqual(tally["refused"] + tally["ok"], 500)
        self.assertFalse((vault / "race-plant.txt").exists())
        self.assertEqual(snapshot(vault), before)
        missing = scratch / "does-not-exist"
        from scripts.mark_vault_copy import main as mark_main

        saved_argv = sys.argv
        try:
            sys.argv = ["mark_vault_copy.py", str(missing)]
            code = mark_main([str(missing)])
        finally:
            sys.argv = saved_argv
        self.assertEqual(code, 2)

    def test_second_write_does_not_replace_bytes(self) -> None:
        _root, vault, scratch, *_rest, _env = self.world()
        dest = scratch / "copy" / "token.txt"
        dest.parent.mkdir()
        dest.write_bytes(b"original\n")
        with self.assertRaises(SystemExit) as ctx:
            guard._write_new(str(dest), b"replaced\n", str(vault))
        self.assertEqual(ctx.exception.code, 2)
        self.assertEqual(dest.read_bytes(), b"original\n")

    def test_fake_unittest_on_pythonpath_is_not_the_suite(self) -> None:
        if os.environ.get("SB_GUARD_EXEC_MARKER"):
            return
        fake_root = self.mk() / "fake"
        fake_root.mkdir()
        side = self.mk() / "fake-unittest-ran"
        (fake_root / "unittest.py").write_text(
            "import os\n"
            f"open({str(side)!r}, 'w').write('ran')\n"
            "raise SystemExit(0)\n",
            encoding="utf-8",
        )
        env = os.environ.copy()
        env["PYTHONPATH"] = str(fake_root)
        env["SB_GUARD_EXEC_MARKER"] = str(self.mk() / "nested-count")
        proc = subprocess.run(
            [sys.executable, "-I", str(REPO / "scripts" / "smoke_vault_guard_mutants.py"), "--run-tests"],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
        )
        self.assertFalse(side.exists())
        self.assertIn("Ran ", proc.stdout + proc.stderr)
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
