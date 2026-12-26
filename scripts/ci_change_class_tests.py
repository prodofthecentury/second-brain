"""CI timeout + docs/ledger fast-path tests. Fake temp dirs only; Windows-safe names."""
from __future__ import annotations
import os, random, subprocess, sys, tempfile, unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ci_change_class as cic  # noqa: E402
CI, SEED = ROOT / ".github" / "workflows" / "ci.yml", 20261226

def git(repo: Path, *args: str) -> None:
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)

def init_repo(root: Path) -> Path:
    repo = (root / "repo").resolve(); repo.mkdir()
    git(repo, "init", "-q", "-b", "master")
    git(repo, "config", "user.email", "ci-fastpath@example.invalid")
    git(repo, "config", "user.name", "ci-fastpath")
    (repo / "docs").mkdir(); (repo / "docs" / "readme.md").write_text("base\n", encoding="utf-8")
    (repo / "scripts").mkdir(); (repo / "scripts" / "app.py").write_text("print(1)\n", encoding="utf-8")
    git(repo, "add", "-A"); git(repo, "commit", "-qm", "base")
    return repo

class CiChangeClassTests(unittest.TestCase):
    def test_fast_full_and_fail_closed_edges(self) -> None:
        for path in ("docs/readme.md", "buildlog/LEDGER.md", "buildlog/ledger/entries.jsonl", "buildlog/QUEUE.md"):
            self.assertTrue(cic.is_fast_path(path), path)
        self.assertEqual(cic.classify_paths(["docs/a.md", "buildlog/cards/H-x.md"]), "fast")
        for path in ("scripts/app.py", "scripts/app_tests.py", ".github/workflows/ci.yml", "pyproject.toml",
                     "uv.lock", "buildlog/tools/buildlog.py", "buildlog/loop-allowlist.txt", "README.md", "docs/tool.py"):
            self.assertEqual(cic.classify_paths(["docs/ok.md", path]), "full", path)
        for path in ("", "../docs/a.md", "docs/../scripts/app.py", "/docs/a.md", "./docs/a.md", "docs\\a.md",
                     "docs/a.md:stream", "Docs/a.md", "docs/a.MD", "docs/", "docs//a.md", "docs/./a.md"):
            self.assertFalse(cic.is_fast_path(path), path)
        self.assertEqual((cic.classify_paths([]), cic.classify_paths(None)), ("full", "full"))

    def test_generated_family_renames_mutants_and_workflow(self) -> None:
        rng = random.Random(SEED)
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
        for i in range(24):
            stem = "".join(rng.choice(alphabet) for _ in range(8))
            prefix, suf = ("docs" if i % 2 == 0 else "buildlog"), (".md", ".txt", ".jsonl")[i % 3]
            self.assertEqual(cic.classify_paths([f"{prefix}/{stem}{suf}"]), "fast")
            neighbour = f"{prefix}/{stem}.py" if i % 2 == 0 else f"scripts/{stem}.md"
            self.assertEqual(cic.classify_paths([neighbour]), "full")
        print(f"generated family seed {SEED}: fast 24, full neighbours 24")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve(); repo = init_repo(root)
            git(repo, "checkout", "-qb", "docs-rename"); git(repo, "mv", "docs/readme.md", "docs/guide.md"); git(repo, "commit", "-qm", "d")
            self.assertEqual(cic.classify_git(repo, "master", "HEAD"), "fast")
            git(repo, "checkout", "-q", "master"); git(repo, "checkout", "-qb", "code-rename")
            git(repo, "mv", "scripts/app.py", "docs/app.md"); git(repo, "commit", "-qm", "c")
            self.assertEqual(set(cic.git_changed_paths(repo, "master", "HEAD") or []), {"scripts/app.py", "docs/app.md"})
            self.assertEqual(cic.classify_git(repo, "master", "HEAD"), "full")
            git(repo, "checkout", "-q", "master"); git(repo, "checkout", "-qb", "docs-to-code")
            git(repo, "mv", "docs/readme.md", "scripts/readme.py"); git(repo, "commit", "-qm", "e")
            self.assertEqual(cic.classify_git(repo, "master", "HEAD"), "full")
            self.assertEqual(cic.classify_git(root / "no-repo", "master", "HEAD"), "full")
            self.assertEqual(cic.classify_git(repo, "master", "master"), "full")
            self.assertIsNone(cic.git_changed_paths(repo, "master..x", "HEAD"))
        src = (ROOT / "scripts" / "ci_change_class.py").read_text(encoding="utf-8")
        mutants = {
            "always_fast": src.replace('return "full"', 'return "fast"'),
            "ignore_rename_old": src.replace('need = 2 if status[0] in ("R", "C") else 1', "need = 1"),
            "py_as_docs": src.replace('FAST_SUFFIXES = (".md", ".txt", ".jsonl")', 'FAST_SUFFIXES = (".md", ".txt", ".jsonl", ".py")'),
            "drop_allowlist_exception": src.replace('FULL_EXACT = frozenset({"buildlog/loop-allowlist.txt"})', "FULL_EXACT = frozenset()"),
        }
        survivors = []
        for name, text in mutants.items():
            self.assertNotEqual(text, src, name)
            ns: dict[str, object] = {}; exec(compile(text, f"<mutant {name}>", "exec"), ns)
            killed = {
                "always_fast": ns["classify_paths"](["scripts/app.py"]) == "fast",
                "ignore_rename_old": ns["parse_name_status_z"](b"R100\0scripts/app.py\0docs/app.md\0") != ["scripts/app.py", "docs/app.md"],
                "py_as_docs": ns["is_fast_path"]("docs/tool.py") is True,
                "drop_allowlist_exception": ns["is_fast_path"]("buildlog/loop-allowlist.txt") is True,
            }[name]
            if not killed:
                survivors.append(name)
        print(f"mutants run {len(mutants)}, survivors {len(survivors)}")
        self.assertEqual(survivors, [])
        text = CI.read_text(encoding="utf-8"); doc = yaml.safe_load(text); head = text.split("jobs:", 1)[0]
        self.assertNotIn("paths:", head); self.assertNotIn("paths-ignore:", head)
        for job_id, job in doc["jobs"].items():
            self.assertIsInstance(job.get("timeout-minutes"), int, job_id)
            for step in job.get("steps") or []:
                if "run" in step:
                    self.assertIsInstance(step.get("timeout-minutes"), int, f"{job_id} {step.get('name')}")
        self.assertEqual(doc["jobs"]["build-and-test"]["timeout-minutes"], 360)
        for needle in ("scripts/ci_change_class.py", "full_matrix != 'false'", "buildlog/tools/buildlog.py check", "if: always()"):
            self.assertIn(needle, text)
        env = dict(os.environ); env.pop("GITHUB_OUTPUT", None)
        run = lambda *a: subprocess.run([sys.executable, str(ROOT / "scripts" / "ci_change_class.py"), *a], capture_output=True, text=True, env=env)
        full, fast = run("--force-full"), run("--paths", "docs/a.md")
        self.assertEqual((full.returncode, "full_matrix=true" in full.stdout, fast.returncode, "full_matrix=false" in fast.stdout), (0, True, 0, True))

if __name__ == "__main__":
    unittest.main()
