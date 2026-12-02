# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Generated family for the Q-018 loop gate. Temp dirs only. Does not import SymPy."""

from __future__ import annotations

import builtins
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import scripts.loop_command_gate as gate  # noqa: E402

DISTILL = "python scripts/cognitive_distiller.py distill --json"
EXISTING = (
    "ollama --version",
    "ollama ps",
    "ollama list",
    "python scripts/speed_benchmark.py",
    "python scripts/evaluate_retrieval.py",
    "python scripts/smoke_test.py",
    "python -m scripts.reason_bench run --tier pr --models hermes3:3b --base-url http://localhost:11434",
)
UNSET = "BRAIN_VAULT_DIR is unset or empty"
OVERLAP = "BRAIN_VAULT_DIR is the live vault, inside it, or contains it"
MISSING = "BRAIN_VAULT_DIR does not resolve to an existing directory"
UNKNOWN = "live vault path cannot be determined"
NOT_LISTED = "not on allowlist"


class LoopCommandGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        keys = ("BRAIN_SECURITY_STATE_DIR", "BRAIN_VAULT_DIR", "XDG_DATA_HOME", "LOCALAPPDATA", "HOME")
        self._saved = {key: os.environ.get(key) for key in keys}
        self.sec = self.root / "security"
        self.sec.mkdir()
        os.environ["BRAIN_SECURITY_STATE_DIR"] = str(self.sec)
        os.environ.pop("BRAIN_VAULT_DIR", None)
        os.environ["XDG_DATA_HOME"] = str(self.root / "xdg")
        os.environ["LOCALAPPDATA"] = str(self.root / "localapp")
        self.holder, self.live = self.root / "holder", self.root / "holder" / "live"
        (self.live / "notes").mkdir(parents=True)
        (self.live / "child").mkdir()
        self.sentinel = self.live / "notes" / "sentinel.md"
        self.sentinel.write_text("do-not-touch\n", encoding="utf-8")
        (self.live / "root-sentinel.md").write_text("root\n", encoding="utf-8")
        self.copy = self.root / "copy"
        (self.copy / "sub").mkdir(parents=True)
        self.copy_note = self.copy / "sub" / "note.md"
        self.copy_note.write_text("copy\n", encoding="utf-8")
        self.prefix = self.holder / "live-copy"
        self.prefix.mkdir()
        self.link_live, self.link_copy, self.via = self.root / "link-live", self.root / "link-copy", self.root / "via"
        try:
            self.link_live.symlink_to(self.live, target_is_directory=True)
            self.link_copy.symlink_to(self.copy, target_is_directory=True)
            self.via.symlink_to(self.holder, target_is_directory=True)
        except OSError as exc:
            if sys.platform.startswith("linux"):
                raise
            self.skipTest(f"symlink creation not permitted: {exc}")
        (self.sec / "vault-path.txt").write_text(str(self.live.resolve()) + "\n", encoding="utf-8")
        gate.REFUSAL_LOG.clear()

    def tearDown(self) -> None:
        for key, value in self._saved.items():
            os.environ.pop(key, None) if value is None else os.environ.__setitem__(key, value)
        self._tmp.cleanup()

    def _exercise(self, command: str, env: dict[str, str] | None, *, spawn: bool, reason: str | None) -> None:
        for name in ("scripts.cognitive_distiller", "cognitive_distiller"):
            sys.modules.pop(name, None)
        files = (self.sentinel, self.live / "root-sentinel.md", self.copy_note)
        before = {path: path.stat() for path in files}
        names = sorted(path.relative_to(self.live).as_posix() for path in self.live.rglob("*"))
        opened: list[str] = []
        spawned: list[tuple[object, object]] = []
        saved = (os.open, builtins.open, subprocess.run, subprocess.Popen, subprocess.call, subprocess.check_call, subprocess.check_output)

        def note(path: object) -> None:
            try:
                opened.append(os.fspath(path))  # type: ignore[arg-type]
            except TypeError:
                return

        def wrap_os(path: object, flags: int, *args: object, **kwargs: object) -> int:
            note(path)
            return saved[0](path, flags, *args, **kwargs)

        def wrap_builtin(path: object, *args: object, **kwargs: object):  # noqa: ANN202
            note(path)
            return saved[1](path, *args, **kwargs)

        def wrap_run(args: object, **kwargs: object):  # noqa: ANN202
            spawned.append((args, kwargs.get("env")))
            if not spawn:
                raise AssertionError(f"spawned {args!r}")

            class _Done:
                returncode = 0

            return _Done()

        def boom(*_a: object, **_k: object):  # noqa: ANN202
            raise AssertionError("spawned")

        os.open, builtins.open = wrap_os, wrap_builtin  # type: ignore[assignment]
        subprocess.run, subprocess.Popen = wrap_run, boom  # type: ignore[assignment]
        subprocess.call = subprocess.check_call = subprocess.check_output = boom  # type: ignore[assignment]
        records: list[str] = []
        gate.REFUSAL_LOG.clear()
        try:
            code = gate.run_command(command, env=env, records=records)
        finally:
            os.open, builtins.open, subprocess.run, subprocess.Popen, subprocess.call, subprocess.check_call, subprocess.check_output = saved
        protected = (self.live.resolve(), self.copy.resolve(), self.prefix.resolve())
        for raw in opened:
            try:
                got = Path(raw).resolve()
            except OSError:
                continue
            self.assertFalse(any(got == root or str(got).startswith(str(root) + os.sep) for root in protected), raw)
        for path, st in before.items():
            now = path.stat()
            self.assertEqual((st.st_mtime_ns, st.st_atime_ns), (now.st_mtime_ns, now.st_atime_ns), path.name)
        self.assertEqual(names, sorted(path.relative_to(self.live).as_posix() for path in self.live.rglob("*")))
        self.assertNotIn("scripts.cognitive_distiller", sys.modules)
        if spawn:
            self.assertEqual(code, 0, records)
            self.assertEqual(records, [])
            self.assertEqual(len(spawned), 1)
            argv, child_env = spawned[0]
            self.assertEqual(argv, shlex.split(command))
            if env and env.get("BRAIN_VAULT_DIR"):
                self.assertEqual(child_env["BRAIN_VAULT_DIR"], env["BRAIN_VAULT_DIR"])
            if command == DISTILL:
                self.assertNotEqual(Path(str(env["BRAIN_VAULT_DIR"])).resolve(), self.live.resolve())
            return
        self.assertEqual(code, 2)
        self.assertEqual(spawned, [])
        self.assertEqual(records, [f'STATUS BLOCKED "{reason}"'])
        self.assertEqual(gate.REFUSAL_LOG, records)

    def test_allowlist_is_exact_and_q019_is_absent(self) -> None:
        text = (ROOT / "buildlog" / "loop-allowlist.txt").read_text(encoding="utf-8")
        exact, guarded = gate.parse_allowlist(text)
        self.assertEqual(guarded, frozenset({DISTILL}))
        for cmd in EXISTING:
            self.assertIn(cmd, exact)
            self.assertNotIn(cmd, guarded)
        self.assertNotIn("test_non_loopback_binding_and_cross_origin_penetration_rejected", text)
        self.assertNotIn("python scripts/cognitive_distiller.py distill", exact)
        sample_exact, sample_guarded = gate.parse_allowlist(
            "    python scripts/speed_benchmark.py\nvault-copy-commands:\n"
            "    python scripts/cognitive_distiller.py distill --json\n    python scripts/other.py *\n"
        )
        self.assertNotIn("python scripts/speed_benchmark.py", sample_guarded)
        self.assertEqual(sample_guarded, frozenset({DISTILL}))
        self.assertNotIn("python scripts/other.py *", sample_exact)

    def test_generated_family_refuses_before_any_vault_io(self) -> None:
        live = self.live
        refused = [
            ("equal", str(live), OVERLAP),
            ("trailing-slash", str(live) + os.sep, OVERLAP),
            ("dot", str(live / "."), OVERLAP),
            ("dotdot-child", str(live / "child" / ".."), OVERLAP),
            ("dotdot-notes", str(live / "notes" / ".."), OVERLAP),
            ("dotdot-parent", str(live / ".."), OVERLAP),
            ("reenter", str(self.holder / live.name / ".." / live.name), OVERLAP),
            ("symlink", str(self.link_live), OVERLAP),
            ("subdir", str(live / "notes"), OVERLAP),
            ("parent", str(self.holder), OVERLAP),
            ("symlinked-ancestor", str(self.via / live.name), OVERLAP),
            ("missing", str(self.root / "missing-dir"), MISSING),
            ("file", str(self.root / "not-a-dir.txt"), MISSING),
            ("missing-key", None, UNSET),
            ("empty", {"BRAIN_VAULT_DIR": ""}, UNSET),
            ("spaces", {"BRAIN_VAULT_DIR": "   "}, UNSET),
            ("process-env", None, UNSET),
        ]
        (self.root / "not-a-dir.txt").write_text("x\n", encoding="utf-8")
        for label, raw, reason in refused:
            env = raw if isinstance(raw, dict) or raw is None else {"BRAIN_VAULT_DIR": raw}
            if label == "missing-key":
                env = {}
            with self.subTest(label=label):
                self._exercise(DISTILL, env, spawn=False, reason=reason)
        (self.sec / "vault-path.txt").write_text(str(self.root / "no-such-vault") + "\n", encoding="utf-8")
        self._exercise(DISTILL, {"BRAIN_VAULT_DIR": str(self.copy)}, spawn=False, reason=UNKNOWN)
        import scripts.config as cfg
        saved_root = cfg.ROOT_DIR
        cfg.ROOT_DIR = str(self.root / "empty-checkout")
        Path(cfg.ROOT_DIR).mkdir()
        (self.sec / "vault-path.txt").unlink()
        try:
            self._exercise(DISTILL, {"BRAIN_VAULT_DIR": str(self.copy)}, spawn=False, reason=UNKNOWN)
        finally:
            cfg.ROOT_DIR = saved_root
        (self.sec / "vault-path.txt").write_text(str(self.live.resolve()) + "\n", encoding="utf-8")
        allowed = [
            str(self.copy), str(self.copy) + os.sep, str(self.copy / "."), str(self.copy / "sub" / ".."),
            str(self.link_copy), str(self.prefix),
        ]
        for raw in allowed:
            with self.subTest(allow=raw):
                self._exercise(DISTILL, {"BRAIN_VAULT_DIR": raw}, spawn=True, reason=None)
        misses = [
            DISTILL + " --project side", DISTILL + " ", " ".join(DISTILL.split()[:-1]),
            DISTILL.replace("cognitive_distiller.py", "git_distiller.py"), DISTILL + " --json",
            "python -m unittest scripts.system_safety_tests.DashboardBoundaryTests.test_non_loopback_binding_and_cross_origin_penetration_rejected",
        ]
        self.assertTrue(all(item != DISTILL for item in misses))
        for raw in misses:
            with self.subTest(miss=raw):
                self._exercise(raw, {"BRAIN_VAULT_DIR": str(self.copy)}, spawn=False, reason=NOT_LISTED)
        for cmd in EXISTING:
            for env in ({}, {"BRAIN_VAULT_DIR": str(self.live)}, {"BRAIN_VAULT_DIR": str(self.live / "notes")}):
                with self.subTest(command=cmd, vault=env.get("BRAIN_VAULT_DIR", "")):
                    self._exercise(cmd, env, spawn=True, reason=None)
        self._exercise("python scripts/speed_benchmark.py --extra", {}, spawn=False, reason=NOT_LISTED)
        self._exercise("python tools/measure_laptop.py --vault-copy " + str(self.copy), {"BRAIN_VAULT_DIR": str(self.copy)}, spawn=False, reason=NOT_LISTED)


if __name__ == "__main__":
    unittest.main()
