"""Run from any directory. All captures and binaries live beside this script."""
import os
from pathlib import Path
import subprocess
import sys

os.chdir(Path(__file__).resolve().parent.parent)
subprocess.run([sys.executable, "prototype/fixtures.py"], check=True)
baseline = "8295251270cad3a497ec84c9382b15edeae6efcd"
Path("prototype/ReaderBaseline.swift").write_bytes(subprocess.check_output(
    ["git", "show", f"{baseline}:Sources/Search/Markdown.swift"]))
subprocess.run(["swiftc", "-O", "-swift-version", "5", "prototype/ReaderBaseline.swift",
                "prototype/Lab.swift", "-o", "prototype/lab"], check=True)
heavy = ("images-heavy", "mermaid-heavy")
single = heavy if "--heavy" in sys.argv else ("mixed", "media", "note", "long", *heavy)
multi = heavy if "--heavy" in sys.argv else ("note", "mixed", "long", *heavy)
for file in single:
    for width in (360, 1024):
        for theme in ("light", "dark"):
            for kind in ("native", "web"):
                subprocess.run(["prototype/lab", kind, file, str(width), theme, "1", "5"],
                               check=True, timeout=150)
for file in multi:
    for kind in ("native", "web"):
        subprocess.run(["prototype/lab", kind, file, "1024", "light", "5", "0"],
                       check=True, timeout=150)
