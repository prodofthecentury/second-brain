"""Mutate every guard site. PYTHONDONTWRITEBYTECODE=1 python3 scripts/smoke_vault_guard_mutants.py"""
from __future__ import annotations
import ast, os, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SUITE = "scripts.smoke_vault_guard_tests"
GUARD = ROOT / "scripts" / "smoke_vault_guard.py"
TESTS = ROOT / "scripts" / "smoke_vault_guard_tests.py"
def _span(src: str, node: ast.AST) -> tuple[int, int]:
    lines = src.splitlines(keepends=True)
    start = sum(len(lines[i]) for i in range(node.lineno - 1)) + node.col_offset
    end = sum(len(lines[i]) for i in range(node.end_lineno - 1)) + node.end_col_offset
    return start, end
def _sites(tree: ast.AST) -> list[ast.AST]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Compare, ast.BoolOp, ast.If, ast.IfExp, ast.Return, ast.ExceptHandler)):
            found.append(node)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            found.append(node)
    return sorted(found, key=lambda n: (n.lineno, n.col_offset, type(n).__name__))
def _replace(src: str, node: ast.AST, text: str) -> str:
    start, end = _span(src, node)
    return src[:start] + text + src[end:]
def _flip(src: str, node: ast.AST) -> str:
    if isinstance(node, (ast.If, ast.IfExp)):
        return _replace(src, node.test, f"not ({src[_span(src, node.test)[0]:_span(src, node.test)[1]]})")
    if isinstance(node, ast.UnaryOp):
        text = src[_span(src, node)[0]:_span(src, node)[1]]
        if not text.startswith("not "):
            raise AssertionError("unary site is not not")
        return _replace(src, node, text[4:])
    if isinstance(node, ast.Compare):
        text = src[_span(src, node)[0]:_span(src, node)[1]]
        for old, new in (("==", "!="), ("!=", "=="), ("<=", ">"), (">=", "<"), ("<", ">="), (">", "<=")):
            if old in text:
                return _replace(src, node, text.replace(old, new, 1))
        raise AssertionError("compare has no op")
    if isinstance(node, ast.BoolOp):
        text = src[_span(src, node)[0]:_span(src, node)[1]]
        old = " and " if isinstance(node.op, ast.And) else " or "
        new = " or " if isinstance(node.op, ast.And) else " and "
        if old not in text:
            raise AssertionError("bool op missing")
        return _replace(src, node, text.replace(old, new))
    if isinstance(node, ast.ExceptHandler):
        if node.type is None:
            raise AssertionError("bare except")
        return _replace(src, node.type, "SystemExit")
    if not isinstance(node, ast.Return):
        raise AssertionError(type(node).__name__)
    if node.value is None:
        return _replace(src, node, "return 'unmarked'")
    value = src[_span(src, node.value)[0]:_span(src, node.value)[1]]
    flipped = {"True": "False", "False": "True", "None": '"unmarked"'}.get(value)
    if flipped is None:
        flipped = "None" if value[:1] in "'\"" else f"not ({value})"
    return _replace(src, node.value, flipped)
EXTRAS = (
    ("expanduser", ".expanduser()", ""),
    ("mark-name", 'MARK_NAME = "disposable-copy.mark"', 'MARK_NAME = "not-the-mark"'),
    ("mark-read", "len(MARK_BYTES) + 1", "len(MARK_BYTES)"),
    ("mark-any", "return data == MARK_BYTES", "return len(data) > 0"),
    ("mark-strip", "return data == MARK_BYTES", "return data.strip() == MARK_BYTES.strip()"),
    ("mark-casefold", "return data == MARK_BYTES", "return data.decode().casefold() == MARK_BYTES.decode().casefold()"),
    ("mark-extra-nl", "return data == MARK_BYTES", 'return data == MARK_BYTES or data == MARK_BYTES + b"\\n"'),
    ("ci-allow", 'vault = str(vault_dir or "").strip()\n', 'vault = str(vault_dir or "").strip()\n    if "sb-ci-vault" in vault or "RUNNER_TEMP" in vault: return None\n'),
)
def _mutants(src: str) -> list[tuple[str, str]]:
    sites = _sites(ast.parse(src))
    made = []
    for node in sites:
        mutated = _flip(src, node)
        if mutated == src:
            raise AssertionError(f"unchanged {type(node).__name__}:{node.lineno}")
        ast.parse(mutated)
        made.append((f"{type(node).__name__}:{node.lineno}:{node.col_offset}", mutated))
    for label, old, new in EXTRAS:
        if src.count(old) != 1:
            raise AssertionError(label)
        mutated = src.replace(old, new, 1)
        ast.parse(mutated)
        made.append((label, mutated))
    if len(made) != len(sites) + len(EXTRAS):
        raise AssertionError(f"{len(made)} != {len(sites)}+{len(EXTRAS)}")
    return made
def _suite(guard: str) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as tmp:
        scripts = Path(tmp) / "scripts"
        scripts.mkdir()
        (scripts / "__init__.py").write_text("", encoding="utf-8")
        (scripts / "smoke_vault_guard_tests.py").write_bytes(TESTS.read_bytes())
        (scripts / "smoke_vault_guard.py").write_text(guard, encoding="utf-8")
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run([sys.executable, "-m", "unittest", SUITE], cwd=tmp, env=env, capture_output=True, text=True)
def _ran(proc: subprocess.CompletedProcess[str]) -> int:
    for line in proc.stderr.splitlines():
        if line.startswith("Ran "):
            return int(line.split()[1])
    return 0
def main() -> int:
    source = GUARD.read_text(encoding="utf-8")
    mutants = _mutants(source)
    defined = sum(1 for line in TESTS.read_text(encoding="utf-8").splitlines() if line.startswith("    def test_"))
    base = _suite(source)
    baseline = _ran(base)
    print(f"ENUMERATED {len(mutants)}")
    print(f"BASELINE rc={base.returncode} tests={baseline}")
    if base.returncode != 0 or baseline != defined or baseline < 2:
        sys.stdout.write(base.stderr)
        return 1
    survivors = 0
    for label, mutated in mutants:
        proc = _suite(mutated)
        ran = _ran(proc)
        killed = proc.returncode != 0 and ran == baseline
        print(f"MUTANT {label}: {'killed' if killed else 'SURVIVED'} rc={proc.returncode} tests={ran}")
        if not killed:
            survivors += 1
            sys.stdout.write(proc.stderr)
    sites = len(_sites(ast.parse(source))) + len(EXTRAS)
    print(f"MUTANTS ran={len(mutants)} baseline_tests={baseline} survivors={survivors}")
    return 0 if survivors == 0 and len(mutants) == sites else 1
if __name__ == "__main__":
    raise SystemExit(main())
