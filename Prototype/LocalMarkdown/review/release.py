"""Verify visible Markdown and Mermaid pixels from the signed release binary."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path.cwd() / "Tests"))
import local_markdown as md

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("variant", choices=["base", "stack"])
parser.add_argument("app", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
sv = md.sv
sv.use(f"markdown-ui-signed-{os.getpid()}")
sv.APP = str(args.app.resolve())
sv.setup(**{"markdown.local": True})
root = Path(sv.SUPPORT, "markdown-fixtures")
root.mkdir(parents=True)
note = root / "Release.md"
note.write_text("# Release confirmation\n\n```mermaid\nflowchart LR\nA[Collected] --> B[Reviewed]\n```\n\nAfter the diagram.")
output = args.output.resolve()
output.mkdir(exist_ok=True, parents=True)
words = ["Release confirmation", "Mermaid diagram source", "After the diagram"]
words += ["Collected", "Reviewed"] if args.variant == "stack" else ["flowchart LR"]
try:
    sv.launch()
    md.bench("ui", look="light", sidebar=False)
    md.bench("resize", width=960, height=560, steps=1)
    md.opened(note)
    time.sleep(3)  # Independent of debug-only DOM probes and their readiness flags.
    path = output / f"{args.variant}-release.png"
    md.bench("picture", path=str(path))
    swift = """
import Vision
import Foundation
let request = VNRecognizeTextRequest()
try VNImageRequestHandler(url: URL(fileURLWithPath: CommandLine.arguments[1])).perform([request])
for result in request.results ?? [] {
    if let line = result.topCandidates(1).first { print(line.string) }
}
"""
    recognized = subprocess.check_output(["swift", "-", str(path)], input=swift, text=True)
    assert all(word.casefold() in recognized.casefold() for word in words), recognized
    if args.variant == "stack":
        assert "flowchart LR" not in recognized, recognized
    result = {"variant": args.variant, "binarySHA256": md.binary_sha256(),
              "expectedVisible": words, "recognized": recognized.splitlines()}
    (output / f"{args.variant}-release.json").write_text(json.dumps(result, indent=2) + "\n")
    print(args.variant + " signed release pixels verified")
finally:
    md.cleanup()
