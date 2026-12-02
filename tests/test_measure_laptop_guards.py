"""Guards for tools/measure_laptop.py. No Ollama and no live vault required."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("measure_laptop", ROOT / "tools" / "measure_laptop.py")
ml = importlib.util.module_from_spec(_SPEC)
sys.modules["measure_laptop"] = ml
_SPEC.loader.exec_module(ml)

_ALLOWED = {("ollama", "--version"), ("ollama", "ps"), ("ollama", "list")}


def _vault(tmp_path: Path, name: str = "copy") -> Path:
    vault = tmp_path / name
    (vault / "notes").mkdir(parents=True)
    (vault / "2-atoms").mkdir()
    (vault / "notes" / "n.md").write_text("modular sqlite search note\n", encoding="utf-8")
    (vault / "2-atoms" / "a.md").write_text("atom about lexical retrieval\n", encoding="utf-8")
    (vault / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
    return vault


def _isolate(monkeypatch, tmp_path: Path) -> Path:
    sec = tmp_path / "security-state"
    sec.mkdir()
    monkeypatch.setenv("BRAIN_SECURITY_STATE_DIR", str(sec))
    monkeypatch.delenv("BRAIN_VAULT_DIR", raising=False)
    return sec


def _patch_subprocess(monkeypatch) -> list[tuple]:
    calls: list[tuple] = []

    def check_output(args, **kwargs):
        tup = tuple(args)
        calls.append(tup)
        if tup not in _ALLOWED:
            raise AssertionError(f"disallowed subprocess: {tup}")
        return "ok\n"

    def boom(*args, **kwargs):
        raise AssertionError(f"disallowed subprocess call: {args}")

    monkeypatch.setattr(subprocess, "check_output", check_output)
    monkeypatch.setattr(subprocess, "run", boom)
    monkeypatch.setattr(subprocess, "Popen", boom)
    monkeypatch.setattr(subprocess, "call", boom)
    monkeypatch.setattr(subprocess, "check_call", boom)
    return calls


def _patch_http(monkeypatch):
    calls: list[tuple] = []

    def http_json(method, path, payload=None, timeout=180.0):
        calls.append((method, path, payload))
        if path == "/api/tags":
            return {"models": [{"name": "hermes3:3b"}, {"name": "nomic-embed-text:latest"}]}
        if path == "/api/ps":
            return {"models": [
                {"name": "hermes3:3b", "size": 1, "size_vram": 0, "context_length": 8192, "expires_at": "2099-01-01T00:00:00Z"},
                {"name": "nomic-embed-text", "size": 1, "size_vram": 0, "context_length": 2048, "expires_at": "2099-01-01T00:00:00Z"},
            ]}
        if path == "/api/generate":
            return {"load_duration": 2_000_000, "eval_count": 4, "eval_duration": 500_000_000}
        if path == "/api/embed":
            return {"embeddings": [[0.0, 0.1]]}
        raise AssertionError(f"unexpected HTTP {method} {path}")

    def http_stream_lines(path, payload, timeout=180.0):
        calls.append(("STREAM", path, payload))
        yield b'{"response":"x"}\n'

    monkeypatch.setattr(ml, "http_json", http_json)
    monkeypatch.setattr(ml, "http_stream_lines", http_stream_lines)
    monkeypatch.setattr(ml.time, "sleep", lambda _s: None)
    return calls


def _run(monkeypatch, tmp_path: Path) -> tuple[dict, list, list]:
    _isolate(monkeypatch, tmp_path)
    subs = _patch_subprocess(monkeypatch)
    http = _patch_http(monkeypatch)
    out = ml.main(["--vault-copy", str(_vault(tmp_path))])
    try:
        report = json.loads(out.read_text(encoding="utf-8"))
    finally:
        out.unlink(missing_ok=True)
    return report, subs, http


def test_output_path_is_under_measurements(monkeypatch, tmp_path):
    when = __import__("datetime").datetime(2026, 12, 2, 22, 15, 1)
    out = ml.measurement_output_path(when)
    assert out.parent.resolve() == ml.MEASUREMENTS_DIR.resolve()
    assert _inside(out, ml.MEASUREMENTS_DIR)
    assert out.name.startswith("laptop-2026-12-02T221501")
    vault = _vault(tmp_path)
    with pytest.raises(SystemExit):
        ml.main(["--vault-copy", str(vault), "--out", str(tmp_path / "escape.txt")])


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def test_missing_model_refuses_before_generate_or_embed(monkeypatch, tmp_path):
    _isolate(monkeypatch, tmp_path)
    _patch_subprocess(monkeypatch)
    calls: list[tuple] = []

    def http_json(method, path, payload=None, timeout=180.0):
        calls.append((method, path))
        if path == "/api/tags":
            return {"models": [{"name": "llama3.2:3b"}]}
        raise AssertionError(f"HTTP after a missing model: {method} {path}")

    monkeypatch.setattr(ml, "http_json", http_json)
    with pytest.raises(RuntimeError, match="pull"):
        ml._check_http_path("/api/pull")
    with pytest.raises(SystemExit) as exc:
        ml.main(["--vault-copy", str(_vault(tmp_path))])
    assert exc.value.code not in (0, None)
    assert "hermes3:3b" in str(exc.value)
    assert calls == [("GET", "/api/tags")]


def test_subprocess_only_allowed_ollama_commands(monkeypatch, tmp_path):
    _report, subs, _http = _run(monkeypatch, tmp_path)
    assert subs
    assert set(subs) <= _ALLOWED
    assert ("ollama", "--version") in subs
    assert ("ollama", "ps") in subs
    assert ("ollama", "list") in subs


def test_vault_copy_refuses_without_marker(monkeypatch, tmp_path):
    _isolate(monkeypatch, tmp_path)
    vault = _vault(tmp_path)
    (vault / ".sb-vault-copy").unlink()
    with pytest.raises(SystemExit) as exc:
        ml.main(["--vault-copy", str(vault)])
    assert "marker" in str(exc.value)


def test_vault_copy_refuses_in_repo_paths(monkeypatch, tmp_path):
    _isolate(monkeypatch, tmp_path)
    with pytest.raises(SystemExit) as exc:
        ml.main(["--vault-copy", str(ROOT / "buildlog")])
    assert "in-repo" in str(exc.value)


def test_vault_copy_refuses_symlink_to_live_vault(monkeypatch, tmp_path):
    sec = _isolate(monkeypatch, tmp_path)
    live = _vault(tmp_path, "live-vault")
    (sec / "vault-path.txt").write_text(str(live.resolve()) + "\n", encoding="utf-8")
    link = tmp_path / "link-to-live"
    link.symlink_to(live, target_is_directory=True)
    called = []
    monkeypatch.setattr(ml, "http_json", lambda *a, **k: called.append(a) or (_ for _ in ()).throw(AssertionError("http")))
    with pytest.raises(SystemExit) as exc:
        ml.main(["--vault-copy", str(link)])
    assert "live vault" in str(exc.value)
    assert called == []


def test_raw_arrays_have_at_least_20_trials(monkeypatch, tmp_path):
    report, _subs, http = _run(monkeypatch, tmp_path)
    assert ml.N_TRIALS >= 20
    idle = report["idle_benchmarks"]
    loaded = report["while_generating_benchmarks"]
    for block in (idle, loaded):
        for key in ("nomic_embed_ms", "bm25_atoms_fts5_ms", "bm25_notes_fts5_ms", "interaction_cross_encoder_ms"):
            assert len(block[key]["raw_ms"]) >= 20
    assert len(report["hermes3_3b"]["warm_load_ms_raw"]) >= 20
    assert "keep_alive_remaining_s" not in json.dumps(report)
    generates = [payload for method, path, payload in http if path == "/api/generate" and method == "POST"]
    assert generates
    measured = [p for p in generates if p.get("keep_alive") != 0]
    assert measured
    assert all(p.get("keep_alive") and "num_ctx" in p.get("options", {}) for p in measured)
    assert all(path != "/api/pull" for _m, path, _p in http)
