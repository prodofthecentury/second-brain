"""Ledger integrity suite (card H-20261217-ledger-hardening-v3): buildlog.py check (chain + LEDGER.md render
byte-identity), append-only against the base ref, and the mutant runner. Fake worlds only."""
import importlib.abc, os, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = "buildlog/ledger/entries.jsonl"


def git(repo, *args):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env)


def check_append_only(branch=None, repo=ROOT):
    """Return (ok, message). branch is a branch name (tests only); None: GITHUB_BASE_REF on pull_request, else master.
    BUILDLOG_BASE_REF is never read."""
    if branch is None:
        pr = os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
        branch = os.environ.get("GITHUB_BASE_REF", "") if pr else "master"
    if not branch or ".." in branch or branch.startswith(("/", "refs/")):
        return False, f"append-only: rejected base branch name {branch!r}"
    ref = f"refs/remotes/origin/{branch}"
    r = git(repo, "rev-parse", "--verify", "--quiet", ref + "^{commit}")
    if r.returncode != 0:
        git(repo, "fetch", "--no-tags", "--depth=1", "origin", f"+refs/heads/{branch}:{ref}")
        r = git(repo, "rev-parse", "--verify", "--quiet", ref + "^{commit}")
    if r.returncode != 0:
        return False, f"append-only: base {ref} cannot be resolved (fail closed)"
    sha = r.stdout.decode().strip()
    base = git(repo, "show", f"{sha}:{ENTRIES}")
    try:
        cur = (Path(repo) / ENTRIES).read_bytes()
    except OSError:
        cur = None
    if base.returncode != 0 or cur is None or not cur.startswith(base.stdout):
        return False, f"append-only: FAIL against {ref} {sha} (base ledger not a byte prefix, or a file missing)"
    return True, f"append-only: base {ref} {sha} ({len(base.stdout)} bytes) is a prefix"


def run_check(repo=ROOT):
    return subprocess.run([sys.executable, str(Path(repo) / "buildlog/tools/buildlog.py"), "check"],
                          capture_output=True, text=True)


class NoSympy(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] == "sympy":
            raise ImportError("sympy blocked")


class LedgerIntegrityTests(unittest.TestCase):
    def test_check_and_append_only_in_both_sympy_modes(self):
        try:
            import sympy  # noqa: F401  (SymPy mode: sympy must really import)
            have = True
        except ImportError:
            have = False  # interpreter without SymPy: this run is already the off mode
        print("SymPy in this interpreter:", "imported " + sympy.__version__ if have else "absent/blocked")
        self.assertEqual(have, "sympy" in sys.modules)
        on = (run_check(), check_append_only())
        if not have:
            print(on[0].stdout.strip(), "|", on[1][1])
            self.assertEqual((on[0].returncode, on[1][0]), (0, True), on[0].stdout + on[0].stderr + on[1][1])
            return
        saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k.split(".")[0] == "sympy"}
        sys.meta_path.insert(0, NoSympy())
        try:
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401,F811
            off = (run_check(), check_append_only())
        finally:
            sys.meta_path.pop(0)
            sys.modules.update(saved)
        print(on[0].stdout.strip(), "|", on[1][1])
        self.assertEqual((on[0].returncode, on[1][0]), (0, True), on[0].stdout + on[0].stderr + on[1][1])
        self.assertEqual((off[0].returncode, off[0].stdout, off[1]), (on[0].returncode, on[0].stdout, on[1]))
        print("SymPy on: imported; off: blocked; identical results")

    def test_branch_validator_rejects_invalid_names(self):
        for bad in ("", "..", "master..x", "/master", "refs/heads/master"):
            with self.subTest(branch=bad):
                ok, msg = check_append_only(branch=bad)
                self.assertFalse(ok, msg)
                self.assertTrue(msg.startswith("append-only: rejected base branch name"), msg)

    def test_mutants_all_killed(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import ledger_mutants
        self.assertEqual(ledger_mutants.main(), 0)


if __name__ == "__main__":
    unittest.main()
