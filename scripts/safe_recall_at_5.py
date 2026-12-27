"""Isolated Recall@5 harness. Temp vaults only. Never runs evaluate_retrieval.py."""
from __future__ import annotations
import argparse, hashlib, json, os, random, re, shutil, sys, tempfile
from pathlib import Path

SEED, K, TOKEN = 20261226, 5, re.compile(r"[a-z0-9]+")
ROOT = Path(__file__).resolve().parents[1]

class LiveVaultRefused(SystemExit):
    def __init__(self, msg: str) -> None:
        super().__init__(2); self.msg = msg

def real(path) -> str:
    return os.path.normcase(os.path.realpath(os.path.abspath(os.path.expanduser(str(path)))))

def overlaps(a: str, b: str) -> bool:
    return a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep)

def _security_dir() -> Path:
    override = (os.environ.get("BRAIN_SECURITY_STATE_DIR") or "").strip()
    if override:
        return Path(os.path.abspath(os.path.expanduser(override)))
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "SecondBrain" / "security"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "SecondBrain" / "security"
    return Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local" / "state")).expanduser() / "SecondBrain" / "security"

def live_candidates() -> list[str]:
    found = []
    env = (os.environ.get("BRAIN_VAULT_DIR") or "").strip()
    if env:
        found.append(env)
    pointer = _security_dir() / "vault-path.txt"
    try:
        if pointer.exists():
            cleaned = pointer.read_text(encoding="utf-8").strip()
            if (not cleaned) or any(c in cleaned for c in "\n\r\x00"):
                raise LiveVaultRefused("unreadable vault pointer")
            found.append(cleaned)
    except OSError as exc:
        raise LiveVaultRefused(f"vault pointer unreadable: {exc}") from exc
    found.append(str(ROOT / "brain"))
    if os.name == "nt":
        found.append(str(Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / "SecondBrain" / "brain"))
    elif sys.platform == "darwin":
        found.append(str(Path.home() / "Library" / "Application Support" / "SecondBrain" / "brain"))
    else:
        found.append(str(Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / "second-brain" / "brain"))
    return found

def refuse_live(vault: str) -> str:
    resolved, temp_root = real(vault), real(tempfile.gettempdir())
    if resolved == temp_root or not resolved.startswith(temp_root + os.sep):
        raise LiveVaultRefused("eval vault must be a strict child of the temp root")
    if any(overlaps(resolved, real(cand)) for cand in live_candidates()):
        raise LiveVaultRefused("eval vault overlaps a live vault path")
    return resolved

def _notes(vault: str) -> list[Path]:
    root = Path(vault)
    return sorted((p for p in root.rglob("*.md") if p.is_file() and not p.is_symlink()), key=lambda p: p.relative_to(root).as_posix())

def rank(vault: str, query: str) -> list[str]:
    q = set(TOKEN.findall(query.lower()))
    scored = [(-len(q & set(TOKEN.findall(p.read_text(encoding="utf-8").lower()))), p.relative_to(vault).as_posix()) for p in _notes(vault)]
    return [name for _, name in sorted(scored)[:K]]

def recall_at_5(ranked: list[str], relevant: set[str]) -> float:
    return 0.0 if not relevant else len(set(ranked[:K]) & relevant) / float(len(relevant))

def write_fixture(vault: str, seed: int) -> dict:
    rng, notes = random.Random(seed), Path(vault) / "notes"
    notes.mkdir(parents=True, exist_ok=True)
    queries = []
    for i in range(8):
        token = f"tok{seed:x}{i:02d}{rng.randrange(16**6):06x}"
        name = f"notes/n{i:02d}-{token}.md"
        (Path(vault) / name).write_text(f"# {token}\nunique {token} body\n", encoding="utf-8", newline="\n")
        queries.append({"id": f"q{i:02d}", "query": token, "relevant": [name]})
    for j in range(4):
        (notes / f"distractor-{j:02d}.md").write_text(f"noise {j} filler\n", encoding="utf-8", newline="\n")
    listing = "\n".join(p.relative_to(vault).as_posix() + ":" + hashlib.sha256(p.read_bytes()).hexdigest() for p in _notes(vault))
    payload = {"queries": queries, "dataset_sha256": hashlib.sha256(listing.encode()).hexdigest()}
    (Path(vault) / "queries.json").write_text(json.dumps(payload, sort_keys=True), encoding="utf-8", newline="\n")
    return payload

def copy_vault(src: str) -> str:
    refuse_live(src)
    dest = tempfile.mkdtemp(prefix="sb-recall5-copy-")
    shutil.copytree(src, dest, dirs_exist_ok=True, symlinks=False)
    refuse_live(dest)
    return dest

def evaluate(vault: str, seed: int) -> dict:
    vault = refuse_live(vault)
    qpath = Path(vault) / "queries.json"
    data = json.loads(qpath.read_text(encoding="utf-8")) if qpath.is_file() else write_fixture(vault, seed)
    rows, hits = [], 0.0
    for case in data["queries"]:
        ranked = rank(vault, case["query"])
        score = recall_at_5(ranked, set(case["relevant"]))
        hits += score
        rows.append({"id": case["id"], "ranked": ranked, "recall_at_5": score})
    n = len(data["queries"])
    return {"k": K, "n": n, "seed": seed, "dataset_sha256": data["dataset_sha256"],
            "recall_at_5": (hits / n) if n else 0.0, "cases": rows, "evaluate_retrieval_ran": False}

def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--vault"); p.add_argument("--copy-from"); p.add_argument("--synthetic", action="store_true")
    p.add_argument("--seed", type=int, default=SEED)
    args = p.parse_args(argv)
    if sum(bool(x) for x in (args.vault, args.copy_from, args.synthetic)) != 1:
        print("refuse: pass exactly one of --vault, --copy-from, --synthetic", file=sys.stderr); return 2
    tmp = None
    try:
        if args.synthetic:
            tmp = tempfile.mkdtemp(prefix="sb-recall5-syn-"); report = evaluate(tmp, args.seed)
        elif args.copy_from:
            tmp = copy_vault(args.copy_from); report = evaluate(tmp, args.seed)
        else:
            report = evaluate(args.vault, args.seed)
        print(json.dumps(report, sort_keys=True, separators=(",", ":")))
        return 0
    except LiveVaultRefused as exc:
        print(f"refuse: {exc.msg}", file=sys.stderr); return 2
    except Exception as exc:
        print(f"refuse: fail-closed: {exc}", file=sys.stderr); return 2
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    raise SystemExit(main())
