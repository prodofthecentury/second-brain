"""Generated family for add --from-draft. Not a SymPy suite; test_all runs it once."""
import importlib.util, io, json, pathlib, tempfile, unittest
from contextlib import redirect_stdout

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("buildlog_tool", ROOT / "buildlog" / "tools" / "buildlog.py")
bl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bl)

FORGED = ("id", "prev_hash", "hash", "queue_id", "verified", "extra")
ELEVATED = ({"claim_status": "REPRODUCED"}, {"claim_status": "VERIFIED"},
            {"claim_status": "supported"}, {"verdict": "WORKED"}, {"verdict": "VERIFIED"})
BREAKS = ("# title", "line\n# title", "a | b", "see <b>x</b>")


def clean(**k):
    e = {"author": "laptop", "date": "1999-01-01T00:00+00:00", "area": "process",
         "hypothesis": "see item #3", "tried": {"summary": "3 < 4"},
         "measured": {"command": "NONE: t", "dataset_hash": "NONE", "machine": "box"},
         "result": {"n": "1"}, "verdict": "INCONCLUSIVE", "why": "plain",
         "do_not_retry_unless": "Never", "evidence": ["n"], "claim_status": "UNVERIFIED"}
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
        self._add("Q-301-ok.json", clean())
        row = self._last()
        self.assertEqual(row["author"], "Ledger Keeper")
        self.assertFalse(row["date"].startswith("1999"))
        self.assertEqual(row["queue_id"], "Q-301")
        self.assertIn("#3", row["hypothesis"])
        self.assertFalse((self.d / "drafts" / "Q-301-ok.json").exists())
        self._add("Q-302-fail.json", clean(verdict="FAILED"))
        self.assertEqual(self._last()["verdict"], "FAILED")
        outside = self.d / "Q-303-out.json"
        outside.write_text("{}", encoding="utf-8")
        with self.assertRaises(SystemExit):
            bl.add_from_draft(outside)
        for key in FORGED:
            with self.assertRaises(SystemExit):
                self._add("Q-304-bad.json", clean(**{key: "x"}))
        for patch in ELEVATED:
            with self.assertRaises(SystemExit):
                self._add("Q-305-bad.json", clean(**patch))
        for text in BREAKS:
            for field, value in (("hypothesis", text), ("why", text), ("evidence", [text])):
                with self.assertRaises(SystemExit):
                    self._add("Q-306-bad.json", clean(**{field: value}))
        self._write("Q-307-open.json", clean())
        with redirect_stdout(io.StringIO()):
            self.assertTrue(bl.check())
        again = self._write("Q-301-again.json", clean())
        with self.assertRaises(SystemExit):
            bl.add_from_draft(again)
        self.assertTrue(again.exists())
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertFalse(bl.check())
        self.assertIn("Q-301 already has a ledger entry", buf.getvalue())
        self.assertEqual(sum(1 for _ in bl.LEDGER.read_text(encoding="utf-8").splitlines() if _.strip()), 2)


if __name__ == "__main__":
    unittest.main()
