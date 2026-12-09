# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Generated family for the unified mmap store. Temp directories only."""

from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.unified_memory import (  # noqa: E402
    ENV_NAME,
    UnifiedMemoryError,
    open_unified_memory,
    selected_backend,
)


DIM = 16
SEED = 20261209


def _fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def generated_family(seed: int = SEED, dim: int = DIM) -> tuple[list[dict], str]:
    rng = random.Random(seed)
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    rows = []
    for index in range(dim):
        vector = [0.0] * dim
        vector[index] = 1.0
        token = "".join(rng.choice(alphabet) for _ in range(12))
        rows.append({"id": f"n{index:02d}", "text": token + "-\u0101", "vector": vector})
    digest = hashlib.sha256(
        json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return rows, digest


def _near(vector: list[float], index: int) -> list[float]:
    near = [0.0] * len(vector)
    near[index] = 0.95
    near[(index + 1) % len(vector)] = 0.05
    return near


def _exercise(store, rows: list[dict]) -> str:
    lines = []
    for row in rows:
        index = int(row["id"][1:])
        got = store.get(row["id"])
        if got is None or got["text"] != row["text"] or got["label"] != "supported" or "verified" in got:
            _fail(f"get failed for {row['id']}")
        if got["text"].encode("utf-8") != row["text"].encode("utf-8"):
            _fail(f"text bytes differ for {row['id']}")
        lines.append("get\t" + row["id"] + "\t" + got["text"])
        hits = store.query(row["vector"], k=1)
        if len(hits) != 1 or hits[0]["id"] != row["id"] or hits[0]["text"] != row["text"] or hits[0]["label"] != "supported":
            _fail(f"self query failed for {row['id']}: {hits}")
        lines.append("self\t" + row["id"] + "\t" + hits[0]["id"])
        near_hits = store.query(_near(row["vector"], index), k=1)
        if len(near_hits) != 1 or near_hits[0]["id"] != row["id"]:
            _fail(f"near query fired the wrong note for {row['id']}: {near_hits}")
        lines.append("near\t" + row["id"] + "\t" + near_hits[0]["id"])
        if store.query([-value for value in row["vector"]], k=3):
            _fail(f"reversed vector fired for {row['id']}")
        lines.append("rev\t" + row["id"] + "\tnone")
    if store.query([1.0] * len(rows[0]["vector"]), k=3):
        _fail("flat vector fired a note")
    lines.append("flat\tnone")
    original = rows[0]
    copy_id = original["id"] + "-copy"
    store.upsert(copy_id, original["text"] + " other", list(original["vector"]))
    if store.record_count != len(rows) + 1:
        _fail("same vector dropped a note")
    both = store.query(original["vector"], k=5)
    found = {hit["id"]: hit["text"] for hit in both}
    if found.get(original["id"]) != original["text"] or found.get(copy_id) != original["text"] + " other":
        _fail(f"duplicate vector did not keep both notes: {both}")
    lines.append("dup\t" + original["id"] + "\t" + copy_id)
    return "\n".join(lines)


def _run_pair(rows: list[dict]) -> None:
    saved = os.environ.get(ENV_NAME)
    try:
        with tempfile.TemporaryDirectory(prefix="sb-um-") as temp:
            os.environ.pop(ENV_NAME, None)
            with open_unified_memory(temp) as mmap_store:
                if mmap_store.backend != "mmap" or not mmap_store.mapped or mmap_store.ram_index:
                    _fail("default path was not mmap")
                for row in rows:
                    mmap_store.upsert(row["id"], row["text"], row["vector"])
                if bytes(mmap_store.memory_map()[:4]) != b"SBUM":
                    _fail("mapped file magic mismatch")
                sample = rows[0]["text"].encode("utf-8")
                if mmap_store.memory_map().find(sample) < 0:
                    _fail("stored text was not in the map")
                mmap_summary = _exercise(mmap_store, rows)
            os.environ[ENV_NAME] = "server"
            with open_unified_memory(temp) as server_store:
                if server_store.backend != "server" or server_store.mapped or not server_store.ram_index:
                    _fail("server path did not keep a RAM index")
                if server_store.bucket_count != DIM:
                    _fail(f"server bucket count {server_store.bucket_count}")
                server_summary = _exercise(server_store, rows)
            if mmap_summary != server_summary:
                _fail("mmap and server hit lists differ")
        with tempfile.TemporaryDirectory(prefix="sb-um-") as temp:
            os.environ[ENV_NAME] = "server"
            with open_unified_memory(temp) as server_store:
                for row in rows:
                    server_store.upsert(row["id"], row["text"], row["vector"])
                written = _exercise(server_store, rows)
            os.environ.pop(ENV_NAME, None)
            with open_unified_memory(temp) as mmap_store:
                if not mmap_store.mapped or mmap_store.ram_index:
                    _fail("reopen as mmap did not map the file")
                if _exercise(mmap_store, rows) != written:
                    _fail("server file reopened as mmap did not match")
    finally:
        if saved is None:
            os.environ.pop(ENV_NAME, None)
        else:
            os.environ[ENV_NAME] = saved


def _run_guards() -> None:
    saved = os.environ.get(ENV_NAME)
    try:
        os.environ.pop(ENV_NAME, None)
        if selected_backend(None) != "mmap":
            _fail("unset setting was not mmap")
        os.environ[ENV_NAME] = "nope"
        try:
            selected_backend(None)
        except UnifiedMemoryError:
            pass
        else:
            _fail("unknown setting was accepted")
        with tempfile.TemporaryDirectory(prefix="sb-um-") as temp:
            os.environ.pop(ENV_NAME, None)
            with open_unified_memory(temp) as store:
                store.upsert("a", "alpha", [1.0, 0.0], {"verified": True, "source": "span"})
                got = store.get("a")
                if got is None or got["text"] != "alpha" or got["label"] != "supported":
                    _fail("verified strip changed the text")
                if got["metadata"] != {"source": "span"} or "verified" in got:
                    _fail("verified flag was stored")
                if store.memory_map().find(b"verified") >= 0:
                    _fail("verified flag was written into the file")
                store.upsert("a", "beta", [1.0, 0.0])
                replaced = store.get("a")
                if store.record_count != 1 or replaced is None or replaced["text"] != "beta":
                    _fail("upsert did not replace the same id")
                try:
                    store.upsert("b", "gamma", [1.0, 0.0, 0.0])
                except UnifiedMemoryError:
                    pass
                else:
                    _fail("dim mismatch was accepted")
                if store.query([0.0, 0.0], k=2):
                    _fail("zero vector fired a note")
    finally:
        if saved is None:
            os.environ.pop(ENV_NAME, None)
        else:
            os.environ[ENV_NAME] = saved


def _ban_network() -> None:
    import socket

    def boom(*_args, **_kwargs):
        _fail("unified memory opened a socket")

    socket.socket = boom  # type: ignore[misc]
    socket.create_connection = boom  # type: ignore[assignment]
    source = Path(open_unified_memory.__code__.co_filename).read_text(encoding="utf-8")
    for banned in ("ollama", "openai", "requests", "chromadb", "urllib", "http.client"):
        if banned in source:
            _fail(f"store source mentions {banned}")


def main() -> int:
    _ban_network()
    rows, digest = generated_family()
    _run_guards()
    _run_pair(rows)
    print(
        f"UNIFIED_MEMORY_OK family={len(rows)} dataset_sha256={digest} "
        f"default=mmap server_buckets={DIM} byte_match={len(rows)} abstain_reversed={len(rows)} "
        "abstain_flat=1 dup_kept=2 paths_equal=1"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
