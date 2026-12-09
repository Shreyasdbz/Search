"""Compare two *unmodified release executables* with the shared pre-PR Bench verbs."""
import argparse
import json
import os
from pathlib import Path
import time
from measure import END, fixtures, md, ms, sv

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("app", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("round", type=int)
args = parser.parse_args()
sv.use(f"markdown-ui-release-{os.getpid()}")
sv.APP = str(args.app.resolve())
sv.setup()  # default, rather than explicitly opting out
folder = Path(sv.SUPPORT, "markdown-fixtures")
folder.mkdir(parents=True)
cases = {c.name: c for c in fixtures(folder)}
names = ["short", "readme", "prose", "large-log", "mixed-diagrams"]
names = names[args.round:] + names[:args.round]
try:
    sv.launch()
    md.bench("ui", sidebar=False, look="light")
    md.bench("resize", width=1180, height=760, steps=1)
    data = {"binary": md.binary_sha256(), "round": args.round, "samples": {}}
    # Give both processes the same first open, outside the warm samples.
    for name in ["first", *names]:
        path = folder / (name + ".md")
        path.write_bytes(cases["short" if name == "first" else name].contents)
        start = time.perf_counter()
        tid = md.opened(path)
        while True:
            state = sv.ev(tid, """(() => {
                const s = document.body?.textContent || '';
                return location.protocol === 'file:' && !document.querySelector('h1')
                    && s.includes('# ') && s.trimEnd().endsWith('Corpus end.');
            })()""")
            if state is True:
                break
            if time.perf_counter() - start > 15:
                raise AssertionError((name, state))
            time.sleep(.01)
        data["samples"][name] = ms(start)
        md.bench("split", action="close", id=tid)
    args.output.write_text(json.dumps(data, indent=2) + "\n")
finally:
    md.cleanup()
