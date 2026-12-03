"""Generated family for add --from-draft. Not a SymPy suite; test_all runs it once."""
import importlib.util, io, json, os, pathlib, tempfile, unittest
from contextlib import redirect_stdout
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("buildlog_tool", ROOT / "buildlog" / "tools" / "buildlog.py")
bl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bl)

FORGED = ("id", "prev_hash", "hash", "queue_id", "verified", "extra")
ELEVATED = ({"claim_status": "REPRODUCED"}, {"claim_status": "VERIFIED"},
            {"claim_status": "supported"}, {"verdict": "WORKED"}, {"verdict": "VERIFIED"})
BREAKS = ("has\nnewline", "has\rcr", "# title", "  # title")


def clean(**k):
    e = {"author": "laptop", "date": "1999-01-01T00:00+00:00", "area": "process",
         "hypothesis": 'see "pr": "#51"', "tried": {"summary": "C# and issue #3 fixed"},
         "measured": {"command": "NONE: t", "dataset_hash": "NONE", "machine": "box"},
         "result": {"n": "1"}, "verdict": "INCONCLUSIVE", "why": "mid #51",
         "do_not_retry_unless": "Never", "evidence": ["q-012"], "claim_status": "UNVERIFIED"}
    e.update(k)
    return e


class DraftAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = pathlib.Path(self.tmp.name)
        (d / "ledger").mkdir()
        (d / "drafts").mkdir()
        bl.LEDGER = d / "ledger" / "entries.jsonl"
        bl.OUT = d / "LEDGER.md"
        bl.DRAFT_DIR = d / "drafts"
        bl.LEDGER.write_text("", encoding="utf-8")
        bl.QUEUE = d / "QUEUE.md"
        bl.QUEUE.write_text("## Q-012 OPEN\n## Q-302 OPEN\n## Q-003 BLOCKED\n", encoding="utf-8")
        self.d = d

    def _write(self, name, obj):
        p = self.d / "drafts" / name
        p.write_text(json.dumps(obj), encoding="utf-8")
        return p

    def _add(self, name, obj):
        with redirect_stdout(io.StringIO()):
            bl.add_from_draft(self._write(name, obj))

    def _last(self):
        return json.loads(bl.LEDGER.read_text(encoding="utf-8").splitlines()[-1])

    def test_family(self):
        self._add("Q-012-ok.json", clean())
        row = self._last()
        self.assertEqual(row["author"], "Ledger Keeper")
        self.assertFalse(row["date"].startswith("1999"))
        self.assertEqual(row["queue_id"], "Q-12")
        self.assertIn("#51", row["hypothesis"])
        self.assertIn("C#", row["tried"]["summary"])
        self.assertFalse((self.d / "drafts" / "Q-012-ok.json").exists())
        self._add("Q-302-fail.json", clean(verdict="FAILED", evidence=["Q-302"]))
        self.assertEqual(self._last()["verdict"], "FAILED")
        outside = self.d / "Q-303-out.json"
        outside.write_text("{}", encoding="utf-8")
        with self.assertRaises(SystemExit):
            bl.add_from_draft(outside)
        plain = self._write("Q-012-plain.json", clean())
        with self.assertRaises(SystemExit):
            bl.add(plain)
        plain.unlink()
        free = self.d / "entry.json"
        free.write_text(json.dumps(clean(evidence=["note"])), encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            bl.add(free)
        self.assertEqual(self._last()["author"], "laptop")
        real = os.path.normpath(str((self.d / "drafts").resolve()))
        mixed = real[:-6] + "Drafts" + os.sep + "Q-012-c.json"
        with patch.object(bl.os, "name", "nt"):
            self.assertTrue(bl._same_or_child(mixed, real))
        with patch.object(bl.os, "name", "posix"):
            self.assertFalse(bl._same_or_child(mixed, real))
        self.assertTrue(bl._under_drafts(self.d / "drafts" / "Q-012-ok.json"))
        for key in FORGED:
            with self.assertRaises(SystemExit):
                self._add("Q-304-bad.json", clean(**{key: "x"}))
        for elevated in ELEVATED:
            with self.assertRaises(SystemExit):
                self._add("Q-305-bad.json", clean(**elevated))
        for text in BREAKS:
            for field, value in (("hypothesis", text), ("why", text), ("evidence", [text, "q-012"])):
                with self.assertRaises(SystemExit):
                    self._add("Q-012-bad.json", clean(**{field: value}))
        for name, obj in (
            ("Q-012-miss.json", clean(evidence=["Q-99"], hypothesis="other")),
            ("Q-999-none.json", clean(evidence=["Q-999"])),
            ("q-003-block.json", clean(evidence=["Q-3"])),
            ("Q-12-again.json", clean()),
        ):
            with self.assertRaises(SystemExit):
                self._add(name, obj)
        for p in (self.d / "drafts").glob("*.json"):
            if bl._qid(p.name) == "Q-12":
                p.unlink()
        self._write("Q-307-open.json", clean(evidence=["Q-307"]))
        with redirect_stdout(io.StringIO()):
            self.assertTrue(bl.check())
        again = self._write("Q-12-left.json", clean())
        with self.assertRaises(SystemExit):
            bl.add_from_draft(again)
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertFalse(bl.check())
        self.assertIn("Q-12 already has a ledger entry", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
