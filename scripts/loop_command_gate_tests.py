# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Generated family for the Q-018 loop gate. Temp dirs only. Does not import SymPy."""

from __future__ import annotations

import os
from pathlib import Path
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
REPO = "BRAIN_VAULT_DIR is the repo, inside it, or contains it"
MISSING = "BRAIN_VAULT_DIR does not resolve to an existing directory"
UNKNOWN = "live vault path cannot be determined"
WS = "BRAIN_VAULT_DIR has whitespace in a path component"
NOT_LISTED = "not on allowlist"
SKIPS: list[str] = []


class LoopCommandGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        keys = (
            "BRAIN_SECURITY_STATE_DIR", "BRAIN_VAULT_DIR", "XDG_DATA_HOME", "XDG_STATE_HOME",
            "LOCALAPPDATA", "HOME", "USERPROFILE",
        )
        self._saved = {key: os.environ.get(key) for key in keys}
        home = self.root / "home"
        home.mkdir()
        os.environ["HOME"] = str(home)
        os.environ["USERPROFILE"] = str(home)
        for key in ("BRAIN_SECURITY_STATE_DIR", "BRAIN_VAULT_DIR", "XDG_DATA_HOME", "XDG_STATE_HOME", "LOCALAPPDATA"):
            os.environ.pop(key, None)
        self.pointer = gate.live_vault_pointer_file()
        self.pointer.parent.mkdir(parents=True, exist_ok=True)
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
        self.links_ok = True
        self._link_error = ""
        try:
            self.link_live.symlink_to(self.live, target_is_directory=True)
            self.link_copy.symlink_to(self.copy, target_is_directory=True)
            self.via.symlink_to(self.holder, target_is_directory=True)
        except OSError as exc:
            self.links_ok = False
            self._link_error = str(exc)
        self._restore_pointer()
        marker = ROOT / "brain" / "gate-r1-sentinel.md"
        if marker.is_file() and not marker.is_symlink():
            marker.unlink()
        gate.REFUSAL_LOG.clear()

    def _loud_skip(self, name: str, reason: str) -> None:
        print(f"SKIP {name}: {reason}", file=sys.stderr)
        SKIPS.append(name)
        self.skipTest(reason)

    def _restore_pointer(self) -> None:
        pointer = gate.live_vault_pointer_file()
        if pointer.is_symlink():
            pointer.unlink()
        elif pointer.exists():
            try:
                pointer.chmod(0o600)
            except OSError:
                pass
        pointer.parent.mkdir(parents=True, exist_ok=True)
        pointer.write_text(str(self.live.resolve()) + "\n", encoding="utf-8")

    def tearDown(self) -> None:
        for key, value in self._saved.items():
            os.environ.pop(key, None) if value is None else os.environ.__setitem__(key, value)
        self._tmp.cleanup()

    def _exercise(self, command: str, env: dict[str, str] | None, *, spawn: bool, reason: str | None) -> None:
        """Run the real gate. A refusal must leave the live-vault sentinel untouched."""
        before = self.sentinel.stat()
        names = sorted(path.relative_to(self.live).as_posix() for path in self.live.rglob("*"))
        records: list[str] = []
        gate.REFUSAL_LOG.clear()
        code = gate.run_command(command, env=env, records=records)
        now = self.sentinel.stat()
        self.assertEqual((before.st_mtime_ns, before.st_atime_ns), (now.st_mtime_ns, now.st_atime_ns))
        self.assertEqual(names, sorted(path.relative_to(self.live).as_posix() for path in self.live.rglob("*")))
        if spawn:
            self.assertEqual(code, 0, records)
            self.assertEqual(records, [])
            return
        self.assertEqual(code, 2)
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
            ("crlf", str(self.copy) + "\r\n", WS),
            ("leading-tab", "\t" + str(self.copy), WS),
            ("nbsp-component", str(self.holder / "live\u00a0"), WS),
            ("ideo-component", str(self.holder / "live\u3000"), WS),
            ("component-slash", str(self.holder / "live ") + "/", WS),
            ("component-dot", str(self.holder / "live ") + "/.", WS),
            ("cpy-space", str(self.root / "cpy "), WS),
            ("repo-root", str(ROOT), REPO),
            ("repo-scripts", str(ROOT / "scripts"), REPO),
        ]
        spaced = self.root / "live "
        try:
            spaced.mkdir()
        except OSError as exc:
            print(f"SKIP family:live-trailing-space: {exc}", file=sys.stderr)
            SKIPS.append("family:live-trailing-space")
        else:
            refused.append(("live-trailing-space", str(spaced), WS))
        (self.root / "not-a-dir.txt").write_text("x\n", encoding="utf-8")
        for label, raw, reason in refused:
            if label in {"symlink", "symlinked-ancestor"} and not self.links_ok:
                print(f"SKIP family:{label}: {self._link_error}", file=sys.stderr)
                SKIPS.append(f"family:{label}")
                continue
            env = raw if isinstance(raw, dict) or raw is None else {"BRAIN_VAULT_DIR": raw}
            if label == "missing-key":
                env = {}
            with self.subTest(label=label):
                self._exercise(DISTILL, env, spawn=False, reason=reason)
        self._pointer_failures_with_brain_present()
        (self.root / "my copy").mkdir()
        (self.root / f"{ROOT.name}-copy").mkdir()
        (self.holder / "my live").mkdir()
        (self.holder / "sibling").mkdir()
        allowed = [
            ("copy", str(self.copy)),
            ("slash", str(self.copy) + os.sep),
            ("dot", str(self.copy / ".")),
            ("dotdot", str(self.copy / "sub" / "..")),
            ("live-copy", str(self.prefix)),
            ("my-copy", str(self.root / "my copy")),
            ("repo-name-prefix", str(self.root / f"{ROOT.name}-copy")),
            ("my-live", str(self.holder / "my live")),
            ("sibling", str(self.holder / "sibling")),
        ]
        if self.links_ok:
            allowed.append(("link-copy", str(self.link_copy)))
        else:
            print(f"SKIP family:link-copy: {self._link_error}", file=sys.stderr)
            SKIPS.append("family:link-copy")
        for label, raw in allowed:
            with self.subTest(allow=label):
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
                    reason, _checked = gate.refusal_reason(cmd, env)
                    self.assertIsNone(reason)
        self._exercise("python scripts/speed_benchmark.py --extra", {}, spawn=False, reason=NOT_LISTED)
        self._exercise("python tools/measure_laptop.py --vault-copy " + str(self.copy), {"BRAIN_VAULT_DIR": str(self.copy)}, spawn=False, reason=NOT_LISTED)

    def _pointer_failures_with_brain_present(self) -> None:
        """Bad pointer files. repo brain/ exists so a fallback would allow the copy."""
        brain = ROOT / "brain"
        created = not brain.exists()
        brain.mkdir(exist_ok=True)
        marker = brain / "gate-r1-sentinel.md"
        if marker.is_file() and not marker.is_symlink():
            marker.unlink()
        good = str(self.live.resolve()) + "\n"
        real_file = self.pointer.with_name("vault-path-real.txt")
        real_file.write_text(good, encoding="utf-8")
        target = self.root / "target-link"
        if self.links_ok and not target.exists():
            target.symlink_to(self.live, target_is_directory=True)
        cases = {
            "unreadable": self._make_pointer_unreadable,
            "oversize": lambda: self.pointer.write_bytes(b"a" * 4097),
            "non-utf8": lambda: self.pointer.write_bytes(b"\xff"),
            "empty": lambda: self.pointer.write_bytes(b""),
            "multi-line": lambda: self.pointer.write_text("/tmp/one\n/tmp/two\n", encoding="utf-8"),
            "file-symlink": lambda: (self.pointer.unlink(), self.pointer.symlink_to(real_file)),
            "target-symlink": lambda: self.pointer.write_text(str(target) + "\n", encoding="utf-8"),
        }
        self.assertEqual(len(cases), 7)
        try:
            for label, setup in cases.items():
                if label in {"file-symlink", "target-symlink"} and not self.links_ok:
                    print(f"SKIP pointer:{label}: {self._link_error}", file=sys.stderr)
                    SKIPS.append(f"pointer:{label}")
                    continue
                self._restore_pointer()
                setup()
                with self.subTest(pointer=label):
                    try:
                        self._exercise(DISTILL, {"BRAIN_VAULT_DIR": str(self.copy)}, spawn=False, reason=UNKNOWN)
                    finally:
                        self._release_pointer_lock()
                        self._restore_pointer()
        finally:
            if marker.exists():
                marker.unlink()
            if created:
                try:
                    brain.rmdir()
                except OSError:
                    pass

    def _make_pointer_unreadable(self) -> None:
        self.pointer.write_text(str(self.live.resolve()) + "\n", encoding="utf-8")
        if os.name != "nt":
            self.pointer.chmod(0)
            return
        import ctypes

        create = ctypes.WINFUNCTYPE(
            ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
            ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
        )(("CreateFileW", ctypes.windll.kernel32))
        handle = create(str(self.pointer), 0x80000000, 0, None, 3, 0x80, None)
        if handle in (None, ctypes.c_void_p(-1).value):
            raise OSError("could not lock vault-path.txt")
        self._pointer_lock = handle

    def _release_pointer_lock(self) -> None:
        handle = getattr(self, "_pointer_lock", None)
        if not handle:
            return
        import ctypes

        ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(handle))
        self._pointer_lock = None

    def test_decoy_env_does_not_steer_the_live_vault(self) -> None:
        decoy_live = self.root / "decoy-live"
        decoy_live.mkdir()
        decoy_sec = self.root / "decoy-sec"
        decoy_sec.mkdir()
        (decoy_sec / "vault-path.txt").write_text(str(decoy_live.resolve()) + "\n", encoding="utf-8")
        xdg = self.root / "decoy-xdg"
        local = self.root / "decoy-local"
        (xdg / "second-brain" / "brain").mkdir(parents=True)
        (local / "SecondBrain" / "brain").mkdir(parents=True)
        home_b = self.root / "home-b"
        (home_b / ".local" / "state" / "SecondBrain" / "security").mkdir(parents=True)
        live_b = self.root / "live-b"
        live_b.mkdir()
        (home_b / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt").write_text(
            str(live_b.resolve()) + "\n", encoding="utf-8"
        )
        xdg_state = self.root / "xdg-state"
        (xdg_state / "SecondBrain" / "security").mkdir(parents=True)
        xdg_live = self.root / "xdg-live"
        xdg_live.mkdir()
        (xdg_state / "SecondBrain" / "security" / "vault-path.txt").write_text(
            str(xdg_live.resolve()) + "\n", encoding="utf-8"
        )
        local_live = self.root / "local-live"
        local_live.mkdir()
        (local / "SecondBrain" / "security").mkdir(parents=True)
        (local / "SecondBrain" / "security" / "vault-path.txt").write_text(
            str(local_live.resolve()) + "\n", encoding="utf-8"
        )
        os.environ["USERPROFILE"] = os.environ["HOME"]
        os.environ["HOME"] = str(home_b)
        os.environ["BRAIN_SECURITY_STATE_DIR"] = str(decoy_sec)
        os.environ["XDG_STATE_HOME"] = str(xdg_state)
        os.environ["XDG_DATA_HOME"] = str(xdg)
        os.environ["LOCALAPPDATA"] = str(local)
        safe = self.root / "safe-copy"
        safe.mkdir()
        for label, raw in (
            ("real-live", str(self.live)),
            ("security-dir", str(decoy_live)),
            ("decoy-home", str(live_b)),
            ("xdg-state", str(xdg_live)),
            ("localappdata", str(local_live)),
        ):
            with self.subTest(decoy=label):
                self._exercise(DISTILL, {"BRAIN_VAULT_DIR": raw}, spawn=False, reason=OVERLAP)
        self._exercise(DISTILL, {"BRAIN_VAULT_DIR": str(safe)}, spawn=True, reason=None)

    def test_unc_spellings_match_by_identity(self) -> None:
        if os.name != "nt":
            self._loud_skip("test_unc_spellings_match_by_identity", "UNC drive spellings are not available on this OS")
        resolved = str(self.live.resolve())
        if len(resolved) < 3 or resolved[1] != ":":
            self._loud_skip("test_unc_spellings_match_by_identity", f"live path has no drive letter: {resolved}")
        drive, rest = resolved[0], resolved[2:].replace("/", "\\")
        forms = [
            f"\\\\localhost\\{drive}${rest}",
            f"\\\\127.0.0.1\\{drive}${rest}",
            f"\\\\?\\UNC\\localhost\\{drive}${rest}",
        ]
        opened = False
        for raw in forms:
            if not os.path.exists(raw):
                print(f"SKIP test_unc_spellings_match_by_identity:{raw}: path does not exist", file=sys.stderr)
                SKIPS.append(f"unc:{raw}")
                continue
            opened = True
            self._exercise(DISTILL, {"BRAIN_VAULT_DIR": raw}, spawn=False, reason=OVERLAP)
        if not opened:
            self._loud_skip("test_unc_spellings_match_by_identity", "the OS did not expose localhost or 127.0.0.1 admin shares")

    def test_windows_case_prefix_and_junction(self) -> None:
        if os.name != "nt":
            self._loud_skip("test_windows_case_prefix_and_junction", "case-insensitive equality, \\\\?\\ prefix, and junctions are Windows-only")
        flipped = str(self.live)
        flipped = flipped[:1].swapcase() + flipped[1:] if flipped[1:2] == ":" else flipped.swapcase()
        self._exercise(DISTILL, {"BRAIN_VAULT_DIR": flipped}, spawn=False, reason=OVERLAP)
        extended = "\\\\?\\" + str(self.live.resolve()).replace("/", "\\")
        self._exercise(DISTILL, {"BRAIN_VAULT_DIR": extended}, spawn=False, reason=OVERLAP)
        junction = self.root / "live-junction"
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(self.live)], check=False)
        if made.returncode != 0:
            self._loud_skip("test_windows_case_prefix_and_junction:junction", f"junction was not created: {made.returncode}")
        self._exercise(DISTILL, {"BRAIN_VAULT_DIR": str(junction)}, spawn=False, reason=OVERLAP)


def tearDownModule() -> None:
    print(f"SKIP SUMMARY: {len(SKIPS)} skipped", file=sys.stderr)
    for name in SKIPS:
        print(f"SKIPPED {name}", file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
