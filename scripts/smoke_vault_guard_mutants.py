# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Mutation check for scripts/smoke_vault_guard.py.

Each mutant (comparison flip, and/or swap, dropped ``not``, negated ``if``,
removed ``_refuse`` call, dropped layout name) runs against the in-process
tests in scripts/smoke_vault_guard_tests.py in its own subprocess.
Prints every survivor; exit 0 only when no mutant survives.

Run: python3 scripts/smoke_vault_guard_mutants.py
"""
from __future__ import annotations

import ast
import copy
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "scripts" / "smoke_vault_guard.py"
_FLIP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In,
         ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE, ast.LtE: ast.Lt}

_RUNNER = r"""
import os, sys, types, unittest, io, contextlib
os.environ["SB_SMOKE_GUARD_MUTATION"] = "1"
sys.path.insert(0, sys.argv[2])
import scripts
mod = types.ModuleType("scripts.smoke_vault_guard")
mod.__file__ = sys.argv[1]
sys.modules["scripts.smoke_vault_guard"] = mod
src = open(sys.argv[1], encoding="utf-8").read()
exec(compile(src, sys.argv[1], "exec"), mod.__dict__)
import scripts.smoke_vault_guard_tests as t
suite = unittest.defaultTestLoader.loadTestsFromModule(t)
with contextlib.redirect_stderr(io.StringIO()):
    result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
"""


def _sites(tree: ast.AST) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for index, node in enumerate(ast.walk(tree)):
        if isinstance(node, ast.Compare):
            out += [("cmp", index)] if all(type(op) in _FLIP for op in node.ops) else []
        elif isinstance(node, ast.BoolOp):
            out.append(("boolop", index))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            out.append(("not", index))
        elif isinstance(node, ast.If):
            out.append(("if", index))
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and getattr(node.value.func, "id", "") == "_refuse":
            out.append(("refuse", index))
        elif isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "VAULT_LAYOUT_DIRS":
            out += [(f"layout{i}", index) for i in range(len(node.value.elts))]
    return out


def _mutate(tree: ast.AST, kind: str, index: int) -> ast.AST:
    tree = copy.deepcopy(tree)
    node = list(ast.walk(tree))[index]
    if kind == "cmp":
        node.ops = [_FLIP[type(op)]() for op in node.ops]
    elif kind == "boolop":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif kind == "not":
        node.op = ast.UAdd()
        node.operand = ast.Call(func=ast.Name("bool", ast.Load()), args=[node.operand], keywords=[])
    elif kind == "if":
        node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
    elif kind == "refuse":
        node.value = ast.Constant(None)
    elif kind.startswith("layout"):
        del node.value.elts[int(kind[len("layout"):])]
    return ast.fix_missing_locations(tree)


def main() -> int:
    tree = ast.parse(TARGET.read_text(encoding="utf-8"))
    sites = _sites(tree)
    survivors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="sb-guard-mutants-") as tmp:
        # Mutants that ignore temp_root must not leave vaults in the system temp dir.
        env = dict(os.environ, TMPDIR=tmp, TEMP=tmp, TMP=tmp)
        baseline = subprocess.run([sys.executable, "-c", _RUNNER, str(TARGET), str(ROOT)], cwd=str(ROOT),
                                  env=env, capture_output=True, timeout=120, check=False)
        if baseline.returncode != 0:
            print("MUTANTS: baseline (unmutated guard) fails the tests; no mutant score")
            return 2
        for number, (kind, index) in enumerate(sites, start=1):
            mutant = _mutate(tree, kind, index)
            path = Path(tmp) / f"mutant_{number}.py"
            path.write_text(ast.unparse(mutant), encoding="utf-8")
            node = list(ast.walk(mutant))[index]
            label = f"#{number} {kind} line {getattr(node, 'lineno', '?')}"
            try:
                done = subprocess.run([sys.executable, "-c", _RUNNER, str(path), str(ROOT)], cwd=str(ROOT),
                                      env=env, capture_output=True, timeout=120, check=False)
                killed = done.returncode != 0
            except subprocess.TimeoutExpired:
                killed = True
            print(f"{label}: {'killed' if killed else 'SURVIVED'}", flush=True)
            if not killed:
                survivors.append(label)
    print(f"MUTANTS: {len(sites)} total, {len(sites) - len(survivors)} killed, {len(survivors)} survived")
    return 1 if survivors else 0


if __name__ == "__main__":
    raise SystemExit(main())
