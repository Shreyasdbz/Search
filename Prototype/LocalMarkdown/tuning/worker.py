"""Compare one worker change at a time, without modifying a Search checkout."""
import argparse
import itertools
import json
import plistlib
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("child", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--build-only", action="store_true")
args = parser.parse_args()
here = Path(__file__).resolve().parent
source = args.child / "Sources/Search/LocalMermaid.swift"
resource = args.child / "Sources/Search/Mermaid/mermaid.tiny.lzfse"
original = source.read_text().replace("Bundle.module", "Bundle.main")  # standalone lab .app
init = 'mermaid.initialize({startOnLoad:false, securityLevel:"strict", suppressErrorRendering:true,\n                htmlLabels:false, maxEdges:64, maxTextSize:8192});'
assert original.count(init) == 1
versions = ["current", "initialize-once", "lzma"]
for variant in versions:
    folder = args.output / variant
    app = folder / "Worker.app/Contents"
    resource_dir = app / "Resources/Mermaid"
    resource_dir.mkdir(parents=True, exist_ok=True)
    exe = app / "MacOS/Worker"
    exe.parent.mkdir(exist_ok=True)
    (app / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": "local.markdownlab.worker",
        "CFBundleExecutable": "Worker", "CFBundlePackageType": "APPL", "LSUIElement": True}))
    code = original
    if variant == "initialize-once":
        code = code.replace(init, "if (!globalThis.didInitialize) {\n                " + init +
                            "\n                globalThis.didInitialize = true;\n            }")
    if variant == "lzma":
        code = code.replace('withExtension: "lzfse"', 'withExtension: "lzma"').replace("using: .lzfse", "using: .lzma")
        subprocess.run(["swift", "-e", """
import Foundation
let data = try NSData(contentsOfFile: CommandLine.arguments[1])!.decompressed(using: .lzfse)
try data.compressed(using: .lzma).write(toFile: CommandLine.arguments[2], options: .atomic)
""", str(resource), str(resource_dir / "mermaid.tiny.lzma")], check=True)
    else:
        shutil.copyfile(resource, resource_dir / resource.name)
    staged = folder / "LocalMermaid.swift"
    if not exe.exists() or not staged.exists() or staged.read_text() != code or here.joinpath("worker.swift").stat().st_mtime > exe.stat().st_mtime:
        staged.write_text(code)
        subprocess.run(["swiftc", "-swift-version", "5", "-Osize", "-parse-as-library", staged, here / "worker.swift",
                        "-o", exe], check=True)
if not args.build_only:
    results = []
    for trial, order in enumerate(itertools.permutations(versions)):
        for variant in order:
            exe = args.output / variant / "Worker.app/Contents/MacOS/Worker"
            output = subprocess.check_output([exe, str(trial)], text=True, timeout=45)
            for row in output.strip().splitlines():
                name, ms, index, width, pixels, sha = row.split("\t")
                results.append(dict(trial=trial, version=variant, case=name, ms=float(ms),
                                    index=int(index), width=int(width), pixels=int(pixels), pngSHA256=sha))
    (args.output / "worker-results.json").write_text(json.dumps(results, indent=2) + "\n")
