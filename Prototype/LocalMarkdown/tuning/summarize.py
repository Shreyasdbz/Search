"""Aggregate matched app trials, preserving the fresh-process as the experimental unit."""
import gzip
import json
import statistics
import sys
from pathlib import Path

root = Path(sys.argv[1])
if root.is_file():
    data = json.loads(gzip.decompress(root.read_bytes()))
else:
    data = {p.parent.name + "/" + p.stem: json.loads(p.read_text())
            for pattern in ("trials/*.json", "snapshot-trials/*.json", "draft-trials/*.json", "cost/*.json",
                            "draft-cost/*.json", "burst/*.json", "draft-burst/*.json") for p in root.glob(pattern)}
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_bytes(gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0))
med = statistics.median
for series in ("trials", "snapshot-trials", "draft-trials"):
    if not any(k.startswith(series + "/") for k in data):
        continue
    by_variant = {v: [data[f"{series}/{v}-{i}"] for i in range(6)] for v in ("before", "after")}
    assert len({r["binary"] for d in by_variant.values() for r in d}) == 2
    print("\n" + series + " — all times in milliseconds. Input/live: median of three edits in each process, then median across six.")
    print("| Fixture | Open before / after | Input before / after | Live before / after | Paired live Δ (range) |")
    print("|---|---:|---:|---:|---:|")
    for name in ("short", "readme", "images", "unicode-crlf", "prose", "swift-code", "large-log", "line-limit"):
        rows = [[r["samples"][name] for r in by_variant[v]] for v in ("before", "after")]
        assert len({r["sha256"] for variant in rows for r in variant}) == 1
        assert all(r["observed"] == rows[0][0]["observed"] for variant in rows for r in variant)
        cols = []
        for k in ("readyMs", "inputMs", "liveMs"):
            if name == "line-limit" and k == "liveMs":
                cols.extend(["—", "—"])
                continue
            samples = [[(r[k] if k == "readyMs" else med(e[k] for e in r["edits"])) for r in variant] for variant in rows]
            cols.append(" / ".join(f"{med(x):.1f}" for x in samples))
            if k == "liveMs":
                diffs = [b - a for a, b in zip(*samples)]
                cols.append(f"{med(diffs):+.1f} ({min(diffs):+.1f} to {max(diffs):+.1f})")
        print("| " + name + " | " + " | ".join(cols) + " |")
for series in ("cost", "draft-cost"):
    if not any(k.startswith(series + "/") for k in data):
        continue
    print("\n" + series + ": five edits to the large log, including DOM verification and a 750 ms settle, three processes per version:")
    for v in ("before", "after"):
        rows = [data[f"{series}/{v}-{i}"] for i in range(3)]
        print(v, {k: round(med(r[k] for r in rows), 1) for k in ("fiveEditsCpuMs", "splitBaselineMiB", "peakExtraMiB", "elapsedMs")})
for series in ("burst", "draft-burst"):
    if not any(k.startswith(series + "/") for k in data):
        continue
    print("\n" + series + ": twelve back-to-back insertions in the near-limit multilingual file, three processes per version:")
    for v in ("before", "after"):
        rows = [data[f"{series}/{v}-{i}"] for i in range(3)]
        print(v, "insertion median / max:", round(med(med(r["insertsMs"]) for r in rows), 1),
              "/", round(max(max(r["insertsMs"]) for r in rows), 1),
              "ms; last insert to verified DOM:", round(med(r["lastToVerifiedDOMMs"] for r in rows), 1), "ms")
