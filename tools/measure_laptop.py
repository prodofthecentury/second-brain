#!/usr/bin/env python3
"""PLAN Step 3 / Q-001: Standalone Windows laptop baseline measurement script.

Operates strictly on an external vault COPY (--vault-copy outside the repo).
Emits zero vault note contents, filenames, titles, local usernames, or secrets.
"""
from __future__ import annotations

import argparse, ctypes, datetime, hashlib, json, math, os, pathlib, platform
import shutil, statistics, subprocess, sys, threading, time, urllib.request
from zoneinfo import ZoneInfo

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
OLLAMA_URL = "http://127.0.0.1:11434"
GEN_MODEL, EMBED_MODEL = "hermes3:3b", "nomic-embed-text"

QUERIES_30 = [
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


def stats_summary(vals: list[float]) -> dict[str, float | int]:
    if not vals:
        return {"n": 0, "p50": 0.0, "p95": 0.0, "mean": 0.0, "min": 0.0, "max": 0.0}
    s = sorted(vals)
    p95_idx = min(len(s) - 1, max(0, math.ceil(0.95 * len(s)) - 1))
    return {
        "n": len(s), "p50": round(float(statistics.median(s)), 3), "p95": round(float(s[p95_idx]), 3),
        "mean": round(float(statistics.fmean(s)), 3), "min": round(float(s[0]), 3), "max": round(float(s[-1]), 3),
    }


def get_ram_gib() -> dict[str, float]:
    if os.name == "nt":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MEMORYSTATUSEX(dwLength=ctypes.sizeof(MEMORYSTATUSEX))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        gib = float(1024 ** 3)
        return {"total_gib": round(m.ullTotalPhys / gib, 3), "free_gib": round(m.ullAvailPhys / gib, 3)}
    return {"total_gib": 0.0, "free_gib": 0.0}


def get_cpu_info() -> dict[str, str | int]:
    if os.name == "nt":
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command",
                 "$p = Get-CimInstance Win32_Processor | Select-Object -First 1; "
                 "\"$($p.Name)|$($p.NumberOfCores)|$($p.NumberOfLogicalProcessors)\""],
                text=True, timeout=10,
            ).strip().split("|")
            if len(out) == 3:
                return {"model": out[0].strip(), "physical_cores": int(out[1]), "logical_cores": int(out[2])}
        except Exception:
            pass
    return {"model": platform.processor(), "physical_cores": 0, "logical_cores": os.cpu_count() or 0}


def http_json(method: str, path: str, payload: dict | None = None, timeout: float = 180.0) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(OLLAMA_URL + path, data=data,
                                 headers={"Content-Type": "application/json"} if data else {}, method=method)
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def ensure_ollama_server() -> tuple[subprocess.Popen | None, str]:
    try:
        return None, str(http_json("GET", "/api/version", timeout=3.0).get("version", "unknown"))
    except Exception:
        exe = shutil.which("ollama") or os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe")
        env = {**os.environ, "OLLAMA_MAX_LOADED_MODELS": "2"}
        proc = subprocess.Popen([exe, "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(30):
            time.sleep(0.5)
            try:
                return proc, str(http_json("GET", "/api/version", timeout=2.0).get("version", "unknown"))
            except Exception:
                continue
        proc.terminate()
        raise RuntimeError("Failed to start headless ollama serve on 127.0.0.1:11434")


def summarize_ps(ps_doc: dict) -> list[dict]:
    now = datetime.datetime.now(datetime.timezone.utc)
    out = []
    for m in ps_doc.get("models", []):
        exp = str(m.get("expires_at") or "")
        rem_s = None
        if exp:
            try:
                rem_s = round((datetime.datetime.fromisoformat(exp.replace("Z", "+00:00")) - now).total_seconds(), 1)
            except ValueError:
                pass
        out.append({"name": m.get("name"), "size_bytes": m.get("size"), "size_vram": m.get("size_vram"),
                    "context_length": m.get("context_length"), "expires_at": exp, "keep_alive_remaining_s": rem_s})
    return out


def sanitize_cmd(raw: str) -> str:
    for env_k, tag in (("TEMP", "<TEMP>"), ("LOCALAPPDATA", "<LOCALAPPDATA>"), ("USERPROFILE", "<USERPROFILE>")):
        val = os.environ.get(env_k)
        if val:
            raw = raw.replace(val, tag).replace(val.replace("\\", "/"), tag)
    return raw


def load_vault_copy_corpus(vault_copy: pathlib.Path) -> tuple[dict, list[str], list[str]]:
    md_files = sorted((p for p in vault_copy.rglob("*.md") if p.is_file()),
                      key=lambda p: p.relative_to(vault_copy).as_posix())
    manifest = hashlib.sha256()
    for p in md_files:
        rel = p.relative_to(vault_copy).as_posix()
        lf_sha = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        manifest.update(f"{rel}:{lf_sha}\n".encode("utf-8"))
    notes_f = sorted((vault_copy / "notes").glob("*.md")) if (vault_copy / "notes").is_dir() else []
    atoms_f = sorted((vault_copy / "2-atoms").glob("*.md")) if (vault_copy / "2-atoms").is_dir() else []
    pool = sorted([*notes_f, *atoms_f],
                  key=lambda p: hashlib.sha256(p.relative_to(vault_copy).as_posix().encode("utf-8")).hexdigest())
    embed_texts = [p.read_text(encoding="utf-8", errors="replace") for p in pool[:100]]
    while len(embed_texts) < 100 and embed_texts:
        embed_texts.append(embed_texts[len(embed_texts) % len(pool)])
    atom_texts = [p.read_text(encoding="utf-8", errors="replace") for p in atoms_f[:50]]
    return ({
        "vault_copy_lf_sha256": manifest.hexdigest(), "total_md_files": len(md_files),
        "notes_md_files": len(notes_f), "atoms_md_files": len(atoms_f),
        "embed_sample_count": len(embed_texts), "embed_char_len": stats_summary([float(len(t)) for t in embed_texts]),
    }, embed_texts, atom_texts)


def run_bench_suite(embed_texts: list[str], atom_texts: list[str], lex_idx: str, atoms_dir: str,
                    note_paths: object, onnx_enc: object, inter_enc: object, cross_mod: object) -> dict:
    from scripts.lexical_store import search_lexical_index
    from scripts.notes_store import search_notes
    embed_ms, lex_ms, notes_ms, onnx_ms, inter_ms = [], [], [], [], []
    for txt in embed_texts:
        t0 = time.perf_counter()
        http_json("POST", "/api/embed", {"model": EMBED_MODEL, "input": txt, "truncate": True})
        embed_ms.append((time.perf_counter() - t0) * 1000.0)
    for q in QUERIES_30:
        t0 = time.perf_counter()
        search_lexical_index(q, lex_idx, n_results=10, atoms_dir=atoms_dir)
        lex_ms.append((time.perf_counter() - t0) * 1000.0)
        t1 = time.perf_counter()
        search_notes(q, limit=10, paths=note_paths)
        notes_ms.append((time.perf_counter() - t1) * 1000.0)
    if onnx_enc is not None and atom_texts[:12]:
        cross_mod._ONNX_PAIR_SCORE_MEMO.clear()
        for q in QUERIES_30:
            t0 = time.perf_counter()
            onnx_enc.score_pairs(q, atom_texts[:12])
            onnx_ms.append((time.perf_counter() - t0) * 1000.0)
    if atom_texts:
        cross_mod._DOC_INTERACTION_CACHE.clear()
        for q in QUERIES_30:
            t0 = time.perf_counter()
            inter_enc.score_pairs(q, atom_texts)
            inter_ms.append((time.perf_counter() - t0) * 1000.0)
    return {
        "nomic_embed_100_ms": stats_summary(embed_ms), "bm25_atoms_fts5_30_ms": stats_summary(lex_ms),
        "bm25_notes_fts5_30_ms": stats_summary(notes_ms),
        "onnx_cross_encoder_12docs_30_ms": stats_summary(onnx_ms) if onnx_ms else "NOT_INSTALLED",
        "interaction_cross_encoder_50docs_30_ms": stats_summary(inter_ms),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Second Brain laptop measurement baseline (Step 3)")
    ap.add_argument("--vault-copy", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    vault_copy = pathlib.Path(args.vault_copy).resolve()
    if not vault_copy.is_dir() or vault_copy.is_relative_to(REPO_ROOT):
        sys.exit(f"Refusing invalid or in-repo --vault-copy (R2): {vault_copy}")
    os.environ["BRAIN_VAULT_DIR"] = str(vault_copy)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    import scripts.config as sb_cfg, scripts.cross_encoder as cross_mod
    from scripts.hardware_profile import detect_hardware_profile, recommended_ollama_runtime_options
    from scripts.lexical_store import rebuild_lexical_index
    from scripts.notes_store import NotePaths, rebuild_notes_index
    from scripts.ollama_endpoint import ollama_keep_alive

    persisted = sb_cfg.read_persisted_vault_dir()
    if persisted and pathlib.Path(persisted).resolve() == vault_copy:
        sys.exit("Refusing to run on persisted live vault path (R2)")

    tz_nz = ZoneInfo("Pacific/Auckland")
    t_start = datetime.datetime.now(tz_nz).isoformat(timespec="seconds")
    git_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    git_dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=REPO_ROOT, text=True).strip())
    spawned_proc, ollama_ver = ensure_ollama_server()
    try:
        for m, k in ((GEN_MODEL, "prompt"), (EMBED_MODEL, "input")):
            try:
                http_json("POST", "/api/generate" if m == GEN_MODEL else "/api/embed", {"model": m, k: "", "keep_alive": 0})
            except Exception:
                pass
        time.sleep(1.0)
        ram_idle_unloaded, ps_unloaded = get_ram_gib(), http_json("GET", "/api/ps")

        cold = http_json("POST", "/api/generate", {"model": GEN_MODEL, "prompt": "List integers 1 to 20.",
                                                   "stream": False, "options": {"temperature": 0, "num_predict": 48}})
        cold_load_ms = round(cold.get("load_duration", 0) / 1e6, 3)
        cold_tok_s = round(cold.get("eval_count", 0) / max(cold.get("eval_duration", 1) / 1e9, 1e-9), 3)
        warm_tok_s, warm_load_ms = [], []
        for i in range(1, 6):
            r = http_json("POST", "/api/generate", {
                "model": GEN_MODEL, "prompt": f"Count upward by {i} from {i * 10} for twenty terms.",
                "stream": False, "options": {"temperature": 0, "num_predict": 48},
            })
            warm_tok_s.append(round(r.get("eval_count", 0) / max(r.get("eval_duration", 1) / 1e9, 1e-9), 3))
            warm_load_ms.append(round(r.get("load_duration", 0) / 1e6, 3))
        ps_after_hermes = http_json("GET", "/api/ps")

        http_json("POST", "/api/embed", {"model": EMBED_MODEL, "input": "warmup", "truncate": True})
        ps_both, ram_both = http_json("GET", "/api/ps"), get_ram_gib()
        alt_load_ms = []
        for step in range(2):
            rg = http_json("POST", "/api/generate", {"model": GEN_MODEL, "prompt": f"Say {step + 1}.",
                                                     "stream": False, "options": {"temperature": 0, "num_predict": 8}})
            re_r = http_json("POST", "/api/embed", {"model": EMBED_MODEL, "input": f"ping {step}", "truncate": True})
            alt_load_ms += [round(rg.get("load_duration", 0) / 1e6, 3), round(re_r.get("load_duration", 0) / 1e6, 3)]
        ps_after_alt = http_json("GET", "/api/ps")
        loaded_names = [str(m.get("name", "")) for m in ps_after_alt.get("models", [])]
        co_resident = (any(GEN_MODEL in n for n in loaded_names) and any(EMBED_MODEL in n for n in loaded_names)
                       and max(alt_load_ms, default=9999.0) < 500.0)

        corpus_meta, embed_texts, atom_texts = load_vault_copy_corpus(vault_copy)
        vp = sb_cfg.vault_paths_for(str(vault_copy))
        t_idx = time.perf_counter()
        rebuild_lexical_index(vp["atoms_dir"], vp["lexical_index_path"])
        npaths = NotePaths(brain_dir=str(vault_copy), notes_dir=vp["notes_dir"], index_path=vp["notes_index_path"],
                           snapshots_dir=vp["note_snapshots_dir"], atoms_dir=vp["atoms_dir"], inbox_dir=vp["inbox_dir"])
        rebuild_notes_index(paths=npaths)
        fts_rebuild_ms = round((time.perf_counter() - t_idx) * 1000.0, 3)

        onnx_enc, inter_enc = cross_mod.get_onnx_cross_encoder(), cross_mod._DEFAULT_INTERACTION_ENCODER
        if onnx_enc is not None and atom_texts:
            onnx_enc.score_pairs("warmup", atom_texts[:2])
        idle_metrics = run_bench_suite(embed_texts, atom_texts, vp["lexical_index_path"], vp["atoms_dir"],
                                       npaths, onnx_enc, inter_enc, cross_mod)

        stop_ev, started_ev = threading.Event(), threading.Event()
        bg_stats = {"tokens": 0, "chunks": 0, "errors": 0, "wall_s": 0.0}

        def bg_gen() -> None:
            t0, idx = time.perf_counter(), 0
            while not stop_ev.is_set():
                idx += 1
                req = urllib.request.Request(
                    OLLAMA_URL + "/api/generate", headers={"Content-Type": "application/json"}, method="POST",
                    data=json.dumps({"model": GEN_MODEL, "prompt": f"Explain long division step by step #{idx}.",
                                     "stream": True, "options": {"temperature": 0, "num_predict": 256}}).encode("utf-8"),
                )
                try:
                    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=180) as resp:
                        for raw_line in resp:
                            if stop_ev.is_set():
                                break
                            if json.loads(raw_line.decode("utf-8")).get("response"):
                                bg_stats["tokens"] += 1
                                started_ev.set()
                            bg_stats["chunks"] += 1
                except Exception:
                    bg_stats["errors"] += 1
            bg_stats["wall_s"] = round(time.perf_counter() - t0, 3)

        th = threading.Thread(target=bg_gen, daemon=True)
        th.start()
        started_ev.wait(timeout=30.0)
        ram_gen, ps_gen = get_ram_gib(), http_json("GET", "/api/ps")
        load_metrics = run_bench_suite(embed_texts, atom_texts, vp["lexical_index_path"], vp["atoms_dir"],
                                       npaths, onnx_enc, inter_enc, cross_mod)
        stop_ev.set()
        th.join(timeout=15.0)

        hw = detect_hardware_profile()
        report = {
            "timestamps": {"start_nz": t_start, "end_nz": datetime.datetime.now(tz_nz).isoformat(timespec="seconds")},
            "invocation": {"command": sanitize_cmd(" ".join(sys.argv)), "git_sha": git_sha, "git_dirty": git_dirty},
            "machine": {
                "os": platform.platform(), "python_version": sys.version.split()[0], "cpu": get_cpu_info(),
                "ollama_version": ollama_ver, "spawned_headless_ollama_serve": spawned_proc is not None,
                "ram_idle_unloaded_gib": ram_idle_unloaded, "ram_idle_both_models_loaded_gib": ram_both,
                "ram_while_generating_gib": ram_gen,
            },
            "ollama_config_and_ps": {
                "second_brain_recommended_options": recommended_ollama_runtime_options(hw),
                "second_brain_keep_alive_default": ollama_keep_alive(),
                "second_brain_tier": hw.tier_id,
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
                "warm_5_runs_tokens_per_sec_raw": warm_tok_s, "warm_5_runs_tokens_per_sec": stats_summary(warm_tok_s),
                "warm_5_runs_load_ms_raw": warm_load_ms, "warm_5_runs_load_ms": stats_summary(warm_load_ms),
            },
            "vault_copy_dataset": {**corpus_meta, "fts5_index_rebuild_ms": fts_rebuild_ms},
            "idle_benchmarks": idle_metrics,
            "while_generating_benchmarks": {"background_hermes3_activity": bg_stats, **load_metrics},
        }
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print(f"Wrote {out_path} (sha={git_sha}, dirty={git_dirty}, co_resident={co_resident})")
    finally:
        if spawned_proc is not None:
            spawned_proc.terminate()


if __name__ == "__main__":
    main()
