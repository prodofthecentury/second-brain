#!/usr/bin/env python3
"""PLAN Step 3 laptop baseline. One flag: --vault-copy (a marked copy, never the live vault).

Writes only under buildlog/measurements/. Talks only to 127.0.0.1:11434.
Refuses if hermes3:3b or nomic-embed-text is missing. Never pulls a model.
Subprocesses: ollama --version, ollama ps, ollama list. Nothing else.
"""
from __future__ import annotations

import argparse, datetime, hashlib, json, math, os, pathlib, platform, shutil, struct
import statistics, subprocess, sys, threading, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
MEASUREMENTS_DIR = REPO_ROOT / "buildlog" / "measurements"
OLLAMA_URL = "http://127.0.0.1:11434"
GEN_MODEL, EMBED_MODEL = "hermes3:3b", "nomic-embed-text"
N_TRIALS = 30
N_ONNX_TRIALS = 40
_RELATION_PROCESSOR_CORE = 0
VAULT_COPY_MARKER = ".sb-vault-copy"
_ALLOWED_HTTP = {"/api/tags", "/api/ps", "/api/generate", "/api/embed"}
_ALLOWED_OLLAMA = (("ollama", "--version"), ("ollama", "ps"), ("ollama", "list"))
_EMBED_PAD = "local latency probe sentence for the embedder"
_CE_PAD = "synthetic cross encoder document used only when the vault copy has no atom text"

QUERIES = [
    "modular software boundary information hiding", "local sqlite fts5 search index rebuild",
    "deterministic parser certificate independent checker", "hardware capability ram cpu profile",
    "markdown canonical source of truth durability", "offline local model privacy constraint",
    "citation verification byte offset sha256", "quarantined inbox capture risk scan",
    "cross encoder reranker latency budget", "temporal validity superseded decision log",
    "sandbox job object fail closed process", "hybrid lexical semantic retrieval recall",
    "immutable note snapshot evidence anchor", "episodic experience record summary",
    "contradiction detection structural check", "workspace project tag isolation",
    "loopback endpoint network boundary policy", "wheel packaging portable installation",
    "embedding vector dimension cosine candidate", "tokenization porter stem stop words",
    "review queue human approval transition", "append only hash chain ledger audit",
    "context window keep alive runtime options", "concurrent generation cpu contention",
    "backup snapshot recovery verification", "schema validation frontmatter metadata",
    "knowledge pack defensive security licence", "abstention decline uncertain question",
    "unit conversion exact rational arithmetic", "duplicate fact identity note position",
]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise RuntimeError(f"refusing Ollama redirect to {newurl}")


def path_key(value: str | pathlib.Path) -> str:
    """Case-folded path key. Both sides resolve symlinks and junctions first.

    Windows drive paths stay lexical on other hosts: Path.resolve would join
    ``C:/...`` onto the local cwd. On Windows, resolve follows junctions too.
    """
    text = str(value).strip().replace("\\", "/")
    if os.name != "nt" and len(text) >= 2 and text[1] == ":" and text[0].isalpha():
        parts: list[str] = []
        for part in text[2:].split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                if parts:
                    parts.pop()
                continue
            parts.append(part)
        return (text[0] + ":/" + "/".join(parts)).casefold()
    # realpath, via Path.resolve(strict=False), then the existing case-fold.
    resolved = pathlib.Path(value).expanduser().resolve(strict=False)
    return os.path.normpath(str(resolved)).replace("\\", "/").casefold()


def same_path(left: str | pathlib.Path, right: str | pathlib.Path) -> bool:
    return path_key(left) == path_key(right)


def path_contains(parent: str | pathlib.Path, child: str | pathlib.Path) -> bool:
    """True when child is strictly inside parent."""
    parent_key = path_key(parent).rstrip("/")
    child_key = path_key(child).rstrip("/")
    return child_key.startswith(parent_key + "/")


def _inside(child: pathlib.Path, parent: pathlib.Path) -> bool:
    return same_path(child, parent) or path_contains(parent, child)


def _cycle(items: list[str], n: int, pad: str) -> list[str]:
    src = items or [pad]
    return [src[i % len(src)] for i in range(n)]


def stats_summary(vals: list[float]) -> dict[str, float | int]:
    if not vals:
        return {"n": 0, "p50": 0.0, "p95": 0.0, "mean": 0.0, "min": 0.0, "max": 0.0}
    s = sorted(vals)
    p95_idx = min(len(s) - 1, max(0, math.ceil(0.95 * len(s)) - 1))
    return {
        "n": len(s), "p50": round(float(statistics.median(s)), 3),
        "p95": round(float(s[p95_idx]), 3), "max": round(float(s[-1]), 3),
        "mean": round(float(statistics.fmean(s)), 3), "min": round(float(s[0]), 3),
    }


def with_raw(vals: list[float]) -> dict:
    raw = [round(float(v), 3) for v in vals]
    return {"raw_ms": raw, **stats_summary(raw)}


def measurement_output_path(when: datetime.datetime | None = None) -> pathlib.Path:
    """Dated file directly inside buildlog/measurements/. No caller-chosen path."""
    when = when or datetime.datetime.now(ZoneInfo("Pacific/Auckland"))
    cur = REPO_ROOT
    for part in ("buildlog", "measurements"):
        cur = cur / part
        if cur.is_symlink():
            sys.exit(f"refusing symlinked measurements directory: {part}")
    measurements = cur.resolve()
    if not _inside(measurements, REPO_ROOT):
        sys.exit("refusing measurements directory outside the repo")
    name = f"laptop-{when.strftime('%Y-%m-%dT%H%M%S')}.txt"
    out = measurements / name
    if out.exists():
        stamp = when.strftime("%Y-%m-%dT%H%M%S")
        for n in range(2, 100):
            cand = measurements / f"laptop-{stamp}-{n}.txt"
            if not cand.exists():
                out = cand
                break
    if out.parent.resolve() != measurements or not _inside(out.resolve(), measurements):
        sys.exit("refusing to write outside buildlog/measurements/")
    measurements.mkdir(parents=True, exist_ok=True)
    return out


def get_ram_gib() -> dict[str, float | None]:
    try:
        if os.name == "nt":
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMORYSTATUSEX(dwLength=ctypes.sizeof(MEMORYSTATUSEX))
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return {"total_gib": None, "free_gib": None}
            gib = float(1024 ** 3)
            return {"total_gib": round(m.ullTotalPhys / gib, 3), "free_gib": round(m.ullAvailPhys / gib, 3)}
        meminfo = pathlib.Path("/proc/meminfo")
        if meminfo.is_file():
            mem: dict[str, int] = {}
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                if ":" not in line:
                    continue
                key, rest = line.split(":", 1)
                bits = rest.split()
                if bits and bits[0].isdigit():
                    mem[key.strip()] = int(bits[0]) * 1024
            if "MemTotal" in mem:
                gib = float(1024 ** 3)
                avail = mem.get("MemAvailable", mem.get("MemFree"))
                return {
                    "total_gib": round(mem["MemTotal"] / gib, 3),
                    "free_gib": round(avail / gib, 3) if avail is not None else None,
                }
    except Exception:
        pass
    return {"total_gib": None, "free_gib": None}


def get_cpu_info() -> dict[str, str | int | None]:
    model: str | None = None
    physical: int | None = None
    logical = os.cpu_count()
    cpuinfo = pathlib.Path("/proc/cpuinfo")
    if sys.platform.startswith("linux") and cpuinfo.is_file():
        pairs: set[tuple[str, str]] = set()
        phys_id, core_id = "0", None
        try:
            lines = cpuinfo.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            lines = []
        for line in lines:
            if not line.strip():
                if core_id is not None:
                    pairs.add((phys_id, core_id))
                phys_id, core_id = "0", None
                continue
            if line.startswith("model name") and model is None:
                model = line.split(":", 1)[1].strip() or None
            elif line.startswith("physical id"):
                phys_id = line.split(":", 1)[1].strip()
            elif line.startswith("core id"):
                core_id = line.split(":", 1)[1].strip()
        if core_id is not None:
            pairs.add((phys_id, core_id))
        if pairs:
            physical = len(pairs)
    if sys.platform == "win32":
        win_model, win_cores = windows_cpu_model_and_cores()
        model = win_model or model
        physical = win_cores if win_cores is not None else physical
    return {"model": model, "physical_cores": physical, "logical_cores": logical}


def count_processor_cores_ex(blob: bytes) -> int | None:
    """Count RelationProcessorCore records in a GetLogicalProcessorInformationEx buffer.

    Each record starts with Relationship (DWORD) and Size (DWORD). Size covers the whole record.
    """
    offset = 0
    cores = 0
    if len(blob) < 8:
        return None
    while offset + 8 <= len(blob):
        relationship, size = struct.unpack_from("<II", blob, offset)
        if size < 8 or offset + size > len(blob):
            return None
        if relationship == _RELATION_PROCESSOR_CORE:
            cores += 1
        offset += size
    return cores or None


def windows_cpu_model_and_cores() -> tuple[str | None, int | None]:
    """CPU brand from winreg ProcessorNameString and physical cores from kernel32. No subprocess."""
    if sys.platform != "win32":
        return None, None
    model = None
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as key:
            value, _kind = winreg.QueryValueEx(key, "ProcessorNameString")
        text = str(value).strip()
        model = text or None
    except OSError:
        model = None
    cores = None
    try:
        import ctypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetLogicalProcessorInformationEx.argtypes = [
            ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong),
        ]
        kernel.GetLogicalProcessorInformationEx.restype = ctypes.c_int
        length = ctypes.c_ulong(0)
        kernel.GetLogicalProcessorInformationEx(_RELATION_PROCESSOR_CORE, None, ctypes.byref(length))
        if length.value >= 8:
            buf = ctypes.create_string_buffer(length.value)
            if kernel.GetLogicalProcessorInformationEx(_RELATION_PROCESSOR_CORE, buf, ctypes.byref(length)):
                cores = count_processor_cores_ex(buf.raw[: length.value])
    except (OSError, AttributeError):
        cores = None
    return model, cores


def get_os_summary() -> str | None:
    """OS string without platform.platform(), which shells out to uname -p."""
    try:
        u = os.uname()
    except AttributeError:
        u = None
    if u is not None:
        return f"{u.sysname}-{u.release}-{u.machine}"
    try:
        parts = [platform.system(), platform.release(), platform.machine()]
    except Exception:
        return None
    text = "-".join(p for p in parts if p)
    return text or None


def _check_http_path(path: str) -> None:
    bare = path.split("?", 1)[0]
    if bare == "/api/pull" or bare not in _ALLOWED_HTTP:
        raise RuntimeError(f"refusing Ollama path {path} (no pull, localhost allowlist only)")


def http_json(method: str, path: str, payload: dict | None = None, timeout: float = 180.0) -> dict:
    _check_http_path(path)
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        OLLAMA_URL + path, data=data, method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
    with opener.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def http_stream_lines(path: str, payload: dict, timeout: float = 180.0):
    _check_http_path(path)
    req = urllib.request.Request(
        OLLAMA_URL + path, data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
    with opener.open(req, timeout=timeout) as resp:
        for raw_line in resp:
            yield raw_line


def _path_is_cwd_or_inside(path: pathlib.Path) -> bool:
    cwd = pathlib.Path.cwd()
    return same_path(path, cwd) or path_contains(cwd, path) or path_contains(REPO_ROOT, path) or same_path(path, REPO_ROOT)


def resolve_ollama_executable() -> str | None:
    """Absolute ollama from PATH, never a cwd-relative or repo-local shadow."""
    cwd_key = path_key(pathlib.Path.cwd())
    kept: list[str] = []
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or entry == os.curdir:
            continue
        try:
            if path_key(entry) == cwd_key:
                continue
        except OSError:
            continue
        kept.append(entry)
    found = shutil.which("ollama", path=os.pathsep.join(kept))
    if not found:
        return None
    candidate = pathlib.Path(found)
    if not candidate.is_absolute():
        return None
    try:
        resolved = candidate.resolve()
    except OSError:
        return None
    if _path_is_cwd_or_inside(resolved):
        return None
    return str(resolved)


def ollama_cmd(args: tuple[str, ...]) -> str | None:
    if args not in _ALLOWED_OLLAMA:
        raise RuntimeError(f"refusing subprocess: {args}")
    exe = resolve_ollama_executable()
    if exe is None:
        return None
    try:
        out = subprocess.check_output([exe, *args[1:]], text=True, timeout=10, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    text = out.strip()
    return text or None


def _sha_from_packed_refs(git_dir: pathlib.Path, ref: str) -> str | None:
    packed = git_dir / "packed-refs"
    if not packed.is_file():
        return None
    for line in packed.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line or line.startswith("#") or line.startswith("^"):
            continue
        sha, _, name = line.partition(" ")
        if name.strip() == ref and all(c in "0123456789abcdef" for c in sha):
            return sha
    return None


def read_git_state(repo: pathlib.Path) -> dict[str, str | None]:
    """Read HEAD from .git files. Dirty stays null (no git subprocess)."""
    note = (
        "git_dirty is null. A clean tree is proved by a detached origin/master worktree, "
        "and git_sha must equal that origin/master tip."
    )
    try:
        git_path = repo / ".git"
        if git_path.is_file():
            line = git_path.read_text(encoding="utf-8").strip()
            if not line.startswith("gitdir:"):
                return {"git_sha": None, "git_dirty": None, "git_note": "gitdir pointer unreadable"}
            raw = line.split(":", 1)[1].strip()
            git_dir = pathlib.Path(raw)
            if not git_dir.is_absolute():
                git_dir = (repo / git_dir)
        elif git_path.is_dir() and not git_path.is_symlink():
            git_dir = git_path
        else:
            return {"git_sha": None, "git_dirty": None, "git_note": "no .git directory; git_sha and git_dirty null"}
        head = (git_dir / "HEAD").read_text(encoding="utf-8").strip()
        if head.startswith("ref:"):
            ref = head.split(None, 1)[1].strip()
            ref_file = git_dir / ref
            sha = ref_file.read_text(encoding="utf-8").strip() if ref_file.is_file() else _sha_from_packed_refs(git_dir, ref)
        else:
            sha = head
        if sha and all(c in "0123456789abcdef" for c in sha):
            return {"git_sha": sha, "git_dirty": None, "git_note": note}
    except OSError:
        pass
    return {"git_sha": None, "git_dirty": None, "git_note": "git state unreadable; git_sha and git_dirty null"}


def _model_names(tags: dict) -> set[str]:
    names: set[str] = set()
    for item in tags.get("models") or []:
        if isinstance(item, dict):
            for key in ("name", "model"):
                val = item.get(key)
                if isinstance(val, str) and val:
                    names.add(val)
    return names


def _model_present(names: set[str], required: str) -> bool:
    if required in names:
        return True
    return ":" not in required and f"{required}:latest" in names


def require_installed_models() -> None:
    """GET /api/tags only. Exit before any /api/generate or /api/embed if a model is missing."""
    try:
        tags = http_json("GET", "/api/tags", timeout=5.0)
    except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, RuntimeError, ValueError) as exc:
        sys.exit(f"Ollama at {OLLAMA_URL} is not reachable ({exc}). Not starting a server and not pulling models.")
    names = _model_names(tags if isinstance(tags, dict) else {})
    missing = [m for m in (GEN_MODEL, EMBED_MODEL) if not _model_present(names, m)]
    if missing:
        sys.exit(
            "Refusing to run: not installed locally: "
            + ", ".join(missing)
            + ". This script does not call /api/pull or ollama pull."
        )


def default_installed_vault_dirs() -> list[pathlib.Path]:
    """Platform vault locations from scripts.config, including an editable checkout.

    config._default_installed_vault() returns None when pyproject.toml exists. The
    wheel default (%LOCALAPPDATA%\\SecondBrain\\brain, or the XDG/macOS equivalent)
    is still a live vault and must be refused.
    """
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(pathlib.Path.home() / "AppData" / "Local")
        return [pathlib.Path(base) / "SecondBrain" / "brain"]
    if sys.platform == "darwin":
        return [pathlib.Path.home() / "Library" / "Application Support" / "SecondBrain" / "brain"]
    base = os.environ.get("XDG_DATA_HOME") or str(pathlib.Path.home() / ".local" / "share")
    return [pathlib.Path(base) / "second-brain" / "brain"]


def live_vault_candidates(read_persisted=None) -> list[pathlib.Path]:
    found: list[pathlib.Path] = [REPO_ROOT / "brain", *default_installed_vault_dirs()]
    if read_persisted is not None:
        persisted = read_persisted()
        if persisted:
            found.append(pathlib.Path(persisted))
    return found


def refuse_vault_relations(vault: pathlib.Path, lives: list[pathlib.Path]) -> None:
    if same_path(vault, REPO_ROOT) or path_contains(REPO_ROOT, vault):
        sys.exit("Refusing in-repo --vault-copy (R2)")
    if path_contains(vault, REPO_ROOT):
        sys.exit("Refusing --vault-copy that is an ancestor of the repo (R2)")
    for live in lives:
        if same_path(vault, live):
            sys.exit("Refusing --vault-copy that is the live vault (R2), including via a symlink")
        if path_contains(vault, live):
            sys.exit("Refusing --vault-copy that contains the live vault (R2)")
        if path_contains(live, vault):
            sys.exit("Refusing --vault-copy inside the live vault (R2)")


def resolve_vault_copy(raw: str, lives: list[pathlib.Path] | None = None) -> pathlib.Path:
    """Resolve symlinks, then refuse in-repo, ancestor, live-vault, and unmarked copies."""
    vault = pathlib.Path(raw).expanduser().resolve()
    if not vault.is_dir():
        sys.exit("Refusing --vault-copy: not a directory after resolving symlinks")
    refuse_vault_relations(vault, lives or [])
    marker = vault / VAULT_COPY_MARKER
    if not marker.is_file() or marker.is_symlink():
        sys.exit("Refusing --vault-copy without a .sb-vault-copy marker file")
    return vault


def sanitize_text(raw: str) -> str:
    for env_k, tag in (("TEMP", "<TEMP>"), ("TMP", "<TEMP>"), ("LOCALAPPDATA", "<LOCALAPPDATA>"), ("USERPROFILE", "<USERPROFILE>")):
        val = os.environ.get(env_k)
        if val:
            raw = raw.replace(val, tag).replace(val.replace("\\", "/"), tag)
    return raw


def load_vault_copy_corpus(vault_copy: pathlib.Path) -> tuple[dict, list[str], list[str]]:
    md_files = sorted((p for p in vault_copy.rglob("*.md") if p.is_file() and not p.is_symlink()),
                      key=lambda p: p.relative_to(vault_copy).as_posix())
    manifest = hashlib.sha256()
    for p in md_files:
        rel = p.relative_to(vault_copy).as_posix()
        lf_sha = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        manifest.update(f"{rel}:{lf_sha}\n".encode("utf-8"))
    notes_f = sorted(p for p in (vault_copy / "notes").glob("*.md") if p.is_file()) if (vault_copy / "notes").is_dir() else []
    atoms_f = sorted(p for p in (vault_copy / "2-atoms").glob("*.md") if p.is_file()) if (vault_copy / "2-atoms").is_dir() else []
    pool = sorted([*notes_f, *atoms_f],
                  key=lambda p: hashlib.sha256(p.relative_to(vault_copy).as_posix().encode("utf-8")).hexdigest())
    embed_src = [p.read_text(encoding="utf-8", errors="replace") for p in pool[:100]]
    atom_texts = [p.read_text(encoding="utf-8", errors="replace") for p in atoms_f[:50]]
    return ({
        "vault_copy_lf_sha256": manifest.hexdigest(), "total_md_files": len(md_files),
        "notes_md_files": len(notes_f), "atoms_md_files": len(atoms_f),
        "embed_sample_count": N_TRIALS,
        "embed_char_len": stats_summary([float(len(t)) for t in _cycle(embed_src, N_TRIALS, _EMBED_PAD)]),
    }, embed_src, atom_texts)


def run_bench_suite(embed_src: list[str], atom_texts: list[str], lex_idx: str, atoms_dir: str,
                    note_paths: object, onnx_enc: object, inter_enc: object, cross_mod: object,
                    keep_alive: str) -> dict:
    from scripts.lexical_store import search_lexical_index
    from scripts.notes_store import search_notes
    queries = _cycle(QUERIES, N_TRIALS, QUERIES[0])
    onnx_queries = _cycle(QUERIES, N_ONNX_TRIALS, QUERIES[0])
    embed_ms, lex_ms, notes_ms, onnx_ms, inter_ms = [], [], [], [], []
    for txt in _cycle(embed_src, N_TRIALS, _EMBED_PAD):
        t0 = time.perf_counter()
        http_json("POST", "/api/embed", {"model": EMBED_MODEL, "input": txt, "truncate": True, "keep_alive": keep_alive})
        embed_ms.append((time.perf_counter() - t0) * 1000.0)
    for q in queries:
        t0 = time.perf_counter()
        search_lexical_index(q, lex_idx, n_results=10, atoms_dir=atoms_dir)
        lex_ms.append((time.perf_counter() - t0) * 1000.0)
        t1 = time.perf_counter()
        search_notes(q, limit=10, paths=note_paths)
        notes_ms.append((time.perf_counter() - t1) * 1000.0)
    docs12 = (atom_texts or [_CE_PAD])[:12]
    docs50 = (atom_texts or [_CE_PAD])[:50]
    if onnx_enc is not None:
        cross_mod._ONNX_PAIR_SCORE_MEMO.clear()
        for q in onnx_queries:
            t0 = time.perf_counter()
            onnx_enc.score_pairs(q, docs12)
            onnx_ms.append((time.perf_counter() - t0) * 1000.0)
    cross_mod._DOC_INTERACTION_CACHE.clear()
    for q in queries:
        t0 = time.perf_counter()
        inter_enc.score_pairs(q, docs50)
        inter_ms.append((time.perf_counter() - t0) * 1000.0)
    return {
        "n_trials": N_TRIALS,
        "n_onnx_trials": N_ONNX_TRIALS,
        "nomic_embed_ms": with_raw(embed_ms),
        "bm25_atoms_fts5_ms": with_raw(lex_ms),
        "bm25_notes_fts5_ms": with_raw(notes_ms),
        "onnx_cross_encoder_12docs_ms": with_raw(onnx_ms) if onnx_ms else "NOT_INSTALLED",
        "interaction_cross_encoder_ms": with_raw(inter_ms),
    }


def _generate_body(prompt: str, *, num_predict: int, stream: bool, keep_alive: str, num_ctx: int) -> dict:
    return {
        "model": GEN_MODEL, "prompt": prompt, "stream": stream, "keep_alive": keep_alive,
        "options": {"temperature": 0, "num_predict": num_predict, "num_ctx": num_ctx},
    }


def summarize_ps(ps_doc: dict) -> list[dict]:
    """Record /api/ps fields as returned. Do not compute keep_alive_remaining_s."""
    out = []
    for m in ps_doc.get("models") or []:
        if not isinstance(m, dict):
            continue
        out.append({
            "name": m.get("name"), "size_bytes": m.get("size"), "size_vram": m.get("size_vram"),
            "context_length": m.get("context_length"), "expires_at": m.get("expires_at"),
        })
    return out


def main(argv: list[str] | None = None) -> pathlib.Path:
    ap = argparse.ArgumentParser(description="Second Brain laptop measurement baseline (Step 3)")
    ap.add_argument("--vault-copy", required=True)
    args = ap.parse_args(argv)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    os.environ.pop("BRAIN_VAULT_DIR", None)
    import scripts.config as sb_cfg
    vault_copy = resolve_vault_copy(args.vault_copy, live_vault_candidates(sb_cfg.read_persisted_vault_dir))
    os.environ["BRAIN_VAULT_DIR"] = str(vault_copy)

    git_state = read_git_state(REPO_ROOT)
    ollama_version = ollama_cmd(("ollama", "--version"))
    ollama_ps = ollama_cmd(("ollama", "ps"))
    ollama_list = ollama_cmd(("ollama", "list"))
    require_installed_models()

    from scripts.cross_encoder import _DEFAULT_INTERACTION_ENCODER
    import scripts.cross_encoder as cross_mod
    from scripts.hardware_profile import recommended_ollama_runtime_options
    from scripts.lexical_store import rebuild_lexical_index
    from scripts.notes_store import NotePaths, rebuild_notes_index
    from scripts.ollama_endpoint import ollama_keep_alive

    keep_alive = ollama_keep_alive()
    ram_probe = get_ram_gib()
    profile = type("RamProfile", (), {})()
    profile.total_ram_gib = float(ram_probe["total_gib"] or 0.0)
    profile.available_ram_gib = float(ram_probe["free_gib"] or 0.0)
    profile.vram_gib = 0.0
    profile.gpu_backend = "cpu"
    runtime = recommended_ollama_runtime_options(profile, model_name=GEN_MODEL)
    num_ctx = int(runtime["num_ctx"])
    applied = {"keep_alive": keep_alive, "num_ctx": num_ctx, "unload_keep_alive": 0}

    tz_nz = ZoneInfo("Pacific/Auckland")
    t_start = datetime.datetime.now(tz_nz)
    try:
        http_json("POST", "/api/generate", {"model": GEN_MODEL, "prompt": "", "keep_alive": 0, "stream": False,
                                            "options": {"num_predict": 1, "num_ctx": num_ctx}})
        http_json("POST", "/api/embed", {"model": EMBED_MODEL, "input": "", "keep_alive": 0, "truncate": True})
        time.sleep(1.0)
        ram_idle_unloaded, ps_unloaded = get_ram_gib(), http_json("GET", "/api/ps")
        cold = http_json("POST", "/api/generate", _generate_body(
            "List integers 1 to 20.", num_predict=48, stream=False, keep_alive=keep_alive, num_ctx=num_ctx))
        cold_load_ms = round(cold.get("load_duration", 0) / 1e6, 3)
        cold_tok_s = round(cold.get("eval_count", 0) / max(cold.get("eval_duration", 1) / 1e9, 1e-9), 3)
        warm_tok_s, warm_load_ms = [], []
        for i in range(1, N_TRIALS + 1):
            r = http_json("POST", "/api/generate", _generate_body(
                f"Count upward by {i} from {i * 10} for twenty terms.",
                num_predict=48, stream=False, keep_alive=keep_alive, num_ctx=num_ctx))
            warm_tok_s.append(round(r.get("eval_count", 0) / max(r.get("eval_duration", 1) / 1e9, 1e-9), 3))
            warm_load_ms.append(round(r.get("load_duration", 0) / 1e6, 3))
        ps_after_hermes = http_json("GET", "/api/ps")
        http_json("POST", "/api/embed", {"model": EMBED_MODEL, "input": "warmup", "truncate": True, "keep_alive": keep_alive})
        ps_both, ram_both = http_json("GET", "/api/ps"), get_ram_gib()
        alt_load_ms = []
        for step in range(2):
            rg = http_json("POST", "/api/generate", _generate_body(
                f"Say {step + 1}.", num_predict=8, stream=False, keep_alive=keep_alive, num_ctx=num_ctx))
            re_r = http_json("POST", "/api/embed", {"model": EMBED_MODEL, "input": f"ping {step}", "truncate": True,
                                                    "keep_alive": keep_alive})
            alt_load_ms += [round(rg.get("load_duration", 0) / 1e6, 3), round(re_r.get("load_duration", 0) / 1e6, 3)]
        ps_after_alt = http_json("GET", "/api/ps")
        loaded_names = [str(m.get("name", "")) for m in ps_after_alt.get("models", []) if isinstance(m, dict)]
        co_resident = (any(GEN_MODEL in n for n in loaded_names) and any(EMBED_MODEL in n for n in loaded_names)
                       and max(alt_load_ms, default=9999.0) < 500.0)

        corpus_meta, embed_src, atom_texts = load_vault_copy_corpus(vault_copy)
        vp = sb_cfg.vault_paths_for(str(vault_copy))
        t_idx = time.perf_counter()
        rebuild_lexical_index(vp["atoms_dir"], vp["lexical_index_path"])
        npaths = NotePaths.for_brain(str(vault_copy))
        rebuild_notes_index(paths=npaths)
        fts_rebuild_ms = round((time.perf_counter() - t_idx) * 1000.0, 3)
        onnx_enc, inter_enc = cross_mod.get_onnx_cross_encoder(), _DEFAULT_INTERACTION_ENCODER
        if onnx_enc is not None:
            onnx_enc.score_pairs("warmup", (atom_texts or [_CE_PAD])[:2])
        idle_metrics = run_bench_suite(embed_src, atom_texts, vp["lexical_index_path"], vp["atoms_dir"],
                                       npaths, onnx_enc, inter_enc, cross_mod, keep_alive)

        stop_ev, started_ev = threading.Event(), threading.Event()
        bg_stats = {"tokens": 0, "chunks": 0, "errors": 0, "wall_s": 0.0}

        def bg_gen() -> None:
            t0, idx = time.perf_counter(), 0
            while not stop_ev.is_set():
                idx += 1
                try:
                    for raw_line in http_stream_lines("/api/generate", _generate_body(
                        f"Explain long division step by step #{idx}.",
                        num_predict=256, stream=True, keep_alive=keep_alive, num_ctx=num_ctx)):
                        if stop_ev.is_set():
                            break
                        if json.loads(raw_line.decode("utf-8")).get("response"):
                            bg_stats["tokens"] += 1
                            started_ev.set()
                        bg_stats["chunks"] += 1
                except Exception:
                    bg_stats["errors"] += 1
                    if stop_ev.wait(0.05):
                        break
            bg_stats["wall_s"] = round(time.perf_counter() - t0, 3)

        th = threading.Thread(target=bg_gen, daemon=True)
        th.start()
        started_ev.wait(timeout=30.0)
        ram_gen, ps_gen = get_ram_gib(), http_json("GET", "/api/ps")
        load_metrics = run_bench_suite(embed_src, atom_texts, vp["lexical_index_path"], vp["atoms_dir"],
                                       npaths, onnx_enc, inter_enc, cross_mod, keep_alive)
        stop_ev.set()
        th.join(timeout=15.0)

        report = {
            "claim_status": "UNVERIFIED",
            "timestamps": {
                "start_nz": t_start.isoformat(timespec="seconds"),
                "end_nz": datetime.datetime.now(tz_nz).isoformat(timespec="seconds"),
            },
            "invocation": {
                "command": "python tools/measure_laptop.py --vault-copy <VAULT_COPY>",
                **git_state,
            },
            "machine": {
                "os": get_os_summary(), "python_version": sys.version.split()[0], "cpu": get_cpu_info(),
                "ollama_version": sanitize_text(ollama_version) if ollama_version else None,
                "ollama_ps": sanitize_text(ollama_ps) if ollama_ps else None,
                "ollama_list": sanitize_text(ollama_list) if ollama_list else None,
                "spawned_headless_ollama_serve": False,
                "ram_idle_unloaded_gib": ram_idle_unloaded, "ram_idle_both_models_loaded_gib": ram_both,
                "ram_while_generating_gib": ram_gen,
            },
            "ollama_config_and_ps": {
                "applied_generate": applied,
                "second_brain_keep_alive_default": keep_alive,
                "ps_unloaded": summarize_ps(ps_unloaded), "ps_after_hermes3": summarize_ps(ps_after_hermes),
                "ps_both_loaded": summarize_ps(ps_both), "ps_while_generating": summarize_ps(ps_gen),
                "raw_api_ps_both_loaded": ps_both,
            },
            "co_residency_max_loaded_2": {
                "both_models_stay_loaded_without_swap": co_resident,
                "loaded_model_names": loaded_names, "alternating_ping_pong_load_ms": alt_load_ms,
            },
            "hermes3_3b": {
                "cold_load_ms": cold_load_ms, "cold_tokens_per_sec": cold_tok_s,
                "warm_tokens_per_sec_raw": warm_tok_s, "warm_tokens_per_sec": stats_summary(warm_tok_s),
                "warm_load_ms_raw": warm_load_ms, "warm_load_ms": stats_summary(warm_load_ms),
                "n_trials": N_TRIALS,
            },
            "vault_copy_dataset": {**corpus_meta, "fts5_index_rebuild_ms": fts_rebuild_ms},
            "idle_benchmarks": idle_metrics,
            "while_generating_benchmarks": {"background_hermes3_activity": bg_stats, **load_metrics},
        }
        out_path = measurement_output_path(t_start)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"Wrote {out_path.name} under buildlog/measurements/ (co_resident={co_resident})")
        return out_path
    except Exception:
        raise


if __name__ == "__main__":
    main()
