"""Independent G1/G2/G5 check for the knowledge-pack importer (card H-20261203-knowledge-pack-pilot).

Usage: python tools/knowledge_pack_check.py <vault> knowledge-packs/sources.json <N|full> <cache-dir>
Re-reads each source (cache or fresh stream) and compares text[char_start:char_end] with every chunk body on disk.
"""
import json, sys, gzip, time, urllib.request, collections


def fetch(url):
    for i in range(5):
        try:
            return urllib.request.urlopen(url, timeout=60)
        except OSError:
            if i == 4:
                raise
            time.sleep(2 * (i + 1))


from pathlib import Path
vault, manifest = Path(sys.argv[1]), json.load(open(sys.argv[2]))
sample = int(sys.argv[3]) if sys.argv[3] != "full" else None
cache = Path(sys.argv[4])
chunks = collections.defaultdict(list); bad_meta = 0; total = 0; status = collections.Counter()
for f in (vault / "sources" / "knowledge-packs").rglob("*.md"):
    raw = f.read_text(encoding="utf-8"); head, body = raw.split("\n---\n\n", 1); body = body[:-1]
    meta = {l.split(": ", 1)[0]: json.loads(l.split(": ", 1)[1]) for l in head.splitlines()[1:]}
    total += 1; status[(meta["review_status"], meta["trust"])] += 1
    if not all(meta.get(k) for k in ("license", "url", "dataset", "revision", "file", "doc_id")): bad_meta += 1
    chunks[(meta["dataset"], meta["file"], meta["doc_id"])].append((meta["char_start"], meta["char_end"], body))
want = set(k[:2] for k in chunks)
ok = bad = 0; per_pack = collections.Counter()
for s in manifest["sources"]:
    for e in s["files"]:
        if (s["dataset"], e["path"]) not in want: continue
        local = cache / s["dataset"].replace("/", "__") / s["revision"] / e["path"]
        if s["format"] == "jsonl.gz":
            fh = gzip.open(local) if local.exists() else gzip.GzipFile(fileobj=fetch(
                f"https://huggingface.co/datasets/{s['dataset']}/resolve/{s['revision']}/{e['path']}"))
            recs = (json.loads(l) for l in fh)
        else:
            import pyarrow.parquet as pq
            recs = (r for b in pq.ParquetFile(str(local)).iter_batches(256, columns=["id", "text"]) for r in b.to_pylist())
        for n, r in enumerate(recs, 1):
            for a, b_, body in chunks.pop((s["dataset"], e["path"], str(r["id"])), []):
                if r["text"][a:b_] == body: ok += 1; per_pack[s["pack"]] += 1
                else: bad += 1
            if sample is not None and n >= sample: break
print(json.dumps({"chunks_on_disk": total, "g1_verbatim_ok": ok, "g1_mismatch": bad, "unmatched_chunks": sum(len(v) for v in chunks.values()),
                  "g2_missing_provenance": bad_meta, "g5_status": {f"{k[0]}/{k[1]}": v for k, v in status.items()}, "chunks_per_pack": dict(per_pack)}, sort_keys=True))
