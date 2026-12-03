from __future__ import annotations
import os, shutil, subprocess, sys, tempfile, unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.smoke_vault_guard import enforce_smoke_vault_guard, read_pointer_text, vault_refusal  # noqa: E402
GUARD = ROOT / "scripts" / "smoke_vault_guard.py"

class GuardTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.sys_temp, self.home = self.base / "sys-temp", self.base / "home"
        self.good, self.live = self.sys_temp / "copy", self.base / "state" / "live-vault"
        self.checkout, self.main = self.base / "checkout", self.base / "main-checkout"
        for path in (self.good, self.live, self.home, self.checkout, self.main):
            path.mkdir(parents=True)
        self.state = self.base / "security"
        self.state.mkdir()
        (self.state / "vault-path.txt").write_text(str(self.live) + "\n", encoding="utf-8")
        self._env = mock.patch.dict(os.environ, {
            "BRAIN_SECURITY_STATE_DIR": str(self.state), "BRAIN_VAULT_DIR": str(self.good),
            "HOME": str(self.home), "USERPROFILE": str(self.home),
            "XDG_DATA_HOME": str(self.base / "xdg"), "LOCALAPPDATA": str(self.base / "local"),
            "RUNNER_TEMP": "", "TMPDIR": "", "TEMP": "", "TMP": ""}, clear=False)
        self._env.start()
        self._temp = mock.patch("scripts.smoke_vault_guard.tempfile_gettempdir", return_value=str(self.sys_temp))
        self.tempdir = self._temp.start()
    def tearDown(self):
        self._temp.stop(); self._env.stop(); self._tmp.cleanup()
    def _code(self, brain, repo=None):
        if brain is None: os.environ.pop("BRAIN_VAULT_DIR", None)
        else: os.environ["BRAIN_VAULT_DIR"] = brain
        return vault_refusal(str(repo or self.checkout), require_temp=True)
    def test_family_and_roots(self):
        sibling = self.sys_temp / "copy-sibling"; sibling.mkdir()
        rows = [(None, "unset"), (str(self.live), "equals_live_vault"), (str(self.live / "n"), "inside_live_vault"),
                (str(self.live.parent), "contains_live_vault"), (str(self.good), None), (str(sibling), None), (str(self.sys_temp), "not_temp")]
        for brain, expect in rows:
            self.assertEqual(self._code(brain), expect, brain)
        case_name = self.live.parent / self.live.name.swapcase()
        case_expect = "equals_live_vault" if os.name == "nt" or sys.platform == "darwin" else "not_temp"
        self.assertEqual(self._code(str(case_name)), case_expect)
        os.environ["XDG_DATA_HOME"] = str(self.base / "share")
        self.assertEqual(self._code(str(self.base / "share" / "second-brain" / "brain")), "installed_default")
        self.assertEqual(self._code(str(self.checkout)), "repo_root")
        self.assertEqual(self._code(str(self.home)), "home")
        (self.state / "vault-path.txt").write_text("\n", encoding="utf-8")
        os.environ["RUNNER_TEMP"] = "/"; self.tempdir.return_value = "/"
        self.assertEqual(self._code(str(self.good)), "not_temp")
        (self.state / "vault-path.txt").write_text(str(self.live) + "\n", encoding="utf-8")
        self.tempdir.return_value = str(self.base / "missing-temp")
        rel = self.base / "rel-temp"; (rel / "child").mkdir(parents=True)
        os.environ["RUNNER_TEMP"] = "rel-temp"; cwd = os.getcwd(); os.chdir(self.base)
        try: self.assertEqual(self._code(str(rel / "child")), "not_temp")
        finally: os.chdir(cwd)
        os.environ["RUNNER_TEMP"] = str(self.base / "missing-temp")
        self.assertEqual(self._code(str(self.base / "missing-temp" / "child")), "not_temp")
    def test_narrow_live_and_main(self):
        other = self.base / "other-temp"; (other / "child").mkdir(parents=True)
        os.environ["RUNNER_TEMP"] = str(other)
        self.assertEqual(self._code(str(self.good)), "not_temp")
        self.assertEqual(self._code(str(other / "child")), "not_temp")
        os.environ["RUNNER_TEMP"] = ""
        self.tempdir.return_value = str(self.live.parent)
        self.assertEqual(self._code(str(self.live.parent / "not-the-vault")), "not_temp")
        self.tempdir.return_value = str(self.base / "missing-temp")
        os.environ["RUNNER_TEMP"] = str(self.sys_temp)
        self.assertIsNone(self._code(str(self.good)))
        (self.main / "a.txt").write_text("a\n", encoding="utf-8")
        sh = "git init -q . && git config user.email t@example.com && git config user.name t && git add a.txt && git commit -q -m a"
        subprocess.run(sh, cwd=self.main, shell=True, check=True)
        work = self.base / "work"
        subprocess.run(["git", "-C", str(self.main), "worktree", "add", "-q", str(work), "HEAD"], check=True)
        os.environ["RUNNER_TEMP"] = ""
        self.assertEqual(self._code(str(self.main / "brain"), repo=work), "main_checkout")
        with mock.patch("scripts.smoke_vault_guard.subprocess.run", side_effect=OSError):
            self.assertEqual(self._code(str(self.main / "brain"), repo=work), "not_temp")
    def test_exit_and_no_config_import(self):
        self.assertEqual(read_pointer_text(), str(self.live))
        with mock.patch("sys.stdout") as out:
            enforce_smoke_vault_guard()
        out.write.assert_not_called()
        os.environ.pop("BRAIN_VAULT_DIR", None)
        with self.assertRaises(SystemExit):
            enforce_smoke_vault_guard()
        env = os.environ.copy(); env.pop("BRAIN_VAULT_DIR", None)
        proc = subprocess.run([sys.executable, "-c",
            "import runpy,sys\ntry:\n runpy.run_path('scripts/smoke_test.py', run_name='notmain')\nexcept SystemExit:\n pass\nprint('CONFIG', 'scripts.config' in sys.modules)"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        self.assertIn("CONFIG False", proc.stdout)
        self.assertNotIn(str(self.live), proc.stdout + proc.stderr)
    def test_strace_never_touches_live(self):
        if shutil.which("strace") is None:
            self.skipTest("strace is not installed and .github cannot be edited to add it")
        marker = f"sb-decoy-vault-{os.getpid()}"
        decoy = self.base / marker / "vault"
        decoy.mkdir(parents=True)
        (self.state / "vault-path.txt").write_text(str(decoy) + "\n", encoding="utf-8")
        for brain in (None, str(self.good), str(decoy)):
            for off in (False, True):
                env = os.environ.copy(); env["BRAIN_SECURITY_STATE_DIR"] = str(self.state)
                env["TMPDIR"] = str(self.sys_temp); env["RUNNER_TEMP"] = ""; env["TEMP"] = ""; env["TMP"] = ""
                env.pop("BRAIN_VAULT_DIR", None) if brain is None else env.__setitem__("BRAIN_VAULT_DIR", brain)
                if off: env["PYTHONNOUSERSITE"] = "1"
                log = self.base / "strace.log"
                proc = subprocess.run(["strace", "-f", "-e", "trace=file", "-o", str(log), sys.executable, str(ROOT / "scripts" / "smoke_test.py")],
                    cwd=ROOT, env=env, capture_output=True, text=True, timeout=180)
                hits = [line for line in log.read_text(encoding="utf-8", errors="replace").splitlines() if marker in line and not line.strip().startswith("execve(")]
                self.assertEqual(hits, [])
                if brain != str(self.good): self.assertNotEqual(proc.returncode, 0)
                else:
                    self.assertNotIn("VAULT_GUARD", proc.stdout)
                    if not off: self.assertEqual(proc.returncode, 0, proc.stderr[-200:])
    def test_both_sympy_modes(self):
        self.assertIsNone(self._code(str(self.good)))
        with _sympy_blocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            self.assertEqual(self._code(None), "unset")

@contextmanager
def _sympy_blocked():
    import builtins
    real, saved = builtins.__import__, {k: sys.modules.pop(k) for k in list(sys.modules) if k == "sympy" or k.startswith("sympy.")}
    def blocked(name, *args, **kwargs):
        if name == "sympy" or name.startswith("sympy."): raise ImportError("sympy blocked")
        return real(name, *args, **kwargs)
    builtins.__import__ = blocked
    try: yield
    finally:
        builtins.__import__ = real; sys.modules.update(saved)

def _mutate() -> int:
    lines = GUARD.read_text(encoding="utf-8").splitlines(True)
    tags = [(i, line.split("# mut:", 1)[1].strip()) for i, line in enumerate(lines) if "# mut:" in line]
    failed = []
    for index, tag in tags:
        original, indent = lines[index], lines[index][:len(lines[index]) - len(lines[index].lstrip())]
        lines[index] = indent + ("pass\n" if "return None" in original else "return None\n")
        GUARD.write_text("".join(lines), encoding="utf-8")
        proc = subprocess.run([sys.executable, "-m", "unittest", "scripts.smoke_vault_guard_tests", "-q"], cwd=ROOT, capture_output=True, text=True)
        lines[index] = original
        GUARD.write_text("".join(lines), encoding="utf-8")
        print(("KILLED " if proc.returncode else "SURVIVED ") + tag)
        failed += [tag] if proc.returncode == 0 else []
    print(f"killed={len(tags) - len(failed)} survived={len(failed)} total={len(tags)}")
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(_mutate()) if "--mutate" in sys.argv else unittest.main()
