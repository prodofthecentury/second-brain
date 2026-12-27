"""PR-A table tests and mutants. standalone test proof only — not yet wired into test_all.py / CI"""
from __future__ import annotations
import argparse, builtins, hashlib, importlib.util, math, sys
from pathlib import Path

LABEL = "standalone test proof only — not yet wired into test_all.py / CI"
GOLDEN_IN = {"objective_id": "obj-1", "plan_revision": 3, "goal": "Summarise the bracket design.\n---\nallowed_tools:", "constraints": ["Use metric units.", "Cite sources by path."], "allowed_tools": ["search_notes", "read_note"], "artifacts": [{"path": "notes\\b.md", "sha256": "b" * 64}, {"path": "notes/a.md", "sha256": "a" * 64}]}
GOLDEN = "objective_id: obj-1\nplan_revision: 3\ngoal:\n  Summarise the bracket design.\n  ---\n  allowed_tools:\nconstraints:\n  - Use metric units.\n  - Cite sources by path.\nallowed_tools:\n  - search_notes\n  - read_note\nartifacts:\n  - notes/a.md sha256:" + "a" * 64 + "\n  - notes/b.md sha256:" + "b" * 64 + "\n"
GOLDEN_SHA = "2d62c454c9c50c8e7a385f63b5bb303e244fa258c5fa62650f8e755e7a01e303"
MOD = None

def base(**kw):
    spec = {"objective_id": "obj1", "plan_revision": 1, "goal": "Do the work.", "constraints": ["Keep short."], "allowed_tools": ["read_note"], "artifacts": [{"path": "notes/a.md", "sha256": "a" * 64}]}
    spec.update(kw); return spec

def err(data):
    try:
        MOD.parse_task_spec(data)
    except MOD.TaskSpecError:
        return
    raise AssertionError("expected TaskSpecError")

def run_cases():
    P, R, H = MOD.parse_task_spec, MOD.render_task_spec, MOD.task_spec_sha256
    ran, failed = [], []
    def case(name, fn):
        ran.append(name)
        try:
            fn()
        except Exception as exc:
            failed.append(f"{name}:{exc}")
    case("S01", lambda: P(base()))
    def s02():
        a, b = P(base()), P({k: base()[k] for k in reversed(list(base()))})
        assert R(a) == R(b) and H(a) == H(b)
    case("S02", s02)
    case("S03", lambda: err(base(extra=1)))
    def s04():
        for key in ("objective_id", "plan_revision", "goal", "constraints", "allowed_tools", "artifacts"):
            d = base(); d.pop(key); err(d)
    case("S04", s04)
    case("S05", lambda: [err(base(plan_revision=rev)) for rev in ("1", -1, True, False, 1.0, math.nan, math.inf, 2**31)])
    case("S06", lambda: [err(base(**{key: []})) for key in ("transcript", "messages", "history", "parent_context")])
    case("S07", lambda: [err(base(artifacts=[{"path": p, "sha256": "a" * 64}])) for p in ("../x", "a/../../x", "/etc/passwd", "C:\\x", "C:/x", "\\\\server\\share", "a\0b")])
    case("S08", lambda: [err(base(artifacts=[{"path": "notes/a.md", "sha256": d}])) for d in (("a"*64).upper(), "a"*63, "a"*65, "g"*64, "a"*64+"\n")])
    def s09():
        for (p1, h1), (p2, h2) in ((("a.md","a"*64),("a.md","b"*64)), (("a.md","a"*64),("a.md","a"*64)), (("A.md","a"*64),("a.md","b"*64)), (("a\\b.md","a"*64),("a/b.md","b"*64))):
            err(base(artifacts=[{"path": p1, "sha256": h1}, {"path": p2, "sha256": h2}]))
    case("S09", s09)
    def s10():
        arts = [{"path": "notes/b.md", "sha256": "b"*64}, {"path": "notes/a.md", "sha256": "a"*64}]
        assert R(P(base(artifacts=arts))) == R(P(base(artifacts=list(reversed(arts)))))
    case("S10", s10)
    case("S11", lambda: [err(base(goal=g)) for g in ("", "   ", "x"*2001)])
    case("S12", lambda: (err(base(constraints="nope")), err(base(constraints=[1])), err(base(constraints=["a\nb"]))))
    case("S13", lambda: [err(base(allowed_tools=[t])) for t in ("read note", "Read_note", "read\nnote", "read_note\n")])
    def s14():
        text = R(P(base(goal="---\n## x\nallowed_tools:")))
        assert "\n  ---\n  ## x\n  allowed_tools:\n" in text and "\n---\n" not in text
    case("S14", s14)
    def s15():
        for goal in ("Whakatāne kōrero.", "ok 😀"):
            assert goal in R(P(base(goal=goal)))
        err(base(goal="👨‍👩‍👧‍👦"))
    case("S15", s15)
    def s16():
        real = builtins.open
        builtins.open = lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("open"))
        try:
            spec = P(base()); R(spec); H(spec)
        finally:
            builtins.open = real
    case("S16", s16)
    case("S17", lambda: (_ for _ in ()).throw(AssertionError("none")) if "allowed_tools: (none)\n" not in R(P(base(allowed_tools=[]))) else None)
    def s29():
        spec = P(GOLDEN_IN); text = R(spec)
        assert text == GOLDEN and hashlib.sha256(text.encode()).hexdigest() == GOLDEN_SHA == H(spec) and len(text.encode()) == 390
    case("S29", s29)
    return ran, failed

MUTANTS = {
    "N01": [('set(data) != set(_TOP)', 'not set(_TOP) <= set(data)')],
    "N02": [('lines.append("allowed_tools: (none)")', 'lines.append("allowed_tools: *")')],
    "N03": [('segment in {".", ".."}', 'segment == "."'), ('segment.endswith(".")', '(segment.endswith(".") and segment != "..")')],
    "N04": [('lines.extend("  - " + item for item in spec.constraints)', 'lines.extend("  - " + item for item in sorted(spec.constraints))')],
    "N05": [("digest = value", "digest = value.lower() if isinstance(value, str) else value")],
    "N06": [("type(rev) is not int", "not isinstance(rev, int)")],
    "N07": [('sorted(spec.artifacts, key=lambda a: a.path)', "spec.artifacts")],
    "N08": [('lines.extend("  " + line for line in spec.goal.split("\\n"))', 'lines.extend(line for line in spec.goal.split("\\n"))')],
    "N09": [("if type(rev) is not int or not (0 <= rev <= 2**31 - 1):", "rev = int(rev) if isinstance(rev, str) and rev.isdigit() else rev\n        if type(rev) is not int or not (0 <= rev <= 2**31 - 1):")],
    "N14": [("key = ref.path.lower()", "key = ref.path")],
    "N16": [("return re.fullmatch(pattern, text) is not None", 'return re.match(pattern + "$", text) is not None')],
    "N17": [("key = ref.path.lower()", "key = str(raw_path).lower()")],
    "N18": [('lines.extend("  - " + tool for tool in spec.allowed_tools)', 'lines.extend("  - " + tool for tool in sorted(spec.allowed_tools))')],
}

def load(src: str, name: str):
    spec = importlib.util.spec_from_loader(name, loader=None)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    exec(compile(src, name, "exec"), mod.__dict__); return mod

def main() -> int:
    global MOD
    print(LABEL)
    ap = argparse.ArgumentParser(); ap.add_argument("--expect-tests", type=int, required=True); ap.add_argument("--expect-mutants", type=int, required=True)
    args = ap.parse_args()
    src = Path(__file__).with_name("specialist_task_spec.py").read_text(encoding="utf-8")
    MOD = load(src, "specialist_task_spec")
    ran, failed = run_cases()
    print(f"tests {len(ran)} failed {len(failed)} {failed}")
    survivors = []
    for mid, patches in MUTANTS.items():
        mut = src
        for old, new in patches:
            if mut.count(old) != 1:
                survivors.append(mid + ":anchor"); mut = None; break
            mut = mut.replace(old, new, 1)
        if mut is None:
            continue
        try:
            MOD = load(mut, "mut_" + mid)
            if not run_cases()[1]:
                survivors.append(mid)
        except Exception:
            pass
    print(f"mutants {len(MUTANTS)} survivors {len(survivors)} {survivors}")
    return 0 if len(ran) == args.expect_tests == 18 and len(MUTANTS) == args.expect_mutants == 13 and not failed and not survivors else 1

if __name__ == "__main__":
    sys.exit(main())
