#!/usr/bin/env python3
"""Owner-run Step 3 controlled re-run. Not a laptop-loop action.

The owner runs this once, on the laptop, against a clean detached origin/master
worktree. It hashes the original vault, copies it to a new marked directory,
and runs tools/measure_laptop.py three times with only --vault-copy. Exit 0
only when every gate on the card holds. This file records no timings.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

GATED = (
    ("hermes3_3b", "warm_tokens_per_sec", 30),
    ("hermes3_3b", "warm_load_ms", 30),
    ("idle_benchmarks", "nomic_embed_ms", 30),
    ("idle_benchmarks", "bm25_atoms_fts5_ms", 30),
    ("idle_benchmarks", "bm25_notes_fts5_ms", 30),
    ("idle_benchmarks", "interaction_cross_encoder_ms", 30),
    ("idle_benchmarks", "onnx_cross_encoder_12docs_ms", 40),
    ("while_generating_benchmarks", "nomic_embed_ms", 30),
    ("while_generating_benchmarks", "bm25_atoms_fts5_ms", 30),
    ("while_generating_benchmarks", "bm25_notes_fts5_ms", 30),
    ("while_generating_benchmarks", "interaction_cross_encoder_ms", 30),
    ("while_generating_benchmarks", "onnx_cross_encoder_12docs_ms", 40),
)
SCRIPT_REPO = Path(__file__).resolve().parents[1]
HASH_NAME = "step3-original-vault-sha256.txt"


def f3(value) -> str:
    return format(round(float(value), 3), ".3f")


def hex64(value) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def sha40(value) -> bool:
    return isinstance(value, str) and len(value) == 40 and all(c in "0123456789abcdef" for c in value)


def recompute(raw: list) -> dict | None:
    if not isinstance(raw, list) or not raw:
        return None
    try:
        vals = [round(float(v), 3) for v in raw]
    except (TypeError, ValueError):
        return None
    n = len(vals)
    ordered = sorted(vals)
    idx = min(n - 1, max(0, math.ceil(0.95 * n) - 1))
    return {
        "n": n,
        "p50": round(float(statistics.median(vals)), 3),
        "p95": round(float(ordered[idx]), 3),
        "idx": idx,
    }


def drift(left, right) -> Decimal:
    a, b = Decimal(f3(left)), Decimal(f3(right))
    if a < 0 or b < 0:
        return Decimal(1)
    if a == 0 and b == 0:
        return Decimal(0)
    if (a == 0) ^ (b == 0):
        return Decimal(1)
    return abs(a - b) / max(a, b)


def series_of(report: dict, block: str, key: str):
    if block == "hermes3_3b":
        box = report["hermes3_3b"]
        return box[f"{key}_raw"], box[key]
    node = report[block][key]
    if isinstance(node, dict):
        return node.get("raw_ms"), node
    return node, None


def gate_failures(reports: list[dict], expected_sha: str, before_hex, after_hex, copy_hex) -> list[str]:
    fails: list[str] = []
    if len(reports) != 3:
        fails.append("three-passes")
    if not (hex64(before_hex) and before_hex == after_hex):
        fails.append("original-vault-hash")
    if not (hex64(before_hex) and hex64(copy_hex) and before_hex == copy_hex):
        fails.append("original-copy-digest")
    per: list[dict] = []
    vault_hashes = []
    for index, report in enumerate(reports):
        if not isinstance(report, dict):
            fails.append(f"git-sha-pass-{index}")
            per.append({})
            vault_hashes.append(None)
            continue
        inv = report.get("invocation") if isinstance(report.get("invocation"), dict) else {}
        # read_git_state writes git_dirty null whenever it can read a sha, including
        # when an untracked file is present. Null is not a clean-tree proof. The proof
        # is the detached origin/master HEAD checked before the passes, plus git_sha
        # in each file equaling that HEAD. A non-null git_dirty still fails: this
        # writer never emits one.
        if inv.get("git_sha") != expected_sha:
            fails.append(f"git-sha-pass-{index}")
        if "git_dirty" not in inv or inv.get("git_dirty") is not None:
            fails.append(f"git-dirty-pass-{index}")
        dataset = report.get("vault_copy_dataset") if isinstance(report.get("vault_copy_dataset"), dict) else {}
        vault_hashes.append(dataset.get("vault_copy_lf_sha256"))
        got_by_name = {}
        for block, key, need in GATED:
            name = f"{block}.{key}"
            try:
                raw, stats = series_of(report, block, key)
            except (KeyError, TypeError):
                fails.append(f"missing {name}")
                continue
            if not isinstance(raw, list) or not isinstance(stats, dict):
                fails.append(f"raw {name}")
                continue
            got = recompute(raw)
            if got is None:
                fails.append(f"raw {name}")
                continue
            if got["n"] != need:
                fails.append(f"length {name}")
            if got["idx"] >= got["n"] - 1:
                fails.append(f"p95-is-max {name}")
            try:
                printed_ok = stats.get("n") == got["n"] and f3(stats.get("p50")) == f3(got["p50"]) and f3(stats.get("p95")) == f3(got["p95"])
            except (TypeError, ValueError):
                printed_ok = False
            if not printed_ok:
                fails.append(f"printed {name}")
            got_by_name[name] = got
        per.append(got_by_name)
    if len(set(vault_hashes)) != 1 or not hex64(vault_hashes[0] if vault_hashes else None) or vault_hashes[0] != copy_hex:
        fails.append("vault-copy-hash")
    if len(per) == 3:
        for left, right in ((0, 1), (0, 2), (1, 2)):
            for block, key, _need in GATED:
                name = f"{block}.{key}"
                a, b = per[left].get(name), per[right].get(name)
                if a is None or b is None:
                    continue
                for stat in ("p50", "p95"):
                    if drift(a[stat], b[stat]) > Decimal("0.20"):
                        fails.append(f"drift {name} {stat}")
    return fails


def measure_flags_ok(text: str) -> bool:
    if "def with_raw(" not in text:
        return False
    flags = []
    for line in text.splitlines():
        stripped = line.strip()
        if "add_argument(" not in stripped:
            continue
        for quote in ("'", '"'):
            marker = f"add_argument({quote}"
            if marker in stripped:
                flags.append(stripped.split(marker, 1)[1].split(quote, 1)[0])
    return flags == ["--vault-copy"]


def measure_argv(python: str, script: Path, dest: Path) -> list[str]:
    return [python, str(script), "--vault-copy", str(dest)]


def digest_lines(vault: Path) -> str:
    """The manifest at tools/measure_laptop.py lines 495-501. Oracle for --self-check."""
    md_files = sorted(
        (p for p in vault.rglob("*.md") if p.is_file() and not p.is_symlink()),
        key=lambda p: p.relative_to(vault).as_posix(),
    )
    manifest = hashlib.sha256()
    for path in md_files:
        rel = path.relative_to(vault).as_posix()
        lf_sha = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        manifest.update(f"{rel}:{lf_sha}\n".encode("utf-8"))
    return manifest.hexdigest()


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _loose_sha(path: Path) -> str | None:
    if not path.is_file() or path.is_symlink():
        return None
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    return text if sha40(text) else None


def _packed_sha(packed: Path, ref: str) -> str | None:
    if not packed.is_file() or packed.is_symlink():
        return None
    for line in packed.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line or line.startswith("#") or line.startswith("^"):
            continue
        sha, _, name = line.partition(" ")
        if name.strip() == ref and sha40(sha):
            return sha
    return None


def read_detached_master(repo: Path):
    git_path = repo / ".git"
    if git_path.is_file() and not git_path.is_symlink():
        line = git_path.read_text(encoding="utf-8", errors="replace").strip()
        if not line.startswith("gitdir:"):
            return "REFUSED gitdir-unreadable"
        raw = line.split(":", 1)[1].strip()
        git_dir = Path(raw)
        if not git_dir.is_absolute():
            git_dir = (repo / git_dir).resolve()
    elif git_path.is_dir() and not git_path.is_symlink():
        git_dir = git_path
    else:
        return "REFUSED no-gitdir"
    head_text = (git_dir / "HEAD").read_text(encoding="utf-8", errors="replace").strip()
    if head_text.startswith("ref:") or not sha40(head_text):
        return "REFUSED not-detached"
    common = git_dir
    pointer = git_dir / "commondir"
    if pointer.is_file() and not pointer.is_symlink():
        raw = pointer.read_text(encoding="utf-8", errors="replace").strip()
        common = Path(raw)
        if not common.is_absolute():
            common = (git_dir / common).resolve()
    origin = _loose_sha(common / "refs" / "remotes" / "origin" / "master")
    if origin is None:
        origin = _packed_sha(common / "packed-refs", "refs/remotes/origin/master")
    if origin is None:
        return "REFUSED origin-master-unreadable"
    if origin != head_text:
        return "REFUSED head-not-origin-master"
    return head_text


def accepted_head(result) -> str | None:
    """Success is the 40-hex HEAD. Refusal strings are not success."""
    if sha40(result):
        return result
    return None


def snapshot(meas: Path) -> set[str]:
    if not meas.is_dir() or meas.is_symlink():
        return set()
    return {p.name for p in meas.glob("laptop-*.txt") if p.is_file() and not p.is_symlink()}


def tree_has_symlink(root: Path) -> bool:
    """True when root or anything under it is a symlink. Does not follow links."""
    if root.is_symlink():
        return True
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        for name in [*dirnames, *filenames]:
            if (current / name).is_symlink():
                return True
    return False


def copy_regular_tree(src: Path, dst: Path) -> None:
    """Copy regular files only. Caller must already have refused a tree with a symlink.

    Skipping a link here stops the copy from following it into the original vault.
    The markdown digest does not see those links, so the caller also requires the
    original digest to equal the copy digest.
    """
    dst.mkdir()
    for dirpath, dirnames, filenames in os.walk(src, followlinks=False):
        current = Path(dirpath)
        dirnames[:] = [name for name in dirnames if not (current / name).is_symlink()]
        target = dst / current.relative_to(src)
        target.mkdir(exist_ok=True)
        for name in filenames:
            source = current / name
            if source.is_symlink() or not source.is_file():
                continue
            shutil.copyfile(source, target / name)
    (dst / ".sb-vault-copy").write_text("marked-copy\n", encoding="utf-8", newline="\n")


def make_report(value_for, sha: str, vault: str, *, dirty=None, bad_print: str | None = None,
                onnx_string: bool = False, lengths: dict | None = None) -> dict:
    report = {
        "invocation": {"git_sha": sha, "git_dirty": dirty},
        "vault_copy_dataset": {"vault_copy_lf_sha256": vault},
        "hermes3_3b": {},
        "idle_benchmarks": {},
        "while_generating_benchmarks": {},
    }
    for block, key, need in GATED:
        name = f"{block}.{key}"
        if onnx_string and key.startswith("onnx"):
            report[block][key] = "NOT_INSTALLED"
            continue
        raw = [float(value_for(name))] * (lengths or {}).get(name, need)
        got = recompute(raw)
        stats = {"n": got["n"], "p50": got["p50"], "p95": got["p95"]}
        if bad_print == name:
            stats["p50"] = 999.0
        if block == "hermes3_3b":
            report[block][f"{key}_raw"] = raw
            report[block][key] = stats
        else:
            report[block][key] = {"raw_ms": raw, **stats}
    return report


def self_check() -> int:
    failed = []
    sha, vault = "a" * 40, "b" * 64

    def ten(_name: str) -> float:
        return 10.0

    def eight(_name: str) -> float:
        return 8.0

    def low(_name: str) -> float:
        return 7.5

    def zero(_name: str) -> float:
        return 0.0

    def five(_name: str) -> float:
        return 5.0

    clean = [make_report(ten, sha, vault) for _ in range(3)]
    if gate_failures(clean, sha, vault, vault, vault):
        failed.append("clean-trio")
    boundary = [make_report(ten, sha, vault), make_report(eight, sha, vault), make_report(eight, sha, vault)]
    if gate_failures(boundary, sha, vault, vault, vault):
        failed.append("boundary-20")
    if not any(item.startswith("drift ") for item in gate_failures(
        [make_report(ten, sha, vault), make_report(low, sha, vault), make_report(ten, sha, vault)],
        sha, vault, vault, vault,
    )):
        failed.append("over-20")
    if gate_failures([make_report(zero, sha, vault) for _ in range(3)], sha, vault, vault, vault):
        failed.append("both-zero")
    if not any(item.startswith("drift ") for item in gate_failures(
        [make_report(zero, sha, vault), make_report(five, sha, vault), make_report(five, sha, vault)],
        sha, vault, vault, vault,
    )):
        failed.append("one-zero")
    short = [make_report(ten, sha, vault, lengths={f"{b}.{k}": 5 for b, k, _n in GATED}) for _ in range(3)]
    short_fails = gate_failures(short, sha, vault, vault, vault)
    if not any(item.startswith("length ") for item in short_fails) or not any(item.startswith("p95-is-max ") for item in short_fails):
        failed.append("length-5")
    if not any(item.startswith("raw ") for item in gate_failures(
        [make_report(ten, sha, vault, onnx_string=True) for _ in range(3)], sha, vault, vault, vault,
    )):
        failed.append("not-installed")
    if not any(item.startswith("printed ") for item in gate_failures(
        [make_report(ten, sha, vault, bad_print="hermes3_3b.warm_load_ms") for _ in range(3)],
        sha, vault, vault, vault,
    )):
        failed.append("printed-stat")
    if "three-passes" not in gate_failures(clean[:2], sha, vault, vault, vault):
        failed.append("two-files")
    changed = list(clean)
    changed[2] = make_report(ten, sha, "c" * 64)
    if "vault-copy-hash" not in gate_failures(changed, sha, vault, vault, vault):
        failed.append("vault-mismatch")
    if "vault-copy-hash" not in gate_failures(clean, sha, vault, vault, "d" * 64):
        failed.append("copy-mismatch")
    if "original-vault-hash" not in gate_failures(clean, sha, vault, "e" * 64, vault):
        failed.append("original-mismatch")
    dirty = [make_report(ten, sha, vault, dirty=False) for _ in range(3)]
    if not any(item.startswith("git-dirty-pass-") for item in gate_failures(dirty, sha, vault, vault, vault)):
        failed.append("dirty-not-null")
    same_copy = [make_report(ten, sha, "d" * 64) for _ in range(3)]
    if "original-copy-digest" not in gate_failures(same_copy, sha, vault, vault, "d" * 64):
        failed.append("original-copy-digest")
    if not any(item.startswith("git-sha-pass-") for item in gate_failures(clean, "f" * 40, vault, vault, vault)):
        failed.append("sha-mismatch")
    text = (SCRIPT_REPO / "tools" / "measure_laptop.py").read_text(encoding="utf-8")
    if not measure_flags_ok(text) or measure_flags_ok(text + "\n    ap.add_argument('--out')\n"):
        failed.append("flags")
    argv = measure_argv(sys.executable, SCRIPT_REPO / "tools" / "measure_laptop.py", Path("/copy"))
    if argv[2:] != ["--vault-copy", str(Path("/copy"))] or "--original-vault" in argv:
        failed.append("argv")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        vault_dir = root / "vault"
        (vault_dir / "sub").mkdir(parents=True)
        (vault_dir / "a.md").write_bytes(b"hello\r\n")
        (vault_dir / "sub" / "b.md").write_text("x", encoding="utf-8")
        link_ok = False
        try:
            (vault_dir / "skip.md").symlink_to(vault_dir / "a.md")
            link_ok = True
        except OSError:
            link_ok = False
        measure = load_module(SCRIPT_REPO / "tools" / "measure_laptop.py", "measure_laptop_self_check")
        got = measure.load_vault_copy_corpus(vault_dir)[0]["vault_copy_lf_sha256"]
        if got != digest_lines(vault_dir):
            failed.append("digest")
        plain = root / "plain"
        (plain / "notes").mkdir(parents=True)
        (plain / "notes" / "n.md").write_bytes(b"note\r\n")
        (plain / "2-atoms").mkdir()
        (plain / "2-atoms" / "a.md").write_text("atom\n", encoding="utf-8")
        copied = root / "plain-copy"
        copy_regular_tree(plain, copied)
        symlink_bad = tree_has_symlink(plain) or digest_lines(plain) != digest_lines(copied)
        if link_ok and not tree_has_symlink(vault_dir):
            symlink_bad = True
        if symlink_bad:
            failed.append("symlink-refuse")
        git_ok = root / "ok"
        git_ok.mkdir()
        (git_ok / ".git").mkdir()
        (git_ok / ".git" / "HEAD").write_text(sha + "\n", encoding="utf-8")
        origin_ref = git_ok / ".git" / "refs" / "remotes" / "origin"
        origin_ref.mkdir(parents=True)
        (origin_ref / "master").write_text(sha + "\n", encoding="utf-8")
        if read_detached_master(git_ok) != sha or accepted_head(read_detached_master(git_ok)) != sha:
            failed.append("detached-match")
        if accepted_head("REFUSED not-detached") is not None:
            failed.append("detached-match")
        writer = measure.read_git_state(git_ok)
        (git_ok / "extra.txt").write_text("x\n", encoding="utf-8")
        writer_after = measure.read_git_state(git_ok)
        if (
            writer.get("git_sha") != sha or writer.get("git_dirty") is not None
            or writer_after.get("git_sha") != sha or writer_after.get("git_dirty") is not None
        ):
            failed.append("writer-null-untracked")
        wt = root / "wt"
        common = root / "wt-common"
        gitdir = root / "wt-git"
        wt.mkdir()
        common.mkdir()
        gitdir.mkdir()
        (wt / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
        (gitdir / "commondir").write_text("../wt-common\n", encoding="utf-8")
        (gitdir / "HEAD").write_text(sha + "\n", encoding="utf-8")
        (common / "refs" / "remotes" / "origin").mkdir(parents=True)
        (common / "refs" / "remotes" / "origin" / "master").write_text(sha + "\n", encoding="utf-8")
        orig = root / "orig"
        orig.mkdir()
        dest_parent = root / "destparent"
        dest_parent.mkdir()
        dest = dest_parent / "copy"
        buf = io.StringIO()
        with redirect_stdout(buf):
            detached_rc = run(orig, dest, wt)
        detached_out = buf.getvalue().strip()
        if detached_rc != 2 or detached_out != "REFUSED measure-script-unreadable" or dest.exists() or sha in detached_out:
            failed.append("detached-run")
        (gitdir / "HEAD").write_text("ref: refs/heads/master\n", encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            branch_rc = run(orig, dest, wt)
        branch_out = buf.getvalue().strip()
        if branch_rc != 2 or branch_out != "REFUSED not-detached" or dest.exists():
            failed.append("branch-run")
        (git_ok / ".git" / "HEAD").write_text("ref: refs/heads/master\n", encoding="utf-8")
        if read_detached_master(git_ok) != "REFUSED not-detached":
            failed.append("branch-head")
        packed = root / "packed"
        (packed / ".git").mkdir(parents=True)
        (packed / ".git" / "HEAD").write_text(sha + "\n", encoding="utf-8")
        (packed / ".git" / "packed-refs").write_text(f"{sha} refs/remotes/origin/master\n", encoding="utf-8")
        if read_detached_master(packed) != sha:
            failed.append("packed-ref")
        work = root / "work"
        common = root / "common"
        wtgit = root / "wtgit"
        common.mkdir()
        wtgit.mkdir()
        (work).mkdir()
        (work / ".git").write_text(f"gitdir: {wtgit}\n", encoding="utf-8")
        (wtgit / "commondir").write_text("../common\n", encoding="utf-8")
        (wtgit / "HEAD").write_text(sha + "\n", encoding="utf-8")
        (common / "refs" / "remotes" / "origin").mkdir(parents=True)
        (common / "refs" / "remotes" / "origin" / "master").write_text("ab" * 20 + "\n", encoding="utf-8")
        if read_detached_master(work) != "REFUSED head-not-origin-master":
            failed.append("worktree-mismatch")
        if accepted_head(read_detached_master(work)) is not None:
            failed.append("worktree-mismatch")
    cases = 26
    if failed:
        print(f"SELF_CHECK cases={cases} failed={len(failed)}")
        for item in failed:
            print(item)
        return 1
    print(f"SELF_CHECK cases={cases} failed=0")
    return 0


def run(original_raw: Path, dest_raw: Path, worktree_raw: Path) -> int:
    worktree = worktree_raw.expanduser().resolve()
    original = original_raw.expanduser().resolve()
    dest = dest_raw.expanduser().resolve()
    if (worktree / "buildlog" / "HALT").exists():
        print("REFUSED halt")
        return 2
    detached = read_detached_master(worktree)
    head = accepted_head(detached)
    if head is None:
        print(detached if isinstance(detached, str) else "REFUSED not-detached")
        return 2
    script = worktree / "tools" / "measure_laptop.py"
    try:
        script_text = script.read_text(encoding="utf-8")
    except OSError:
        print("REFUSED measure-script-unreadable")
        return 2
    if not measure_flags_ok(script_text):
        print("REFUSED measure-script-flags")
        return 2
    if not original.is_dir():
        print("REFUSED original-missing")
        return 2
    meas = worktree / "buildlog" / "measurements"
    if meas.is_symlink() or (meas.exists() and not meas.is_dir()):
        print("REFUSED measurements-dir")
        return 2
    if (meas / HASH_NAME).exists():
        print("REFUSED hash-file-exists")
        return 2
    if dest.exists() or not dest.parent.is_dir():
        print("REFUSED copy-dest")
        return 2
    measure = load_module(script, "measure_laptop_master")
    for repo in (worktree, SCRIPT_REPO):
        if measure.same_path(dest, repo) or measure.path_contains(repo, dest) or measure.path_contains(dest, repo):
            print("REFUSED copy-dest-overlaps-repo")
            return 2
    if measure.same_path(dest, original) or measure.path_contains(original, dest) or measure.path_contains(dest, original):
        print("REFUSED copy-dest-overlaps-original")
        return 2
    config = load_module(worktree / "scripts" / "config.py", "sb_config_worktree")
    lives = measure.live_vault_candidates(config.read_persisted_vault_dir)
    lives.append(original)
    try:
        measure.refuse_vault_relations(dest, lives)
    except SystemExit as exc:
        print(f"REFUSED {exc}")
        return 2
    if tree_has_symlink(original):
        print("REFUSED symlink-in-original")
        return 2
    try:
        before_hex = measure.load_vault_copy_corpus(original)[0]["vault_copy_lf_sha256"]
    except OSError:
        print("REFUSED original-unreadable")
        return 2
    try:
        copy_regular_tree(original, dest)
        measure.resolve_vault_copy(str(dest), lives)
        copied_hex = measure.load_vault_copy_corpus(dest)[0]["vault_copy_lf_sha256"]
    except SystemExit as exc:
        print(f"REFUSED {exc}")
        return 2
    except OSError:
        print("REFUSED copy-failed")
        return 2
    if copied_hex != before_hex:
        print("REFUSED original-copy-digest")
        return 2
    argv = measure_argv(sys.executable, script, dest)
    if original in [Path(part) for part in argv] or "--original-vault" in argv:
        print("REFUSED argv")
        return 2
    new_files: list[Path] = []
    child_fail = False
    for _pass in range(3):
        before_names = snapshot(meas)
        rc = subprocess.run(argv, cwd=str(worktree)).returncode
        new = sorted(snapshot(meas) - before_names)
        if rc != 0 or len(new) != 1:
            child_fail = True
        if len(new) == 1:
            new_files.append(meas / new[0])
    try:
        after_hex = measure.load_vault_copy_corpus(original)[0]["vault_copy_lf_sha256"]
        copy_hex = measure.load_vault_copy_corpus(dest)[0]["vault_copy_lf_sha256"]
    except OSError:
        print("STEP3_RERUN FAIL")
        print("digest-unreadable")
        return 1
    meas.mkdir(parents=True, exist_ok=True)
    (meas / HASH_NAME).write_text(f"{before_hex}\n{after_hex}\n", encoding="utf-8", newline="\n")
    reports = []
    for path in new_files:
        try:
            reports.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            reports.append({})
    fails = gate_failures(reports, head, before_hex, after_hex, copy_hex)
    if child_fail:
        fails.append("child-pass")
    if len(new_files) != 3:
        fails.append("three-files")
    print(f"ORIGINAL_BEFORE {before_hex}")
    print(f"ORIGINAL_AFTER {after_hex}")
    if fails:
        print("STEP3_RERUN FAIL")
        for item in fails:
            print(item)
        return 1
    print("STEP3_RERUN PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Owner-run Step 3 controlled laptop re-run")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("--original-vault")
    parser.add_argument("--copy-dest")
    parser.add_argument("--master-worktree")
    args = parser.parse_args(argv)
    if args.self_check:
        if args.original_vault or args.copy_dest or args.master_worktree:
            print("REFUSED self-check-takes-no-path")
            return 2
        return self_check()
    if not (args.original_vault and args.copy_dest and args.master_worktree):
        print("REFUSED missing-args")
        return 2
    return run(Path(args.original_vault), Path(args.copy_dest), Path(args.master_worktree))


if __name__ == "__main__":
    sys.exit(main())
