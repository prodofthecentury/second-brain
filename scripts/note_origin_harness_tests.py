"""Freeze check for the note-origin measurement harness (card H-20261217-note-origin-a1-0a-measure-v2, section 7).
Pins the sha256 of the 3 buildlog/measurements note-origin files and of this file (self-pin over this file with the SELF_SHA256
value blanked), reruns the corpus dump check and checks the 4 outside shapes. Named LIMIT (ruling 1e949a23): this file can be
edited together with its pins; protection rests on review and the stated-change rule (e4803605). CI checks hashes only;
every later note-origin PR reruns note-origin-outcomes.py --expect in both SymPy modes."""
import hashlib, importlib.util, re, unittest
from pathlib import Path
M = Path(__file__).resolve().parents[1] / "buildlog" / "measurements"
PINS = {"note-origin-corpus.py": "36085e8f19d581a58fc30a3015c25d475dc7b27b99c4bc009ed024893e5ef44d", "note-origin-outcomes.py": "74f022f163b90f2b4012eee5b854abcdffdf42cdeb8f87f2f4a84597fc99df23", "note-origin-wrong-runners.py": "305d69f95f670572e0993f7d076753c88e81211a67fbe92ebe10044831e1a65c"}
SELF_SHA256 = "f3a6d3e42a54e2adf89db76c2a47a5cdbf5bf6b444e03219ff727f9e30dda3f8"
DUMP_SHA256 = "ebcb0d27ab1d07a78426f313b43a04e7ba1c088e2f615f26d393ba1891101271"
OUTSIDE = {"outside_plain": "adccbad51923167d939fc4a36dd222f3927e884ac52290e2063c880adc3be062",
           "outside_notepad_bom_crlf": "b5efa487250cc6d2471a8810d0f218e9556941ac0efa5e5525241abc263d7cdd",
           "outside_obsidian_template": "62ab6afb6e81fd1715e9a10d7cd006d77a2275f751ab27322b88cf2270fd044e",
           "outside_crlf_plain": "bb0449411599e637fa8e94ec64da92babd096cfd13a7be1aa28fb79287da877f"}
def sha(b): return hashlib.sha256(b).hexdigest()
class NoteOriginHarnessFreezeTests(unittest.TestCase):
    def test_harness_files_match_pins(self):
        for name, want in PINS.items():
            self.assertEqual(sha((M / name).read_bytes()), want, f"{name} changed: count and state it, rerun --expect both modes")
    def test_this_file_matches_self_pin(self):
        blanked = re.sub(rb'SELF_SHA256 = "[0-9a-f]{64}"', b'SELF_SHA256 = ""', Path(__file__).read_bytes(), count=1)
        self.assertEqual(sha(blanked), SELF_SHA256)
    def test_corpus_dump_and_outside_shapes(self):
        spec = importlib.util.spec_from_file_location("note_origin_corpus", M / "note-origin-corpus.py")
        corpus = importlib.util.module_from_spec(spec); spec.loader.exec_module(corpus)
        self.assertEqual(corpus.dump_sha256(), DUMP_SHA256)
        self.assertEqual({k: sha(v.encode("utf-8")) for k, v in corpus.OUTSIDE.items()}, OUTSIDE)
        self.assertEqual(len(corpus.cases()), 1136)
if __name__ == "__main__":
    unittest.main()
