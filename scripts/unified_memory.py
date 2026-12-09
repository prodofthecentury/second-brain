# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""One local note file for the laptop, with a bigger-machine switch.

Plain words
-----------
Your notes can sit in a single file on the SSD. The normal path maps that
file into RAM. The operating system pulls in the pages you actually read,
so there is no separate database program to install, no Docker, and no key.

That path is called mmap. It is the default. Leave BRAIN_MEMORY_BACKEND
unset, or set it to mmap.

A bigger machine can hold the vectors in RAM instead. Set:

    BRAIN_MEMORY_BACKEND=server

Then the same file is read into a RAM index and searched there. It still
does not start a server and it does not contact the network or an online
model. Set the variable back to mmap to return to the laptop path.

This file does not know where your real vault is. Pass a directory.
Everyday chroma/json recall is unchanged.
"""

from __future__ import annotations

import json
import math
import mmap
import os
import struct
import tempfile
from typing import Any


MAGIC = b"SBUM"
VERSION = 1
STORE_NAME = "unified-memory.sbum"
ENV_NAME = "BRAIN_MEMORY_BACKEND"
MIN_SCORE = 0.5
MAX_ID_BYTES = 128
HEADER = struct.Struct("<4sHHIIIIIII28x")
INDEX = struct.Struct("<B3xH2xIIII128s8x")
INDEX_STRIDE = INDEX.size


class UnifiedMemoryError(ValueError):
    """The store refused an input or found a broken file. Nothing was guessed."""


def selected_backend(explicit: str | None = None) -> str:
    """mmap unless the caller, or BRAIN_MEMORY_BACKEND, says server."""
    if explicit is None:
        raw = os.environ.get(ENV_NAME, "mmap")
    else:
        raw = explicit
    name = raw.strip().lower()
    if name in ("", "mmap"):
        return "mmap"
    if name == "server":
        return "server"
    raise UnifiedMemoryError("BRAIN_MEMORY_BACKEND must be mmap or server")


def _finite_vector(vector: Any, dim: int | None) -> list[float]:
    if isinstance(vector, (str, bytes)) or not isinstance(vector, (list, tuple)) or not vector:
        raise UnifiedMemoryError("vector must be a non-empty list of finite numbers")
    out: list[float] = []
    for item in vector:
        try:
            number = float(item)
        except (TypeError, ValueError) as exc:
            raise UnifiedMemoryError("vector must be a non-empty list of finite numbers") from exc
        if not math.isfinite(number):
            raise UnifiedMemoryError("vector must be a non-empty list of finite numbers")
        out.append(number)
    if dim is not None and len(out) != dim:
        raise UnifiedMemoryError("vector length does not match the store")
    if len(out) > 65535:
        raise UnifiedMemoryError("vector is too long for this store")
    return out


def _metadata_bytes(metadata: dict | None) -> bytes:
    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        raise UnifiedMemoryError("metadata must be a dict")
    # A caller cannot store a verified flag. Memory text is not a certificate.
    cleaned = {key: value for key, value in metadata.items() if key != "verified"}
    try:
        encoded = json.dumps(cleaned, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise UnifiedMemoryError("metadata must be JSON") from exc
    return encoded.encode("utf-8")


def _cosine(left: Any, right: Any) -> float:
    dot = left_sq = right_sq = 0.0
    for a, b in zip(left, right):
        dot += a * b
        left_sq += a * a
        right_sq += b * b
    if left_sq <= 0.0 or right_sq <= 0.0:
        return 0.0
    return dot / math.sqrt(left_sq * right_sq)


class UnifiedMemory:
    """One file of note bytes. mmap reads it in place. server copies vectors to RAM."""

    def __init__(self, path: str, backend: str):
        self.path = path
        self.backend = backend
        self._mm: mmap.mmap | None = None
        self._fd: int | None = None
        self._view: Any = b""
        self._ram: list[tuple[float, ...]] | None = None
        self._buckets: dict[int, list[int]] | None = None
        self._dim = 0
        self._count = 0
        self._index_off = HEADER.size
        self._vec_off = HEADER.size
        self._blob_off = HEADER.size
        self._blob_len = 0
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            self._write_records([], 0)
        else:
            self._open_view()

    def __enter__(self) -> UnifiedMemory:
        return self

    def __exit__(self, *_exc: object) -> bool:
        self.close()
        return False

    def close(self) -> None:
        self._close_view()

    @property
    def mapped(self) -> bool:
        return self._mm is not None

    @property
    def ram_index(self) -> bool:
        return self._ram is not None

    @property
    def bucket_count(self) -> int:
        return 0 if self._buckets is None else len(self._buckets)

    @property
    def record_count(self) -> int:
        return self._count

    def memory_map(self) -> mmap.mmap:
        if self._mm is None:
            raise UnifiedMemoryError("this path is not mapped")
        return self._mm

    def upsert(self, note_id: str, text: str, vector: Any, metadata: dict | None = None) -> None:
        id_bytes = self._id_bytes(note_id)
        if not isinstance(text, str):
            raise UnifiedMemoryError("text must be a string")
        text_bytes = text.encode("utf-8")
        meta_bytes = _metadata_bytes(metadata)
        vec = _finite_vector(vector, self._dim if self._dim else None)
        dim = self._dim or len(vec)
        packed = (id_bytes, text_bytes, meta_bytes, tuple(vec))
        rows = []
        replaced = False
        for row in self._read_records():
            if row[0] == id_bytes:
                rows.append(packed)
                replaced = True
            else:
                rows.append(row)
        if not replaced:
            rows.append(packed)
        self._write_records(rows, dim)

    def get(self, note_id: str) -> dict | None:
        target = self._id_bytes(note_id)
        for index in range(self._count):
            if self._row_id_bytes(index) == target:
                return self._hit(index, None)
        return None

    def query(self, vector: Any, k: int = 5) -> list[dict]:
        query_vec = _finite_vector(vector, self._dim if self._dim else None)
        if self._dim and len(query_vec) != self._dim:
            raise UnifiedMemoryError("vector length does not match the store")
        if k <= 0 or self._count == 0:
            return []
        scored: list[tuple[float, str, int]] = []
        for index in self._candidate_indexes(query_vec):
            stored = self._ram[index] if self._ram is not None else self._vector_at(index)
            score = _cosine(query_vec, stored)
            if score >= MIN_SCORE:
                scored.append((score, self._row_id(index), index))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [self._hit(index, score) for score, _note_id, index in scored[:k]]

    def _candidate_indexes(self, query_vec: list[float]) -> Any:
        if self._buckets is None:
            return range(self._count)
        order = sorted(range(self._dim), key=lambda axis: query_vec[axis], reverse=True)
        seen: list[int] = []
        for slot in order:
            seen.extend(self._buckets.get(slot, ()))
        if len(seen) != self._count:
            return range(self._count)
        return seen

    def _hit(self, index: int, score: float | None) -> dict:
        hit = {
            "id": self._row_id(index),
            "text": self._text_at(index),
            "label": "supported",
            "metadata": self._meta_at(index),
        }
        if score is not None:
            hit["score"] = score
        return hit

    def _id_bytes(self, note_id: str) -> bytes:
        if not isinstance(note_id, str) or note_id == "":
            raise UnifiedMemoryError("id required")
        encoded = note_id.encode("utf-8")
        if len(encoded) > MAX_ID_BYTES:
            raise UnifiedMemoryError("id is longer than 128 bytes")
        return encoded

    def _close_view(self) -> None:
        mapping, fd = self._mm, self._fd
        self._mm = None
        self._fd = None
        self._view = b""
        self._ram = None
        self._buckets = None
        if mapping is not None:
            mapping.close()
        if fd is not None:
            os.close(fd)

    def _open_view(self) -> None:
        if self.backend == "mmap":
            fd = os.open(self.path, os.O_RDWR)
            try:
                size = os.fstat(fd).st_size
                if size <= 0:
                    raise UnifiedMemoryError("store file is empty")
                mapping = mmap.mmap(fd, size, access=mmap.ACCESS_READ)
            except Exception:
                os.close(fd)
                raise
            self._fd = fd
            self._mm = mapping
            self._view = mapping
        else:
            with open(self.path, "rb") as handle:
                self._view = handle.read()
            self._mm = None
            self._fd = None
        self._parse_header()
        if self.backend == "server":
            self._build_ram_index()

    def _parse_header(self) -> None:
        view = self._view
        if len(view) < HEADER.size:
            raise UnifiedMemoryError("store file is too small")
        magic, version, dim, count, index_off, stride, vec_off, blob_off, blob_len, flags = HEADER.unpack_from(view, 0)
        if magic != MAGIC or version != VERSION or flags != 0:
            raise UnifiedMemoryError("store file is not a unified memory file")
        if stride != INDEX_STRIDE or index_off != HEADER.size:
            raise UnifiedMemoryError("store file layout is not the laptop layout")
        if dim < 0 or count < 0 or blob_len < 0:
            raise UnifiedMemoryError("store file counts are broken")
        if count > 0 and dim == 0:
            raise UnifiedMemoryError("store file is missing vector length")
        index_end = index_off + count * INDEX_STRIDE
        vec_end = vec_off + count * dim * 4
        blob_end = blob_off + blob_len
        if not (index_off <= vec_off <= blob_off <= blob_end == len(view) and index_end == vec_off and vec_end == blob_off):
            raise UnifiedMemoryError("store file offsets do not match its size")
        self._dim = dim
        self._count = count
        self._index_off = index_off
        self._vec_off = vec_off
        self._blob_off = blob_off
        self._blob_len = blob_len

    def _build_ram_index(self) -> None:
        buckets: dict[int, list[int]] = {}
        ram: list[tuple[float, ...]] = []
        for index in range(self._count):
            vector = self._vector_at(index)
            ram.append(vector)
            slot = max(range(self._dim), key=lambda axis: vector[axis])
            buckets.setdefault(slot, []).append(index)
        self._ram = ram
        self._buckets = buckets

    def _row(self, index: int) -> tuple[bytes, int, int, int, int]:
        start = self._index_off + index * INDEX_STRIDE
        state, id_len, text_len, meta_len, text_off, meta_off, id_raw = INDEX.unpack_from(self._view, start)
        if state != 1 or id_len > MAX_ID_BYTES:
            raise UnifiedMemoryError("store row is broken")
        if text_off + text_len > self._blob_len or meta_off + meta_len > self._blob_len:
            raise UnifiedMemoryError("store row points outside the file")
        return id_raw[:id_len], text_off, text_len, meta_off, meta_len

    def _row_id_bytes(self, index: int) -> bytes:
        return self._row(index)[0]

    def _row_id(self, index: int) -> str:
        return self._row_id_bytes(index).decode("utf-8")

    def _blob(self, offset: int, length: int) -> bytes:
        start = self._blob_off + offset
        return bytes(self._view[start:start + length])

    def _text_at(self, index: int) -> str:
        _id_raw, text_off, text_len, _meta_off, _meta_len = self._row(index)
        return self._blob(text_off, text_len).decode("utf-8")

    def _meta_at(self, index: int) -> dict:
        _id_raw, _text_off, _text_len, meta_off, meta_len = self._row(index)
        if meta_len == 0:
            return {}
        parsed = json.loads(self._blob(meta_off, meta_len).decode("utf-8"))
        if not isinstance(parsed, dict) or "verified" in parsed:
            raise UnifiedMemoryError("store metadata is broken")
        return parsed

    def _vector_at(self, index: int) -> tuple[float, ...]:
        start = self._vec_off + index * self._dim * 4
        return struct.unpack_from(f"<{self._dim}f", self._view, start)

    def _read_records(self) -> list[tuple[bytes, bytes, bytes, tuple[float, ...]]]:
        rows = []
        for index in range(self._count):
            id_raw, text_off, text_len, meta_off, meta_len = self._row(index)
            rows.append((
                id_raw,
                self._blob(text_off, text_len),
                self._blob(meta_off, meta_len),
                self._vector_at(index),
            ))
        return rows

    def _write_records(self, records: list[tuple[bytes, bytes, bytes, tuple[float, ...]]], dim: int) -> None:
        self._close_view()
        blob = bytearray()
        index_buf = bytearray()
        vectors = bytearray()
        for id_raw, text_b, meta_b, vec in records:
            text_off = len(blob)
            blob += text_b
            meta_off = len(blob)
            blob += meta_b
            id_field = id_raw + bytes(MAX_ID_BYTES - len(id_raw))
            index_buf += INDEX.pack(1, len(id_raw), len(text_b), len(meta_b), text_off, meta_off, id_field)
            if dim:
                vectors += struct.pack(f"<{dim}f", *vec)
        count = len(records)
        index_off = HEADER.size
        vec_off = index_off + len(index_buf)
        blob_off = vec_off + len(vectors)
        header = HEADER.pack(MAGIC, VERSION, dim, count, index_off, INDEX_STRIDE, vec_off, blob_off, len(blob), 0)
        raw = bytes(header) + bytes(index_buf) + bytes(vectors) + bytes(blob)
        parent = os.path.dirname(os.path.abspath(self.path)) or "."
        descriptor, tmp_path = tempfile.mkstemp(prefix=".um-", suffix=".tmp", dir=parent)
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, self.path)
        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
        self._open_view()


def open_unified_memory(directory: str, backend: str | None = None) -> UnifiedMemory:
    """Open directory/unified-memory.sbum. backend defaults from BRAIN_MEMORY_BACKEND."""
    if not isinstance(directory, str) or directory.strip() == "":
        raise UnifiedMemoryError("a directory is required")
    os.makedirs(directory, exist_ok=True)
    return UnifiedMemory(os.path.join(directory, STORE_NAME), selected_backend(backend))
