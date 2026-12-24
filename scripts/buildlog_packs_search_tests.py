"""Deterministic unit tests for `buildlog.py search` and its opt-in `--packs` flag.

These tests run in a fake world only: BRAIN_VAULT_DIR is pointed at a nonexistent
subpath of a freshly-created temp directory, PYTHONDONTWRITEBYTECODE=1 so no
.pyc files land anywhere, and the real owner vault is never touched. No /tmp
path is hardcoded; tempfile.mkdtemp picks the platform's temp root.

Covered:
- Default `search WORD` output is 100% unchanged (no PACK_LABEL ever appears
  without `--packs`, and every printed line names a ledger id).
- Opt-in `search --packs WORD` adds pack reference lines carrying the exact
  `[PACK REFERENCE — NOT A LEDGER VERDICT]` label and, where present, the
  chunk's YAML-frontmatter `claim_status` value.
- Pack lines never carry a ledger verdict token (WORKED/FAILED/INCONCLUSIVE).
- The structural label never collides with the ledger's own search output.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDLOG = ROOT / "buildlog" / "tools" / "buildlog.py"
PACK_LABEL = "[PACK REFERENCE \u2014 NOT A LEDGER VERDICT]"
LEDGER_VERDICT_TOKENS = ("WORKED", "FAILED", "INCONCLUSIVE")
LEDGER_ID_RE = re.compile(r"^L-\d{4}\s")


class BuildlogSearchPacksTests(unittest.TestCase):
    """buildlog.py `search` default is unchanged; `--packs` adds labelled pack hits."""

    @classmethod
    def setUpClass(cls):
        cls._tmp_root = tempfile.mkdtemp(prefix="sb-buildlog-packs-search-")
        cls._fake_vault = os.path.join(cls._tmp_root, "nonexistent-vault-dir")
        assert not os.path.exists(cls._fake_vault), "fake vault must not exist on disk"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._tmp_root, ignore_errors=True)

    def _run(self, *args):
        env = os.environ.copy()
        env["BRAIN_VAULT_DIR"] = self._fake_vault
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        proc = subprocess.run(
            [sys.executable, str(BUILDLOG), "search", *args],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(os.path.exists(self._fake_vault), "fake vault must stay nonexistent")
        return proc.stdout

    def _ledger_lines(self, out):
        return [ln for ln in out.splitlines() if LEDGER_ID_RE.match(ln)]

    def _pack_lines(self, out):
        return [ln for ln in out.splitlines() if PACK_LABEL in ln]

    def test_default_search_matches_pack_only_term_is_empty(self):
        """`mem0` is pack-only; default search must print nothing and never leak PACK_LABEL."""
        out = self._run("mem0")
        self.assertEqual(out.strip(), "", f"default search leaked output: {out!r}")
        self.assertNotIn(PACK_LABEL, out)

    def test_default_search_shared_term_only_prints_ledger_ids(self):
        """`ledger` hits ledger entries; default search prints ledger lines only, never PACK_LABEL."""
        out = self._run("ledger")
        self.assertNotIn(PACK_LABEL, out, "default search must not label anything as pack reference")
        ledger_lines = self._ledger_lines(out)
        self.assertGreater(len(ledger_lines), 0, out)
        for ln in ledger_lines:
            self.assertRegex(ln, r"^L-\d{4} \[(WORKED|FAILED|INCONCLUSIVE)\] ", ln)

    def test_packs_flag_adds_pack_hits_with_label(self):
        """`--packs mem0` adds pack lines, each carrying the exact PACK_LABEL."""
        out = self._run("--packs", "mem0")
        pack_lines = self._pack_lines(out)
        self.assertGreater(len(pack_lines), 0, out)
        for ln in pack_lines:
            self.assertIn(PACK_LABEL, ln, ln)
            self.assertTrue(ln.startswith("knowledge-packs/"), ln)
            for token in LEDGER_VERDICT_TOKENS:
                self.assertNotRegex(ln, rf"\[{token}\]", f"pack line used a verdict token: {ln!r}")
            self.assertFalse(LEDGER_ID_RE.match(ln), f"pack line began with a ledger id: {ln!r}")

    def test_packs_flag_preserves_claim_status_when_frontmatter_declares_one(self):
        """A pack chunk with `claim_status: supported` must emit `claim_status=supported`."""
        out = self._run("--packs", "mem0")
        with_status = [ln for ln in self._pack_lines(out) if "claim_status=" in ln]
        self.assertGreater(len(with_status), 0, out)
        for ln in with_status:
            self.assertIn("claim_status=supported", ln,
                          "preserved claim_status must match the frontmatter value exactly")

    def test_packs_flag_also_runs_default_ledger_search_for_shared_term(self):
        """`--packs ledger` keeps the default ledger output and adds labelled pack lines below."""
        default = self._run("ledger")
        both = self._run("--packs", "ledger")
        self.assertIn(default.strip(), both,
                      "--packs must not change the default ledger search output")
        self.assertGreater(len(self._pack_lines(both)), 0, both)
        self.assertEqual(len(self._pack_lines(default)), 0, default)

    def test_packs_flag_on_pack_only_term_prints_pack_hits_but_no_ledger_ids(self):
        """A pack-only term under `--packs` prints only pack reference lines."""
        out = self._run("--packs", "libretexts")
        self.assertEqual(self._ledger_lines(out), [], out)
        pack_lines = self._pack_lines(out)
        self.assertGreater(len(pack_lines), 0, out)
        for ln in pack_lines:
            self.assertIn(PACK_LABEL, ln)

    def test_packs_label_never_appears_in_default_search(self):
        """Structural guard: PACK_LABEL must only appear when `--packs` is explicitly passed."""
        for term in ("mem0", "ledger", "libretexts", "pack"):
            with self.subTest(term=term):
                self.assertNotIn(PACK_LABEL, self._run(term))


if __name__ == "__main__":
    unittest.main()
