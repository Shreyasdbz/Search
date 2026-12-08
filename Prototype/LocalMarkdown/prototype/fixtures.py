"""Generate deterministic fixtures without image/font dependencies."""
from pathlib import Path
import math
import random
import struct
import zlib

root = Path(__file__).resolve().parent.parent / "fixtures"
colors = [(23, 47, 61), (35, 102, 112), (94, 158, 141), (234, 195, 120)]
width, height = 720, 120
raw = b"".join(b"\0" + b"".join(bytes(colors[((x + y) // 160) % 4]) for x in range(width))
               for y in range(height))
def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
(root / "bars.png").write_bytes(b"\x89PNG\r\n\x1a\n" +
    chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)) +
    chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
section = """
## Observation {n}

The same **Markdown** paragraph appears in both previews with an [anchor](#results), `inline code`, and some text that wraps on a narrow display.

1. First observation
2. Second observation

```swift
let observation = {n}
```
"""
(root / "long.md").write_text("# Lab log\n" + "".join(section.format(n=i) for i in range(1, 801)))

gallery = root / "gallery"
gallery.mkdir(exist_ok=True)
images = ["# Field atlas\n"]
for n in range(1, 33):
    # 800 × 600 indexed-color, independent palette and seeded texture per tile.
    rng = random.Random(n)
    palette = bytes(round(123 + 100*math.cos(v/48 + n/7 + channel))
                    for v in range(256) for channel in (0, 1, 2))
    pixels = bytearray()
    for y in range(300):
        row = bytearray()
        for x in range(400):
            value = (x//3 + y//4 + 45*math.sin(x/34 + n) + 32*math.cos(y/26 + n)
                     + rng.randrange(12))
            row.extend([int(value) % 256] * 2)
        pixels.extend((b"\0" + row) * 2)
    filename = f"tile-{n:02}.png"
    (gallery / filename).write_bytes(b"\x89PNG\r\n\x1a\n" +
        chunk(b"IHDR", struct.pack(">2I5B", 800, 600, 8, 3, 0, 0, 0)) +
        chunk(b"PLTE", palette) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))
    images.append(f"## Plate {n:02}\n\n![Survey tile {n:02}](gallery/{filename})\n")
(root / "images-heavy.md").write_text("\n".join(images))

diagrams = ["# Pipeline notebook\n"]
for n in range(1, 37):
    if n % 2:
        diagram = f"""flowchart LR
  A[Edit {n}] --> B{{Valid?}}
  B -->|yes| C[Preview {n}]
  B -->|no| D[Revise {n}]
  D --> A"""
    else:
        diagram = f"""sequenceDiagram
  participant E as Editor
  participant R as Renderer
  E->>R: Submit revision {n}
  R-->>E: Display revision {n}"""
    diagrams.append(f"## Revision {n:02}\n\n```mermaid\n{diagram}\n```\n")
(root / "mermaid-heavy.md").write_text("\n".join(diagrams))
