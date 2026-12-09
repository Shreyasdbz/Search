"""One blocked trial of the local Markdown corpus, in the specified worktree."""
import argparse
import codecs
import hashlib
import json
import os
import random
import shutil
import struct
import subprocess
import sys
import time
import zlib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "Tests"))
import local_markdown as md

sv = md.sv
END = "Corpus end."


@dataclass
class Case:
    name: str
    contents: bytes
    rows: int = 0
    figures: int = 0
    pictures: int = 0
    diagrams: int = 0
    errors: int = 0
    blocks: int = 0
    paused: bool = False
    refused: str = ""
    crlf: bool = False


def note(name, body, **expect):
    return Case(name, (f"# {name}\n\n{body}\n\n{END}\n").encode(), **expect)


def fixtures(root):
    def fence(source):
        return f"```mermaid\n{source}\n```"
    def flow(n):
        return f"flowchart LR\nA[Station {n}] --> B[Review]"
    table = "| Site | Result |\n| --- | ---: |\n" + "".join(f"| Sector {i} | {i % 7} |\n" for i in range(512))
    para = "The café crew **measured** the estuary and noted the depth at each station.\n\n"
    line = "2026-12-08 08:15  station=A  depth_cm=224  temperature_C=13.4  sample=good\n"
    blocks = [flow(0).replace("\n", "\n   \n"), "flowchart TD\nend", "sequenceDiagram\nAlice->>Bob: Draft",
              'pie title Tasks\n"Open" : 3\n"Done" : 7', "mindmap\n  root((Review))"]
    readme = subprocess.check_output(["git", "show", "82952512:README.md"])
    folder = root / ".github"
    folder.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / ".github/screenshot.png", folder / "screenshot.png")
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    for n in range(16):
        pixels = (b"\x00" + bytes([128, n * 10, 72]) * 256) * 128
        (root / f"{n}.png").write_bytes(b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", 256, 128, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))
    return [
        Case("empty", b""),
        note("short", "- [x] Meter checked\n- [ ] Read the **gauge**."),
        Case("readme", readme + b"\nCorpus end.\n", rows=13, pictures=1, blocks=2),
        Case("unicode-crlf", codecs.BOM_UTF8 + ("# 国際調査\r\n\r\n" +
             "Café; e\u0301; 港; 👩🏽‍🔬; مرحبا.\r\n\r\n" * 48 + END + "\r\n").encode(), crlf=True),
        note("tables", table, rows=513),
        note("prose", para * 2400),
        note("swift-code", "```swift\n" + 'let value = "estuary"\n' * 3000 + "```", blocks=1),
        note("large-log", "```text\n" + line * 14500 + "```", blocks=1),
        note("images", "\n\n".join(f"![Station {i}]({i}.png)" for i in range(16)) +
             "\n\n![Missing](absent.png)\n\n![Offline](https://example.invalid/img.png)", pictures=16),
        note("unfinished", "[unclosed](somewhere\n\n`missing end\n\n```swift\nlet a = 42", blocks=1),
        note("one-diagram", fence(flow(1)), figures=1, diagrams=1, blocks=1),
        note("Release checklist", "## Verification\n\n| Build | Result |\n| --- | --- |\n"
             "| Preview | Passed |\n| Save and reopen | Passed |\n\n## Review path\n\n" +
             fence("flowchart LR\nA[Edit draft] --> B[Review]\nB --> C[Publish]"), rows=3, figures=1, diagrams=1, blocks=1),
        note("mixed-diagrams", "\n\n".join(map(fence, blocks)), figures=5, diagrams=3, errors=1, blocks=5),
        note("ten-diagrams", "\n\n".join(fence(flow(i)) for i in range(10)), figures=10, diagrams=8, blocks=10),
        note("duplicates", "\n\n".join([fence(flow(4))] * 8), figures=8, diagrams=8, blocks=8),
        note("unsupported", fence("architecture-beta\nservice store(database)[Archive]"), figures=1, blocks=1),
        note("line-limit", "entry\n" * 50001, paused=True),
        Case("invalid-utf8", b"# Bytes\n\xff\xfe\n", refused="UTF-8"),
        Case("nul", b"# Bytes\x00more\n", refused="UTF-8"),
        Case("byte-limit", b"x" * ((5 << 20) + 1), refused="5 MiB"),
    ]


def ms(start):
    return round((time.perf_counter() - start) * 1000, 2)


def await_sample(matches, name, timeout=30):
    start = time.perf_counter()
    while True:
        sample = md.probe("sample")
        if matches(sample):
            return sample
        if time.perf_counter() - start > timeout:
            raise AssertionError(f"{name}: {sample}")
        time.sleep(.01)


def run_case(case, variant, root, warmup=False, capture=None):
    file = root / f"{case.name}.md"
    file.write_bytes(case.contents)
    raw = variant == "raw"
    enhanced = variant == "stack"
    record = {"bytes": len(case.contents), "lines": len(case.contents.splitlines()),
              "sha256": hashlib.sha256(case.contents).hexdigest()}
    start = time.perf_counter()
    tid = md.opened(file)
    if case.refused:
        state = await_sample(lambda s: s.get("file") == file.name and case.refused in s.get("failure", ""), case.name)
        assert not state["document"] and not state["focused"] and file.read_bytes() == case.contents
        record["rejectMs"] = ms(start)
    else:
        def matches(s):
            dom = s.get("dom", {})
            if s.get("file") != file.name or s["document"] == raw:
                return False
            if dom.get("scheme") != ("file:" if raw else "search-md-preview:"):
                return False
            if case.paused and not raw:
                return dom["heading"] == "Preview paused"
            return dom["tail"].endswith(END) if case.contents else dom.get("tail") == ""
        first = await_sample(matches, case.name)
        record["openMs"] = ms(start)
        pictures = (case.pictures + (case.diagrams if enhanced else 0)) if not raw else 0
        expected = {"rows": 0 if raw else case.rows, "blocks": 0 if raw else case.blocks,
                    "figures": 0 if raw else case.figures, "images": pictures,
                    "errors": case.errors if enhanced else 0, "disclosures": case.diagrams if enhanced else 0}
        def complete(s):
            return matches(s) and all(s["dom"].get(k) == v for k, v in expected.items())
        final = first if complete(first) else await_sample(complete, case.name)
        record.update(readyMs=ms(start), observed={k: final["dom"][k] for k in expected})
        if capture and case.name == "Release checklist":
            shot = capture / f"{variant}.png"
            md.bench("picture", path=str(shot.resolve()))
            assert shot.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        if not raw and not warmup:
            edit = time.perf_counter()
            assert md.probe("editing", on=True)["pressed"]
            await_sample(lambda s: s["focused"], "native focus")
            record["editModeMs"] = ms(edit)
            # SwiftUI remounts the preview for split Edit. Finish that render
            # before measuring incremental edits to a stable document.
            await_sample(complete, "split surface settled")
            changes = []
            record["edits"] = []
            for i in range(3):
                marker = f"Edit {i}."
                changes.append("\n\n" + marker)
                edit = time.perf_counter()
                md.probe("append", text=changes[-1])
                times = {"inputMs": ms(edit)}
                if not case.paused:
                    await_sample(lambda s: s.get("dom", {}).get("tail", "").endswith(marker) and
                                 s["dom"]["images"] == pictures, "edit appears")
                    times["liveMs"] = ms(edit)
                record["edits"].append(times)
            assert file.read_bytes() == case.contents
            save = time.perf_counter()
            assert md.probe("save")["handled"]
            record["saveMs"] = ms(save)
            extra = "".join(changes)
            if case.crlf:
                extra = extra.replace("\n", "\r\n")
            assert file.read_bytes() == case.contents + extra.encode(), "saved bytes differ: " + case.name
    md.bench("split", action="close", id=tid)
    return record


def edit_diagram(variant, root, count):
    # Append at EOF inside an unfinished final fence, just as drafting a
    # diagram works in the editor. The preceding closed fences don't change.
    closed = "".join(f"```mermaid\nflowchart LR\nA[Closed {i}] --> B\n```\n\n" for i in range(count - 1))
    original = "# Diagram draft\n\n" + closed + "```mermaid\nflowchart LR\nA[Start] --> B"
    file = root / f"draft-{count}.md"
    file.write_text(original)
    stack = variant == "stack"
    tid = md.opened(file)
    def ready(s, text, images):
        dom = s.get("dom", {})
        return (s["file"] == file.name and dom.get("tail", "").endswith(text)
                and dom.get("images") == images and dom.get("figures") == count)
    await_sample(lambda s: ready(s, "A[Start] --> B", count if stack else 0), "original diagram")
    assert md.probe("editing", on=True)["pressed"]
    await_sample(lambda s: s["focused"] and ready(s, "A[Start] --> B", count if stack else 0), "edit settled")
    results = []
    draft = original
    for addition, tail, valid in [("\nB --> C", "B --> C", True), ("\nC -->", "C -->", False),
                                  (" D[Finished]", "C --> D[Finished]", True)]:
        start = time.perf_counter()
        md.probe("append", text=addition)
        event = {"inputMs": ms(start), "tail": tail, "valid": valid}
        await_sample(lambda s: s.get("dom", {}).get("tail", "").endswith(tail), "updated diagram source")
        event["sourceMs"] = ms(start)
        images = (count if valid else count - 1) if stack else 0
        await_sample(lambda s: ready(s, tail, images), "completed diagram edit")
        event.update(readyMs=ms(start), images=images)
        results.append(event)
        draft += addition
    assert file.read_text() == original and md.probe("save")["handled"]
    assert file.read_bytes() == draft.encode()
    md.bench("split", action="close", id=tid)
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("variant", choices=["raw", "base", "stack"])
    parser.add_argument("round", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cases", nargs="+")
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--first", help="Name a corpus note to open first, in place of the short warmup")
    parser.add_argument("--app", type=Path, default=ROOT / ".build/MarkdownLab/corpus/Search.app")
    args = parser.parse_args()
    sv.use(f"markdown-ui-corpus-{os.getpid()}")
    sv.APP = str(args.app.resolve())
    sv.setup(**{"markdown.local": args.variant != "raw"})
    root = Path(sv.SUPPORT, "markdown-fixtures")
    root.mkdir(parents=True)
    cases = fixtures(root)
    result = {"variant": args.variant, "round": args.round, "binary": md.binary_sha256(),
              "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(), "samples": {}}
    try:
        sv.launch()
        md.bench("ui", sidebar=False, look="light")
        md.bench("resize", width=1180, height=760, steps=1)
        assert len(set(sv.pids()) & sv.started) == 1
        cold = next(c for c in cases if c.name == args.first) if args.first else note("first", "First document after launch.")
        result["first"] = run_case(cold, args.variant, root, warmup=True)
        if args.first:
            result["first"]["case"] = args.first
        random.Random(args.round).shuffle(cases)
        for case in cases:
            if (args.variant == "raw" and case.refused) or (args.cases and case.name not in args.cases):
                continue
            print(args.variant, args.round, case.name, flush=True)
            result["samples"][case.name] = run_case(case, args.variant, root, capture=args.capture)
            args.output.write_text(json.dumps(result, indent=2) + "\n")
        if args.variant != "raw" and not args.cases:
            result["mutations"] = {str(n): edit_diagram(args.variant, root, n) for n in (1, 8)}
            args.output.write_text(json.dumps(result, indent=2) + "\n")
    except BaseException:
        md.checks.append({"pass": False})
        raise
    finally:
        md.cleanup()


if __name__ == "__main__":
    main()
