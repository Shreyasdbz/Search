"""Run serially: python3 run.py PARENT_WORKTREE CHILD_WORKTREE OUTPUT_DIRECTORY."""
import argparse
import itertools
import json
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("parent", type=Path)
parser.add_argument("child", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--resources", action="store_true")
parser.add_argument("--controls", action="store_true", help="Use control-main/Search.app and control-base/Search.app in the parent's lab directory.")
parser.add_argument("--resume", action="store_true", help="Keep complete trials in this output directory for the current binaries.")
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(exist_ok=True, parents=True)
here = Path(__file__).resolve().parent
orders = list(itertools.permutations(["raw", "base", "stack"]))


def launch(program, variant, params):
    subprocess.run([sys.executable, "-B", here / program, variant, *params], check=True,
                   cwd=args.child if variant == "stack" else args.parent)


def completed(path, variant, resource=False):
    if not args.resume or not path.exists():
        return False
    import hashlib
    saved = json.loads(path.read_text())
    app = (args.child if variant == "stack" else args.parent) / ".build/MarkdownLab/corpus/Search.app/Contents/MacOS/Search"
    if saved["variant"] != variant or saved["binary"] != hashlib.sha256(app.read_bytes()).hexdigest():
        return False
    if resource:
        return len(saved["samples"]) > 1
    return (len(saved["samples"]) == (17 if variant == "raw" else 20)
            and (variant == "raw" or set(saved.get("mutations", {})) == {"1", "8"}))


if args.controls:
    for trial in range(4):
        for variant in (["main", "base"] if trial % 2 == 0 else ["base", "main"]):
            app = args.parent.resolve() / ".build/MarkdownLab/corpus" / f"control-{variant}" / "Search.app"
            subprocess.run([sys.executable, "-B", here / "raw_control.py", app,
                            out / f"control-{variant}-{trial}.json", str(trial)], check=True, cwd=args.parent)
elif args.resources:
    for trial in range(3):
        for case in ["short", "large-log", "ten-diagrams"]:
            for variant in orders[trial * 2]:
                dest = out / f"cost-{case}-{variant}-{trial}.json"
                if not completed(dest, variant, resource=True):
                    launch("resources.py", variant, [case, dest])
else:
    for trial, order in enumerate(orders):
        for variant in order:
            dest = out / f"latency-{variant}-{trial}.json"
            if not completed(dest, variant):
                launch("measure.py", variant, [str(trial), dest] + (["--capture", out] if trial == 5 else []))
            count = len(json.loads(dest.read_text())["samples"])
            assert count == (17 if variant == "raw" else 20), (dest, count)
