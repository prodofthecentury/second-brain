"""Fail-closed tests for the isolated Recall@5 harness. Fake temp vaults only."""
from __future__ import annotations
import ast, json, os, random, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARNESS = ROOT / "scripts" / "safe_recall_at_5.py"
sys.path.insert(0, str(ROOT))
from scripts import safe_recall_at_5 as h  # noqa: E402

def _run(args, env):
    return subprocess.run([sys.executable, str(HARNESS), *args], cwd=str(ROOT), env=env, capture_output=True, text=True)

class SafeRecallAt5Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sb-recall5-test-")
        self.home, self.live = Path(self.tmp) / "home", Path(self.tmp) / "live-vault"
        self.home.mkdir(); self.live.mkdir()
        (self.live / "secret.md").write_text("live secret\n", encoding="utf-8")
        (self.home / ".local" / "state" / "SecondBrain" / "security").mkdir(parents=True)
        (self.home / "AppData" / "Local").mkdir(parents=True)
        self.env = {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home),
                    "LOCALAPPDATA": str(self.home / "AppData" / "Local"),
                    "XDG_STATE_HOME": str(self.home / ".local" / "state"),
                    "XDG_DATA_HOME": str(self.home / ".local" / "share"),
                    "BRAIN_VAULT_DIR": str(self.live), "TMPDIR": self.tmp, "TEMP": self.tmp, "TMP": self.tmp}
        self.before = sorted(p.name for p in self.live.iterdir())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _untouched(self):
        self.assertEqual(sorted(p.name for p in self.live.iterdir()), self.before)

    def test_no_args_refuses(self):
        self.assertEqual(_run([], self.env).returncode, 2); self._untouched()

    def test_live_equal_inside_contains_refused(self):
        inside = self.live / "nested"; inside.mkdir()
        self.before = sorted(p.name for p in self.live.iterdir())
        outside = Path(tempfile.gettempdir()).resolve().parent / "sb-recall5-outside"
        for args in (["--vault", str(self.live)], ["--vault", str(inside)], ["--vault", str(self.tmp)],
                     ["--copy-from", str(self.live)], ["--vault", str(outside)]):
            self.assertEqual(_run(args, self.env).returncode, 2)
        self._untouched()

    def test_symlink_ancestor_refused(self):
        link = Path(self.tmp) / "alias-live"
        try:
            os.symlink(self.live, link, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            self.skipTest("directory symlink not permitted")
        self.assertEqual(_run(["--vault", str(link)], self.env).returncode, 2); self._untouched()

    def test_sibling_temp_copy_allowed_and_deterministic(self):
        src = Path(self.tmp) / "src-copy"; src.mkdir()
        fixture = h.write_fixture(str(src), 20261226)
        a, b = _run(["--copy-from", str(src), "--seed", "20261226"], self.env), _run(["--copy-from", str(src), "--seed", "20261226"], self.env)
        self.assertEqual(a.returncode, 0, a.stderr); self.assertEqual(a.stdout, b.stdout)
        report = json.loads(a.stdout)
        self.assertEqual(report["dataset_sha256"], fixture["dataset_sha256"])
        self.assertEqual(report["recall_at_5"], 1.0); self.assertFalse(report["evaluate_retrieval_ran"]); self._untouched()

    def test_synthetic_reproducible(self):
        a, b = _run(["--synthetic", "--seed", "20261226"], self.env), _run(["--synthetic", "--seed", "20261226"], self.env)
        self.assertEqual((a.returncode, b.returncode), (0, 0), a.stderr + b.stderr)
        self.assertEqual(a.stdout, b.stdout); self.assertEqual(json.loads(a.stdout)["n"], 8)

    def test_generated_family_relations(self):
        rng = random.Random(20261226)
        for i in range(6):
            token = f"fam{rng.randrange(10**6):06d}"
            live, sibling = Path(self.tmp) / f"live-{token}", Path(self.tmp) / f"sib-{token}"
            live.mkdir(); sibling.mkdir(); (live / "x.md").write_text("x\n", encoding="utf-8")
            nested = live / f"in-{token}"; nested.mkdir()
            env = dict(self.env, BRAIN_VAULT_DIR=str(live))
            h.write_fixture(str(sibling), 20261226 + i)
            self.assertEqual(_run(["--vault", str(live)], env).returncode, 2)
            self.assertEqual(_run(["--vault", str(nested)], env).returncode, 2)
            ok = _run(["--vault", str(sibling), "--seed", str(20261226 + i)], env)
            self.assertEqual(ok.returncode, 0, ok.stderr)

    def test_harness_never_loads_evaluate_retrieval(self):
        tree = ast.parse(HARNESS.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertFalse(any("evaluate_retrieval" in a.name for a in node.names))
            if isinstance(node, ast.ImportFrom):
                self.assertNotIn("evaluate_retrieval", node.module or "")
        self.assertNotIn("evaluate_retrieval", sys.modules)

if __name__ == "__main__":
    unittest.main(verbosity=2)
