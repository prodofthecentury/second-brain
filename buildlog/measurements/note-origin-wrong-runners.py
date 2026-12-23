"""Seeded wrong runners for the note-origin harness (card H-20261217-note-origin-a1-0a-measure-v2, section 7).
Usage from the repo root: python buildlog/measurements/note-origin-wrong-runners.py <python with sympy installed>
Copies the corpus and runner to a temp dir, applies ONE exact replacement per mutant and runs it with --expect against this tree.
Exit 0 only if the faithful copy passes in both modes, 11 mutant runs ran and 0 exited 0."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE, ROOT = Path(__file__).resolve().parent, Path(__file__).resolve().parents[2]
PY, RUN, COR = sys.argv[1], "note-origin-outcomes.py", "note-origin-corpus.py"
BOTH = ("sympy", "off")
MUTANTS = [  # (id, file, exact old text, new text, modes)
    ("W1_constant", RUN, "    row = rows[name] = run_case(text)", "    row = rows[name] = {c: None for c in COLS + ['in', 'e1', 'e2']}", BOTH),
    ("W2_all_unknown", RUN, '        return ns.get_note("case.md", paths=p).origin', '        return "unknown"', BOTH),
    ("W3_outside_altered", COR, '"# Win\\r\\n"', '"# Win\\n"', BOTH),
    ("W4_dropped_rows", RUN, '"n": len(rows)', '"n": 1136', BOTH),
    ("W5_skipped_edit2", RUN, '            ns.update_note("case.md"', '            (i == 2) or ns.update_note("case.md"', BOTH),
    ("W6_off_loads_sympy", RUN, "    sys.meta_path.insert(0, _Block())", "    import sympy  # noqa: F401", ("off",)),
]
W4_DROP = ("for name, text in corpus.cases().items():", "for name, text in list(corpus.cases().items())[100:]:")
def run(d, mode):
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([PY, str(d / RUN), mode, str(d / f"out-{mode}.json"), "--expect"], env=env, capture_output=True, text=True, cwd=ROOT)
    return p.returncode
def copy(tmp, name, edits=()):
    d = Path(tmp) / name; d.mkdir()
    for f in (RUN, COR):
        text = (HERE / f).read_text(encoding="utf-8")
        for ef, old, new in edits:
            if ef == f:
                assert text.count(old) == 1, (name, old)
                text = text.replace(old, new)
        (d / f).write_text(text, encoding="utf-8")
    return d
with tempfile.TemporaryDirectory(prefix="note-origin-wrong-") as tmp:
    base = {mode: run(copy(tmp, f"faithful-{mode}"), mode) for mode in BOTH}
    print("BASELINE", base)
    if any(base.values()): sys.exit(1)
    ran = survived = 0
    for mid, f, old, new, modes in MUTANTS:
        edits = [(f, old, new)] + ([(RUN, *W4_DROP)] if mid == "W4_dropped_rows" else [])
        d = copy(tmp, mid, edits)
        for mode in modes:
            rc = run(d, mode)
            ran, survived = ran + 1, survived + (rc == 0)
            print(mid, mode, "rc", rc)
print("MUTANT_RUNS", ran, "SURVIVED", survived)
sys.exit(0 if ran == 11 and survived == 0 else 1)
