"""Run both optimized apps against the same packaged-app fixture harness."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("corpus", type=Path)
parser.add_argument("before", type=Path)
parser.add_argument("after", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--rounds", type=int, default=6)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
cases = ["short", "readme", "large-log", "swift-code", "prose", "line-limit", "unicode-crlf", "images"]
for trial in range(args.rounds):
    order = ["before", "after"] if trial % 2 == 0 else ["after", "before"]
    for version in order:
        dest = args.out / f"{version}-{trial}.json"
        if dest.exists() and set(json.loads(dest.read_text())["samples"]) == set(cases):
            continue
        subprocess.run([sys.executable, "-B", args.corpus / "measure.py", "base", str(trial), dest,
                        "--app", getattr(args, version), "--cases", *cases], check=True)
