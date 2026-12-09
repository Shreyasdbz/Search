"""One separate CPU/footprint trial in a settled split editor; run from Search's parent checkout."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "corpus"))
from measure import END, await_sample, fixtures, md, sv
from resources import sampler

parser = argparse.ArgumentParser()
parser.add_argument("app", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
tool = sampler()
sv.use(f"markdown-ui-edit-cost-{os.getpid()}")
sv.APP = str(args.app.resolve())
sv.setup(**{"markdown.local": True})
root = Path(sv.SUPPORT, "markdown-fixtures")
root.mkdir(parents=True)
case = next(c for c in fixtures(root) if c.name == "large-log")
file = root / "cost.md"
file.write_bytes(case.contents)
try:
    sv.launch()
    md.bench("ui", sidebar=False, look="light")
    md.bench("resize", width=1180, height=760, steps=1)
    md.opened(file)
    def settled(s):
        return s["file"] == file.name and s.get("dom", {}).get("tail", "").endswith(END)
    await_sample(settled, "opened")
    md.probe("editing", on=True)
    await_sample(lambda s: settled(s) and s["focused"], "split mounted")
    time.sleep(.75)
    pid, = set(sv.pids()) & sv.started
    start = time.perf_counter()
    def sample():
        processes = {}
        for line in subprocess.check_output([tool, str(pid)], text=True).splitlines():
            process, size, cpu, name = line.split(",", 3)
            processes[process] = [name, int(size), float(cpu)]
        assert str(pid) in processes
        return {"ms": round(1000 * (time.perf_counter() - start), 2), "processes": processes}
    samples = [sample()]
    stop = threading.Event()
    def follow():
        while not stop.wait(.025):
            samples.append(sample())
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(follow)
        try:
            for i in range(5):
                marker = f"Change {i}."
                md.probe("append", text="\n\n" + marker)
                await_sample(lambda s: s.get("dom", {}).get("tail", "").endswith(marker), marker)
            time.sleep(.75)
        finally:
            stop.set()
            future.result()
    samples.append(sample())
    first = samples[0]["processes"]
    last = {p: row[2] for shot in samples for p, row in shot["processes"].items()}
    cpu = sum(total - first.get(p, [None, 0, 0])[2] for p, total in last.items())
    footprint = [sum(row[1] for row in shot["processes"].values()) for shot in samples]
    args.output.write_text(json.dumps({"binary": md.binary_sha256(), "fiveEditsCpuMs": cpu,
        "splitBaselineMiB": footprint[0] / 2**20, "peakExtraMiB": (max(footprint) - footprint[0]) / 2**20,
        "elapsedMs": samples[-1]["ms"], "samples": samples}, separators=(",", ":")) + "\n")
finally:
    md.cleanup()
