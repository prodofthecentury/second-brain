"""Note-origin mutant harness (card H-20261224-note-origin-a1-0b-2). Works on temp copies of this repo, never on a vault.
Usage: note-origin-mutants.py --self-check | <part>
The pre-check refuses a mutant unless a recorded outcome changes or read_recorded_origin gains calls (runtime spy).
The AST backstop only reports its hits: it cannot pass or refuse a mutant."""
import ast, json, os, re, shutil, stat, subprocess, sys, tempfile, types
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
MEASURE = ROOT / "buildlog" / "measurements"
RUNNER = str(MEASURE / "note-origin-outcomes.py")
READER, NOTES, PREFIX = "read_recorded_origin", "scripts/notes_store.py", "note-origin-mutants-"
SKIP = {".git", ".venv", "__pycache__", "node_modules"}
PARTS = {"0b-2": [], "A1a-1": [
    ["M01", "scripts/notes_store.py", "    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"", "    return \"owner_note\"", 9, "scripts/note_origin_reader_tests.py"],
    ["M02", "scripts/notes_store.py", "    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"", "    return seen[0]", 9, "scripts/note_origin_reader_tests.py"],
    ["M03", "scripts/notes_store.py", "    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"", "    return \"unknown\"", 9, "scripts/note_origin_reader_tests.py"],
    ["M04", "scripts/notes_store.py", "        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n", "        pass\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M05", "scripts/notes_store.py", "    distinct = set(seen)\n", "    seen = seen[-1:]\n    distinct = set(seen)\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M06", "scripts/notes_store.py", "    distinct = set(seen)\n", "    seen = seen[:1]\n    distinct = set(seen)\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M13", "scripts/notes_store.py", "        return seen[0] if seen else \"owner_note\"", "        return seen[0] if seen else \"unknown\"", 9, "scripts/note_origin_reader_tests.py"],
    ["M14", "scripts/notes_store.py", "                if value == [] or value == \"\":\n                    items.append(\"owner_note\")", "                if value == [] or value == \"\":\n                    items.append(\"unknown\")", 9, "scripts/note_origin_reader_tests.py"],
    ["M15", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())", "                elif isinstance(value, str) and value.strip() in NOTE_ORIGINS:\n                    items.append(value.strip())", 9, "scripts/note_origin_reader_tests.py"],
    ["M16", "scripts/notes_store.py", "    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n", "    seen = _origin_items(split[0] if split else None)[-1:]\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])[-1:]\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M17", "scripts/notes_store.py", "            seen += _origin_items(lines[1:end])\n", "            pass\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M18", "scripts/notes_store.py", "    seen = _origin_items(split[0] if split else None)\n", "    seen = []\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M21", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())", "                elif False:\n                    items.append(value.strip())", 9, "scripts/note_origin_reader_tests.py"],
    ["M24", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())\n                else:\n                    items.append(\"unknown\")\n        i = j if match else i + 1\n    return items\n\n\ndef read_recorded_origin(text: str) -> str:\n    \"\"\"The one reader of a note's recorded origin. Every origin value in both readings counts.\"\"\"\n    split = split_frontmatter(text)\n    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n    distinct = set(seen)\n    if len(distinct) <= 1:\n        return seen[0] if seen else \"owner_note\"\n    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            return reading\n    return \"owner_import\" if \"owner_import\" in distinct else \"unknown\"\n", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value)\n                else:\n                    items.append(\"unknown\")\n        i = j if match else i + 1\n    return items\n\n\ndef read_recorded_origin(text: str) -> str:\n    \"\"\"The one reader of a note's recorded origin. Every origin value in both readings counts.\"\"\"\n    split = split_frontmatter(text)\n    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n    distinct = set(seen)\n    if len(distinct) <= 1:\n        result = seen[0] if seen else \"owner_note\"\n    for reading in seen:\n        if reading in _NOT_OWNER_WRITTEN:\n            result = reading\n            break\n    else:\n        result = \"owner_import\" if \"owner_import\" in distinct else \"unknown\"\n    return result.strip() if isinstance(result, str) and result not in NOTE_ORIGINS and result.strip() in _NOT_OWNER_WRITTEN else result\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M25", "scripts/notes_store.py", "    raw_meta, body_lines = parsed\n", "    raw_meta, body_lines = parsed\n    meta_probe = read_recorded_origin(text)\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M26", "scripts/notes_store.py", "    seen = _origin_items(split[0] if split else None)\n    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n", "    lines = [ln[:-1] if ln.endswith(\"\\r\") else ln for ln in (text or \"\").strip().split(\"\\n\")]\n    seen = []\n    if lines and lines[0].strip() == \"---\":\n        end = next((i for i, ln in enumerate(lines[1:], start=1) if ln.strip() == \"---\"), None)\n        if end is not None:\n            seen += _origin_items(lines[1:end])\n    seen += _origin_items(split[0] if split else None)\n", 9, "scripts/note_origin_reader_tests.py"],
    ["M27", "scripts/notes_store.py", "    raw_meta, body_lines = parsed\n", "    raw_meta, body_lines = parsed\n    meta_probe = getattr(sys.modules[__name__], \"read_recorded_\" + \"origin\")(text)\n", 9, "scripts/note_origin_reader_tests.py"]],  # part -> [(id, file, old, new, declared N, test module: repo-relative or absolute path)]
"A1a-2a": [
    ["M09", "scripts/notes_store.py", "    meta[\"origin\"] = read_recorded_origin(text)\n", "    meta[\"origin\"] = str(parse_frontmatter_values(raw_meta).get(\"origin\") or \"owner_note\")\n", 11, "scripts/note_origin_wiring_tests.py"],
    ["M19", "scripts/notes_store.py", ", \"origin\": read_recorded_origin(text)}, text or \"\"", ", \"origin\": \"unknown\"}, text or \"\"", 11, "scripts/note_origin_wiring_tests.py"],
    ["M10", "scripts/notes_store.py", "        preserved_atom_origin = atom_origin_map.get(str(parent_rec.origin or \"\").strip(), \"imported_unknown\")", "        preserved_atom_origin = atom_origin_map.get(str(parent_rec.origin or \"\").strip(), \"user_local\")", 11, "scripts/note_origin_wiring_tests.py"],
    ["M11", "scripts/notes_store.py", "    return ORIGIN_LABELS.get(origin, \"origin: unknown, unverified\")", "    return ORIGIN_LABELS[\"owner_note\"]", 11, "scripts/note_origin_wiring_tests.py"],
    ["M20", "scripts/notes_store.py", "    return ORIGIN_LABELS.get(origin, \"origin: unknown, unverified\")", "    return ORIGIN_LABELS.get(origin, \"origin: owner_note, unverified\")", 11, "scripts/note_origin_wiring_tests.py"],
    ["M22", "scripts/streaming_chat.py", "\"origin_label\": note_origin_label(rec.origin)", "\"origin_label\": note_origin_label(\"owner_note\")", 11, "scripts/note_origin_wiring_tests.py"],
    ["M23", "scripts/notes_store.py", "    \"agent_capture\": \"origin: agent_capture, not owner-written, unverified\",", "    \"agent_capture\": \"origin: agent_capture, unverified\",", 11, "scripts/note_origin_wiring_tests.py"],
    ["M21", "scripts/notes_store.py", "                elif isinstance(value, str) and value.strip() in _NOT_OWNER_WRITTEN:\n                    items.append(value.strip())", "                elif False:\n                    items.append(value.strip())", 11, "scripts/note_origin_wiring_tests.py"]
]}
CLEAN = {}  # clean tree -> (outcome rows, spy calls, backstop hits), for the life of this process
SPY = r'''import runpy, sys
R = sys.argv[1]; sys.argv = sys.argv[1:]
from scripts import notes_store as ns
calls = "off"
if hasattr(ns, "read_recorded_origin"):
    calls, real = 0, ns.read_recorded_origin
    def spy(*a, **k):
        global calls
        calls += sys._getframe(1).f_code.co_filename != R  # the runner's own reader column is not a caller
        return real(*a, **k)
    ns.read_recorded_origin = spy
try: runpy.run_path(R, run_name="__main__")
finally: print("SPY", calls, file=sys.stderr)
'''
class Stop(Exception): pass
def table():
    p = MEASURE / "note-origin-family-table.py"
    m = types.ModuleType("note_origin_family_table"); m.__file__ = str(p)
    exec(compile(p.read_text(encoding="utf-8"), str(p), "exec"), m.__dict__); return m
def copy(dest):
    skip = lambda d, names: [n for n in names if n in SKIP or (n == "brain" and Path(d) == ROOT)]
    shutil.copytree(ROOT, dest, ignore=skip, symlinks=True)
def remove(path):
    def writable(fn, p, _):  # Windows refuses to delete read-only files
        os.chmod(p, stat.S_IWRITE); fn(p)
    shutil.rmtree(path, **{"onexc" if sys.version_info >= (3, 12) else "onerror": writable})
def child(tree, work, *args):
    env = dict(os.environ, PYTHONPATH=str(tree), PYTHONDONTWRITEBYTECODE="1", BRAIN_VAULT_DIR=os.path.join(work, "no-vault"))
    return subprocess.run([sys.executable, *args], cwd=tree, env=env, capture_output=True, encoding="utf-8", errors="replace")
def apply(tree, file, old, new):
    f = Path(tree, file); s = f.read_text(encoding="utf-8")
    if s.count(old) != 1: raise Stop(f"replacement matched {s.count(old)} times in {file}, need exactly 1")
    f.write_text(s.replace(old, new), encoding="utf-8")
def outcomes(tree, work, clean):
    out = os.path.join(work, "clean.json" if clean else "mutant.json")
    r = child(tree, work, "-c", SPY, RUNNER, "sympy", out)
    spy = re.findall(r"^SPY (\d+|off)$", r.stderr, re.M)
    if not os.path.isfile(out) or len(spy) != 1 or (clean and r.returncode): raise Stop(f"outcome runner failed rc={r.returncode}: {r.stderr[-300:]}")
    return json.loads(Path(out).read_text(encoding="utf-8"))["rows"], spy[0]
def backstop(tree):
    hits = 0
    for p in [*Path(tree, "scripts").rglob("*.py"), *Path(tree).glob("*.py")]:
        if "__pycache__" in p.parts: continue
        for x in ast.walk(ast.parse(p.read_bytes())):
            hits += READER in (getattr(x, "id", None), getattr(x, "attr", None), getattr(x, "value", None)) or (isinstance(x, ast.alias) and x.name == READER)
    return hits
def precheck(name, clean, mutant, work):
    if str(clean) not in CLEAN: CLEAN[str(clean)] = (*outcomes(clean, work, True), backstop(clean))
    rows, spy, hits = CLEAN[str(clean)]; rows2, spy2 = outcomes(mutant, work, False)
    changed = sum(rows.get(k) != rows2.get(k) for k in set(rows) | set(rows2))
    caller = spy2 != "off" and int(spy2) > int(spy.replace("off", "0"))
    accepted = changed > 0 or caller
    print(f"PRECHECK {name} changed={changed} spy_clean={spy} spy_mutant={spy2} backstop_clean={hits} backstop_mutant={backstop(mutant)}", "ACCEPTED" if accepted else "REFUSED")
    return accepted
def kill(tree, work, declared, module):
    path = os.path.join(tree, module)
    if not os.path.isfile(path): raise Stop(f"test module missing: {module}")
    r = child(tree, work, path)
    ran = re.findall(r"^Ran (\d+) tests? in ", r.stderr, re.M)
    killed = r.returncode != 0 and ran == [str(declared)]
    print(f"KILL rc={r.returncode} ran={ran} declared={declared}", "KILLED" if killed else "SURVIVED")
    return killed
def mutant(mid, file, old, new, declared=None, module=None):
    """'refused', 'accepted' (no module), or True if killed and False if not. The temp copy is removed however this ends."""
    w = tempfile.mkdtemp(prefix=PREFIX)
    try:
        tree = os.path.join(w, "tree"); copy(tree); apply(tree, file, old, new)
        if not precheck(mid, ROOT, tree, w): result = "refused"
        else: result = "accepted" if module is None else kill(tree, w, declared, module)
    finally:
        remove(w)
    return result
def self_check():
    old = 'origin=str(meta.get("origin") or "owner_note")'
    noop = mutant("noop", NOTES, old, old)
    default = mutant("record-origin-unknown", NOTES, old, 'origin="unknown"')  # positive control that still changes outcomes once parse_note always sets origin
    ok = noop == "refused" and default == "accepted"
    print(f"SELF-CHECK noop={noop} default={default}", "PASS" if ok else "FAIL")
    return 0 if ok else 1
def part(name):
    run = survived = 0
    for entry in PARTS[name]:
        try: result = mutant(*entry)
        except Stop as e: print(f"FAIL {entry[0]}: {e}"); continue
        if result != "refused": run += 1; survived += not result
    print("MUTANTS_RUN", run, "SURVIVED", survived)
    return 0 if run == len(PARTS[name]) and survived == 0 else 1
def main(argv):
    t = table()
    try: t.guard()
    except t.Fail as e: print(f"FAIL {e}"); return 1
    if len(argv) != 1 or argv[0] not in ("--self-check", *PARTS):
        print(f"FAIL usage: note-origin-mutants.py --self-check | {' | '.join(PARTS)}"); return 2
    try: return self_check() if argv[0] == "--self-check" else part(argv[0])
    except Stop as e: print(f"FAIL {e}"); return 1
if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
