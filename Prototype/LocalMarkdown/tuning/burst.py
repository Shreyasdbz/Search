"""Stress the typing-path trade-off near the size limit with a real native editor."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "corpus"))
from measure import md, sv, await_sample, ms

parser = argparse.ArgumentParser()
parser.add_argument("app", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
sv.use(f"markdown-ui-burst-{os.getpid()}")
sv.APP = str(args.app.resolve())
sv.setup(**{"markdown.local": True})
folder = Path(sv.SUPPORT, "markdown-fixtures")
folder.mkdir(parents=True)
# Long and multilingual but under both limits. Vary line count separately in the corpus.
line = ("Station e\u0301 港. " * 12 + "\n").encode()
source = b"# Survey\n\n```text\n" + line * ((5_000_000 - 200) // len(line)) + b"```\n\nReady."
file = folder / "burst.md"
file.write_bytes(source)
try:
    sv.launch()
    md.bench("ui", sidebar=False, look="light")
    md.bench("resize", width=1180, height=760, steps=1)
    md.opened(file)
    await_sample(lambda s: s["file"] == file.name and s.get("dom", {}).get("tail", "").endswith("Ready."), "open")
    md.probe("editing", on=True)
    await_sample(lambda s: s["focused"] and s.get("dom", {}).get("tail", "").endswith("Ready."), "edit")
    values = []
    edits = [f"\n\nChange {i}." for i in range(12)]
    for text in edits:
        start = time.perf_counter()
        md.probe("append", text=text)
        values.append(ms(start))
    await_sample(lambda s: s.get("dom", {}).get("tail", "").endswith(edits[-1].strip()), "final render")
    last = ms(start)
    assert file.read_bytes() == source
    md.probe("save")
    assert file.read_bytes() == source + "".join(edits).encode()
    args.output.write_text(json.dumps({"binary": md.binary_sha256(), "sourceBytes": len(source), "lines": source.count(b"\n")+1,
                                      "insertsMs": values, "lastToVerifiedDOMMs": last}, indent=2) + "\n")
finally:
    md.cleanup()
