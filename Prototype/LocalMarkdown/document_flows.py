"""Run from the feature checkout, after packaging the debug app."""
import os
import statistics
import struct
import sys
import tempfile
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "Tests"))
import local_markdown as md

sv = md.sv
sv.use(f"markdown-ui-flows-{os.getpid()}")


def verify(label, action, matches):
    result = md.mounted(action, matches, interval=.05)
    assert matches(result), label
    print("PASS", label, flush=True)
    return result


def png(width=96, height=32):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    row = b"\x00" + bytes([255, 24, 171]) * width
    return b"\x89PNG\r\n\x1a\n" + b"".join([
        chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)),
        chunk(b"IDAT", zlib.compress(row * height)), chunk(b"IEND", b""),
    ])


try:
    sv.setup(**{"markdown.local": True, "links.little.tabs": True})
    folder = Path(sv.SUPPORT, "markdown-fixtures")
    folder.mkdir(parents=True)
    file = folder / "Guide #1.MARKDOWN"
    file.write_text("# Document delivery\n\nA locally edited guide.\n")
    index = folder / "index.html"
    index.write_text('<title>Index</title><a id="guide" href="Guide%20%231.MARKDOWN">Read the guide</a>')
    sv.launch()
    md.bench("windows", action="link", url=file.as_uri())
    verify("external file delivery opens a Markdown tab", "state",
           lambda s: s.get("document") and md.at_file(s, file))
    verify("external delivery renders the actual contents", "page",
           lambda s: s.get("heading") == "Document delivery")
    tab = md.opened(index)
    verify("HTML remains a browser page", "page", lambda s: "Read the guide" in s.get("text", ""))
    md.bench("tap", id=tab, selector="#guide")
    verify("click in local HTML opens Markdown in that tab", "state",
           lambda s: s.get("tabID", "").lower().startswith(tab) and md.at_file(s, file))
    verify("linked file renders its heading", "page", lambda s: s.get("heading") == "Document delivery")
    tabs = {x["id"] for x in sv.sp("state")["tabs"]}
    md.bench("windows", action="link", url=file.as_uri())
    reused_tab = tabs == {x["id"] for x in sv.sp("state")["tabs"]}

    (folder / "marker.png").write_bytes(png())
    media = folder / "Media.md"
    media.write_text("# Field photos\n\n![Local marker](marker.png)\n\n![Missing sample](missing.png)\n\n"
                     "```mermaid\nflowchart TD\nA --> B\n```\n")
    md.opened(media)
    verify("source-only diagram and unavailable image fallback", "page",
           lambda s: "Mermaid diagram source" in s.get("text", "") and "A --> B" in s["text"]
           and "Missing sample" in s["text"])
    # The hidden-window screenshot composites the actual WKWebView. Count the
    # marker color in it, independently of the HTML and the resource handler.
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        shot = str(Path(tmp, "media.png"))
        md.bench("picture", path=shot)
        subprocess.run(["xcrun", "swift", "-", shot], text=True, check=True, input="""
import AppKit
let data = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
let image = NSBitmapImageRep(data: data)!
var count = 0
for y in 0..<image.pixelsHigh {
    for x in 0..<image.pixelsWide {
        guard let c = image.colorAt(x: x, y: y)?.usingColorSpace(.sRGB) else { continue }
        if c.redComponent > 0.82 && c.greenComponent < 0.35 &&
            c.blueComponent > 0.5 && c.blueComponent < 0.82 { count += 1 }
    }
}
print("Local raster: \\(count) marker pixels")
if count < 2000 { exit(1) }
""")
    large = folder / "Large.md"
    rows = "# Traverse\n\n" + "Surveyed sector at low tide.\n\n" * 4600 + "Final sector recorded.\n"
    large.write_text(rows)
    start = time.monotonic()
    md.opened(large)
    verify("large document renders through its final paragraph", "page",
           lambda s: s.get("heading") == "Traverse" and s["text"].endswith("Final sector recorded."))
    print(f"{len(rows.encode()):,} bytes: open to matching DOM {(time.monotonic() - start) * 1000:.0f} ms", flush=True)
    md.probe("editing", on=True)
    verify("large document focuses native editor", "state", lambda s: s.get("focusedEditor"))
    latencies = []
    for suffix in ["\nA", "B", "C", "D", "E"]:
        start = time.monotonic()
        md.probe("append", text=suffix)
        latencies.append((time.monotonic() - start) * 1000)
    verify("preview catches up with the complete burst", "page", lambda s: s["text"].endswith("ABCDE"))
    print(f"Median native input round trip: {statistics.median(latencies):.2f} ms; "
          f"last insert to matching DOM: {(time.monotonic() - start) * 1000:.0f} ms", flush=True)
    assert large.read_text() == rows
    md.probe("save")
    paused = folder / "Limit.md"
    lines = "row\n" * 50_001
    paused.write_text(lines)
    md.opened(paused)
    verify("over-limit document shows an explanation", "page", lambda s: s.get("heading") == "Preview paused")
    md.probe("editing", on=True)
    verify("over-limit source is complete and editable", "state",
           lambda s: s.get("editor") == lines and s.get("focusedEditor"))
    md.bench("ui", sidebar=False)
    for width in (719, 720, 719, 721):
        md.bench("resize", width=width, height=760, steps=1)
        verify(f"at {width} pt source focus survives; preview follows the 720 pt threshold", "state",
               lambda s: s.get("editor") == lines and s.get("focusedEditor")
               and ("previewFrame" in s) == (width >= 720))
    assert reused_tab, "repeat external delivery opened a duplicate tab"
    print("PASS repeat external delivery reuses an existing tab", flush=True)
finally:
    sv.finish()
