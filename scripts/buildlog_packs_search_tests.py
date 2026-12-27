"""Opt-in buildlog.py search --packs. Fake tempfile trees only; never the real vault or pack corpus."""
import json, os, random, shutil, stat, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "buildlog" / "tools" / "buildlog.py"
LABEL = "[PACK REFERENCE]"


def _is_link(path):
    if os.path.islink(path):
        return True
    if os.name == "nt":
        try:
            return bool(os.lstat(path).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except OSError:
            return False
    return False


def _dir_link(link, target):
    try:
        os.symlink(str(target), str(link), target_is_directory=True)
        return True
    except OSError:
        if os.name != "nt":
            return False
        proc = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                              capture_output=True, text=True, check=False)
        return proc.returncode == 0 and os.path.lexists(str(link))


def _file_link(link, target):
    try:
        os.symlink(str(target), str(link))
        return True
    except OSError:
        return False


class PacksSearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sb-packs-search-"))
        self.repo = self.tmp / "repo"
        (self.repo / "buildlog" / "tools").mkdir(parents=True)
        (self.repo / "buildlog" / "ledger").mkdir(parents=True)
        shutil.copy2(TOOL, self.repo / "buildlog" / "tools" / "buildlog.py")
        self.packs = self.repo / "knowledge-packs"
        self.packs.mkdir()
        self.outside = self.tmp / "outside"
        self.outside.mkdir()
        self.token = "tok" + "".join(random.choice("abcdef0123456789") for _ in range(12))
        self.other = "nbr" + "".join(random.choice("abcdef0123456789") for _ in range(12))
        self._write_ledger(self.token)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_ledger(self, word):
        entry = {"id": "L-0001", "verdict": "FAILED", "area": "packs",
                 "hypothesis": f"ledger holds {word}", "do_not_retry_unless": "Never"}
        (self.repo / "buildlog" / "ledger" / "entries.jsonl").write_text(
            json.dumps(entry) + "\n", encoding="utf-8")

    def _run(self, *args, script=None):
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["BRAIN_VAULT_DIR"] = str(self.tmp / "no-vault")
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, str(script or (self.repo / "buildlog" / "tools" / "buildlog.py")),
             "search", *args],
            cwd=str(self.repo), capture_output=True, text=True, encoding="utf-8", env=env)

    def _pack(self, rel, text):
        path = self.packs / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_default_search_omits_packs_and_keeps_ledger_lines(self):
        self._pack("hit.md", f"{self.token} {self.token}")
        default = self._run(self.token)
        self.assertEqual(default.returncode, 0, default.stderr)
        self.assertIn("L-0001 [FAILED] packs:", default.stdout)
        self.assertNotIn(LABEL, default.stdout)
        self.assertNotIn("knowledge-packs/", default.stdout)
        usage = self._run()
        self.assertEqual(usage.returncode, 2)

    def test_packs_flag_ranks_and_labels_deterministically(self):
        self._pack("b.md", f"{self.token}")
        self._pack("a.md", f"{self.token} {self.token}")
        self._pack("c.md", f"{self.token}")
        self._pack("skip.txt", f"{self.token} {self.token} {self.token}")
        self._pack("miss.md", self.other)
        first = self._run("--packs", self.token)
        second = self._run("--packs", self.token)
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertTrue(first.stdout.startswith("L-0001 [FAILED] packs:"))
        pack_lines = [ln for ln in first.stdout.splitlines() if LABEL in ln]
        self.assertEqual(
            pack_lines,
            [f"knowledge-packs/a.md  score=2  {LABEL}",
             f"knowledge-packs/b.md  score=1  {LABEL}",
             f"knowledge-packs/c.md  score=1  {LABEL}"])
        for ln in pack_lines:
            self.assertNotRegex(ln, r"\[(WORKED|FAILED|INCONCLUSIVE)\]")

    def test_generated_family_must_fire_and_must_not_fire(self):
        self._pack("family/hit.md", f"alpha {self.token} omega")
        self._pack("family/near.md", f"alpha {self.other} omega")
        (self.packs / "family" / "note.txt").write_text(self.token, encoding="utf-8")
        hit = self._run("--packs", self.token)
        miss = self._run("--packs", self.other)
        self.assertEqual(hit.returncode, 0, hit.stderr)
        self.assertIn(f"knowledge-packs/family/hit.md  score=1  {LABEL}", hit.stdout)
        self.assertNotIn("near.md", hit.stdout)
        self.assertNotIn("note.txt", hit.stdout)
        self.assertIn(f"knowledge-packs/family/near.md  score=1  {LABEL}", miss.stdout)
        self.assertNotIn("hit.md", miss.stdout)

    def test_query_words_are_not_opened_as_paths(self):
        secret = "sec" + self.token
        (self.outside / "secret.md").write_text(secret, encoding="utf-8")
        self._pack("ok.md", "plain pack text")
        traversal = self._run("--packs", "../outside/secret.md")
        self.assertEqual(traversal.returncode, 0, traversal.stderr)
        self.assertNotIn(secret, traversal.stdout)
        self.assertNotIn("secret.md", traversal.stdout)

    def test_symlink_or_junction_is_rejected(self):
        secret = "leak" + self.token
        target = self.outside / "secret.md"
        target.write_text(secret, encoding="utf-8")
        file_link = self.packs / "escape.md"
        dir_link = self.packs / "escape-dir"
        created_file = _file_link(file_link, target)
        created_dir = _dir_link(dir_link, self.outside)
        self.assertTrue(created_file or created_dir, "need a symlink or junction to test rejection")
        if created_file:
            self.assertTrue(_is_link(file_link))
        if created_dir:
            self.assertTrue(_is_link(dir_link))
        proc = self._run("--packs", secret)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertNotIn(secret, proc.stdout)

    def test_packs_root_link_and_missing_root_fail_closed(self):
        self._pack("ok.md", self.token)
        shutil.rmtree(self.packs)
        missing = self._run("--packs", self.token)
        self.assertEqual(missing.returncode, 1, missing.stdout + missing.stderr)
        real = self.tmp / "real-packs"
        real.mkdir()
        (real / "ok.md").write_text(self.token, encoding="utf-8")
        self.assertTrue(_dir_link(self.packs, real), "need a packs-root link or junction")
        linked = self._run("--packs", self.token)
        self.assertEqual(linked.returncode, 1, linked.stdout + linked.stderr)
        self.assertNotIn(LABEL, linked.stdout)

    def test_packs_flag_without_words_is_usage_error(self):
        proc = self._run("--packs")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("search WORD", proc.stdout)

    def test_real_tool_default_search_still_ignores_packs(self):
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["BRAIN_VAULT_DIR"] = str(self.tmp / "no-vault")
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            [sys.executable, str(TOOL), "search", "ledger"],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn(LABEL, proc.stdout)
        self.assertNotIn("[PACK REFERENCE", proc.stdout)


if __name__ == "__main__":
    unittest.main()
