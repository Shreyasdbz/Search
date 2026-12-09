"""Fresh-process resource samples for a single document. Run separately from latency."""
import argparse
import concurrent.futures
import json
import os
import subprocess
import threading
import time
from pathlib import Path

from measure import ROOT, END, fixtures, md, sv, await_sample
import perf_tools


def sampler():
    # Use the same responsibility/ancestry selection, timebase and memory
    # definition as the repository's energy tests, retaining absolute counters.
    prefix = perf_tools.RSAMPLE_C.split("int main(")[0]
    main = r"""
int main(int argc, char **argv) {
  static S p[512]; int n; take(atoi(argv[1]), p, &n);
  for (int i = 0; i < n; ++i) {
    printf("%d,%llu,%.3f,%s\n", p[i].pid, p[i].ri.ri_phys_footprint,
           toms(p[i].ri.ri_user_time + p[i].ri.ri_system_time), p[i].name);
  }
}
"""
    return perf_tools._build("markdown-corpus-sample", prefix + main, "c", [])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("variant", choices=["raw", "base", "stack"])
    parser.add_argument("case")
    parser.add_argument("output", type=Path)
    parser.add_argument("--app", type=Path, default=ROOT / ".build/MarkdownLab/corpus/Search.app")
    args = parser.parse_args()
    binary = sampler()
    sv.use(f"markdown-ui-cost-{os.getpid()}")
    sv.APP = str(args.app.resolve())
    sv.setup(**{"markdown.local": args.variant != "raw"})
    root = Path(sv.SUPPORT, "markdown-fixtures")
    root.mkdir(parents=True)
    case = next(c for c in fixtures(root) if c.name == args.case)
    file = root / (case.name + ".md")
    file.write_bytes(case.contents)
    try:
        sv.launch()
        md.bench("ui", sidebar=False, look="light")
        md.bench("resize", width=1180, height=760, steps=1)
        pid, = set(sv.pids()) & sv.started
        start = time.perf_counter()
        def sample():
            processes = []
            for line in subprocess.check_output([binary, str(pid)], text=True).splitlines():
                process, footprint, cpu, name = line.split(",", 3)
                processes.append({"pid": int(process), "name": name, "cpuMs": float(cpu), "bytes": int(footprint)})
            assert any(p["pid"] == int(pid) for p in processes)
            return {"ms": round(1000 * (time.perf_counter() - start), 2), "processes": processes}
        samples = [sample()]
        stop = threading.Event()
        def follow():
            while not stop.wait(.025):
                samples.append(sample())
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(follow)
            try:
                md.opened(file)
                images = (case.pictures if args.variant != "raw" else 0) + (case.diagrams if args.variant == "stack" else 0)
                await_sample(lambda s: s["file"] == file.name and s.get("dom", {}).get("tail", "").endswith(END)
                             and s["dom"]["images"] == images, file.name)
                time.sleep(.75)
            finally:
                stop.set()
                future.result()
        samples.append(sample())
        baseline = {p["pid"]: p["cpuMs"] for p in samples[0]["processes"]}
        highest = {p["pid"]: p["cpuMs"] for s in samples for p in s["processes"]}
        totals = [sum(p["bytes"] for p in s["processes"]) for s in samples]
        result = {"case": case.name, "variant": args.variant, "binary": md.binary_sha256(),
                  "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                  "baselineMiB": totals[0] / 2**20, "peakExtraMiB": (max(totals) - totals[0]) / 2**20,
                  "settledExtraMiB": (totals[-1] - totals[0]) / 2**20,
                  "observedCpuMs": sum(cpu - baseline.get(p, 0) for p, cpu in highest.items()),
                  "samples": samples}
        args.output.write_text(json.dumps(result, separators=(",", ":")) + "\n")
    finally:
        md.cleanup()


if __name__ == "__main__":
    main()
