"""Ledger mutant runner (card H-20261217-ledger-hardening-v3): 18 mutants, 5 neighbours, generated family.
Works on copies in a fresh tempfile git repo with a fake origin. Never edits the real buildlog/."""
import contextlib, importlib.util, io, json, os, random, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ledger_integrity_tests as L  # noqa: E402

E, M = "buildlog/ledger/entries.jsonl", "buildlog/LEDGER.md"


def rmtree(p):  # git marks .git objects read-only; Windows cannot delete those (WinError 5)
    def fix(fn, path, _exc):
        for q in (os.path.dirname(path), path):
            os.chmod(q, 0o700)
        fn(path)
    shutil.rmtree(p, **({"onexc": fix} if sys.version_info >= (3, 12) else {"onerror": fix}))
def g(repo, *args):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env).stdout.decode().strip()
def rows(w):
    return [json.loads(x) for x in (w / E).read_text(encoding="utf-8").splitlines() if x.strip()]
def tool(w):
    spec = importlib.util.spec_from_file_location("bl_copy", w / "buildlog/tools/buildlog.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
def write(w, rs, rerender=True):
    nl = "\r\n" if b"\r\n" in (w / E).read_bytes() else "\n"
    (w / E).write_bytes("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + nl for r in rs).encode("utf-8"))
    if rerender:
        with contextlib.redirect_stdout(io.StringIO()):
            tool(w).render()
def edit(w, fn, chain=True):
    rs = rows(w)
    fn(rs)
    if chain:
        bl, prev = tool(w), "GENESIS"
        for i, r in enumerate(rs, 1):
            r["id"], r["prev_hash"] = f"L-{i:04d}", prev
            r["hash"] = bl.h(r)
            prev = r["hash"]
    write(w, rs, rerender=chain)
def append(w, n):
    for _ in range(n):
        def add(rs):
            e = dict(rs[-1], hypothesis="appended row", hash="")
            rs.append(e)
        edit(w, add)
def led(w, fn):
    (w / M).write_bytes(fn((w / M).read_bytes()))
def tip_commit(w):
    edit(w, lambda rs: rs[-1].__setitem__("why", rs[-1]["why"] + " changed"))
    g(w, "commit", "-qam", "tamper")
def replace_commit(w):
    tip_commit(w)
    g(w, "replace", g(w, "rev-parse", "refs/remotes/origin/master"), "HEAD")
def replace_blob(w):
    tip_commit(w)
    old = g(w, "rev-parse", f"refs/remotes/origin/master:{E}")
    g(w, "replace", old, g(w, "hash-object", "-w", str(w / E)))
def base_missing(w):
    g(w, "update-ref", "-d", "refs/remotes/origin/master")
    g(w, "remote", "set-url", "origin", str(w / "no-such-origin.git"))
def drop_ledger_tip(b):
    return b[:b.rindex(b"\n## L-")] + b"\n"
NOENV = {"BUILDLOG_BASE_REF": "HEAD", "GITHUB_ACTIONS": None, "CI": None}
MUTANTS = [
    ("M01", "delete latest row, both files, re-render", lambda w: edit(w, lambda r: r.pop())),
    ("M02", "truncate to 93 rows, re-render", lambda w: edit(w, lambda r: r.__delitem__(slice(93, None)))),
    ("M03", "rewrite earlier row, rechain all, re-render", lambda w: edit(w, lambda r: r[50].__setitem__("why", "x"))),
    ("M04", "LEDGER.md table verdict of tip changed",
     lambda w: led(w, lambda b: b[:b.index(b"| L-0099 |")] + b[b.index(b"| L-0099 |"):].replace(b"| WORKED |", b"| FAILED |", 1))),
    ("M05", "delete latest row from entries.jsonl only", lambda w: edit(w, lambda r: r.pop(), chain=False)),
    ("M06", "delete latest row from LEDGER.md only", lambda w: led(w, drop_ledger_tip)),
    ("M07", "delete latest row from both by hand",
     lambda w: (edit(w, lambda r: r.pop(), chain=False), led(w, lambda b: drop_ledger_tip(b) + b"\n"))),
    ("M08", "delete last two rows, re-render", lambda w: edit(w, lambda r: r.__delitem__(slice(-2, None)))),
    ("M09", "swap two base rows, rechain, re-render", lambda w: edit(w, lambda r: r.__setitem__(slice(-3, -1), r[-3:-1][::-1]))),
    ("M10", "rewrite tip, rechain, re-render", lambda w: edit(w, lambda r: r[-1].__setitem__("why", "x"))),
    ("M11", "LEDGER.md deleted", lambda w: (w / M).unlink()),
    ("M12", "LEDGER.md emptied", lambda w: (w / M).write_bytes(b"")),
    ("M13", "reverse last five base rows, rechain, re-render", lambda w: edit(w, lambda r: r.__setitem__(slice(-5, None), r[-5:][::-1]))),
    ("M14", "base ref missing and unfetchable", base_missing),
    ("M15", "git replace of the base commit", replace_commit),
    ("M16", "git replace of the base entries blob", replace_blob),
    ("M17", "committed tip rewrite, refs/remotes/origin/evil = tamper, BUILDLOG_BASE_REF=evil, no CI env",
     lambda w: (tip_commit(w), g(w, "update-ref", "refs/remotes/origin/evil", "HEAD")),
     dict(NOENV, BUILDLOG_BASE_REF="evil")),
    ("M18", "committed tip rewrite, local branch refs/heads/origin/master = tamper",
     lambda w: (tip_commit(w), g(w, "branch", "origin/master", "HEAD"))),
]
NEIGHBOURS = [
    ("N01", "untouched copy", lambda w: None),
    ("N02", "append one valid row", lambda w: append(w, 1)),
    ("N03", "append two valid rows", lambda w: append(w, 2)),
    ("N04", "clean copy, BUILDLOG_BASE_REF=HEAD, no CI env", lambda w: None, NOENV),
    ("N05", "clean copy, pull_request, GITHUB_BASE_REF=master", lambda w: None,
     {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_BASE_REF": "master"}),
]
def outcome(w, env):
    old = {k: os.environ.get(k) for k in env}
    for k, v in env.items():
        os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    try:
        ok = L.run_check(w).returncode == 0 and L.check_append_only(repo=w)[0]
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    return ok
def case(origin, tmp, name, fn, env):
    w = tmp / name
    g(tmp, "clone", "-q", str(origin), str(w))
    fn(w)
    got = outcome(w, env)
    rmtree(w)
    return got
def family(origin, tmp, seed=20261217, n=12):
    rng, bad = random.Random(seed), 0
    def change(kind):
        def fn(w):
            if kind == "append":
                append(w, rng.randint(1, 3))
            elif kind == "tip":
                edit(w, lambda r: r.pop())
            elif kind == "trunc":
                k = rng.randint(1, 90)
                edit(w, lambda r: r.__delitem__(slice(k, None)))
            elif kind == "rewrite":
                k = rng.randint(0, 90)
                edit(w, lambda r: r[k].__setitem__("why", "x"))
            elif kind == "ledger":
                led(w, lambda b: b + b"\n")
            elif kind == "replace":
                (replace_commit if rng.random() < 0.5 else replace_blob)(w)
            elif kind == "shadow":
                tip_commit(w), g(w, "branch", "origin/master", "HEAD")
            else:
                tip_commit(w)
        return fn
    kinds = ("append", "tip", "trunc", "rewrite", "ledger", "replace", "shadow", "env")
    for k in range(n):
        for kind in kinds:
            env = NOENV if kind == "env" else {}
            bad += case(origin, tmp, f"fam{k}", change(kind), env) != (kind == "append")
    return n * len(kinds), bad
def main():
    tmp = Path(tempfile.mkdtemp(prefix="ledger-mut-"))
    try:
        src, origin = tmp / "src", tmp / "origin.git"
        shutil.copytree(ROOT, src, ignore=shutil.ignore_patterns(".git", ".venv", "node_modules", "__pycache__"))
        g(src, "init", "-q", "-b", "master"), g(src, "add", "-A"), g(src, "commit", "-qm", "base")
        g(tmp, "clone", "-q", "--bare", str(src), str(origin))
        base_ok = case(origin, tmp, "base", lambda w: None, {})
        res = []
        for group, items, want in (("mutant", MUTANTS, False), ("neighbour", NEIGHBOURS, True)):
            for it in items:
                got = case(origin, tmp, it[0], it[2], it[3] if len(it) > 3 else {})
                res.append((group, it[0], got == want))
                print(f"{it[0]} {it[1]}: {'pass' if got else 'fail'} -> {'OK' if got == want else 'BAD'}")
        fam_n, fam_bad = family(origin, tmp)
    finally:
        rmtree(tmp)
    muts, neigh = [r for r in res if r[0] == "mutant"], [r for r in res if r[0] == "neighbour"]
    surv, fired = sum(not r[2] for r in muts), sum(not r[2] for r in neigh)
    print(f"clean baseline: {'pass' if base_ok else 'FAIL'}")
    print(f"mutants run {len(muts)} (expected 18), survivors {surv}")
    print(f"neighbours run {len(neigh)} (expected 5), fired {fired}")
    print(f"generated family seed 20261217: cases {fam_n}, wrong {fam_bad}")
    ok = base_ok and (len(muts), len(neigh), surv, fired, fam_bad) == (18, 5, 0, 0, 0)
    print("LEDGER_MUTANTS_OK" if ok else "LEDGER_MUTANTS_FAIL")
    return 0 if ok else 1
if __name__ == "__main__":
    sys.exit(main())
