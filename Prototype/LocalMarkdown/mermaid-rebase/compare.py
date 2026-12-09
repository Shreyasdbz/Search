"""Compare matched packaged debug builds, one app at a time."""
import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_tree", type=Path)
    parser.add_argument("base_app", type=Path)
    parser.add_argument("stack_tree", type=Path)
    parser.add_argument("stack_app", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    builds = [("base", args.base_tree, args.base_app), ("stack", args.stack_tree, args.stack_app)]
    corpus = Path(__file__).resolve().parents[1] / "corpus"

    def run(build, script, *arguments):
        variant, tree, app = build
        subprocess.run([sys.executable, "-B", corpus / script, variant, *arguments, "--app", app.resolve()],
                       cwd=tree, check=True)

    for index in range(6):
        order = builds if index % 2 == 0 else builds[::-1]
        for build in order:
            variant = build[0]
            run(build, "measure.py", str(index), output / f"latency-{variant}-{index}.json",
                "--first", "one-diagram", "--cases", "short", "one-diagram", "mixed-diagrams", "ten-diagrams")
    for index in range(3):
        order = builds if index % 2 == 0 else builds[::-1]
        for case in ("one-diagram", "ten-diagrams"):
            for build in order:
                print("resources", case, build[0], index, flush=True)
                run(build, "resources.py", case, output / f"cost-{case}-{build[0]}-{index}.json")


if __name__ == "__main__":
    main()
