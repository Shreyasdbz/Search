"""Regenerate the full tables from the sample files (or their published gzip archive)."""
import argparse
import gzip
import json
import statistics
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("samples", type=Path)
parser.add_argument("report", type=Path)
args = parser.parse_args()
if args.samples.is_dir():
    files = {p.stem: json.loads(p.read_text()) for p in sorted(args.samples.glob("*.json"))}
else:
    files = json.loads(gzip.decompress(args.samples.read_bytes()))
variants = ("raw", "base", "stack")
latency = {v: [files[f"latency-{v}-{i}"] for i in range(6)] for v in variants}
median = statistics.median
cases = ["empty", "short", "readme", "unicode-crlf", "tables", "prose", "swift-code", "large-log", "images", "unfinished",
         "Release checklist", "one-diagram", "mixed-diagrams", "ten-diagrams", "duplicates", "unsupported", "line-limit",
         "invalid-utf8", "nul", "byte-limit"]
rejected = cases[-3:]
for v, trials in latency.items():
    assert len({r["binary"] for r in trials}) == len({r["commit"] for r in trials}) == 1
    for r in trials:
        assert set(r["samples"]) == set(cases[:-3] if v == "raw" else cases)
for name in cases:
    assert len({r["samples"][name]["sha256"] for trials in latency.values() for r in trials if name in r["samples"]}) == 1


def rows(v, name):
    return [r["samples"][name] for r in latency[v]]


def samples(v, name, key):
    if key in ("inputMs", "liveMs"):
        return [e[key] for r in rows(v, name) for e in r["edits"] if key in e]
    return [s[key] for s in rows(v, name)]


def ms(values):
    if not values:
        return "—"
    return f"{median(values):.0f} ({min(values):.0f}–{max(values):.0f})"


def edit(v, name, key):
    vals = samples(v, name, key)
    return f"{median(vals):.1f} / {max(vals):.1f}" if vals else "—"


def ready(v, name):
    return samples(v, name, "readyMs")


def delta(v, other, name):
    # Each trial uses the same shuffled document order in all variants.
    return median(a - b for a, b in zip(ready(v, name), ready(other, name)))


text = ["# Local Markdown: three paths through the same corpus",
        "", "Times are milliseconds. **Raw** is the parent build with the switch off; **base** is #2286 with the switch on; **stack** adds offline Mermaid. "
        "A separate control below uses production executables from before and after #2286 with default settings.",
        "", "## Opening a document",
        "", "Median (min–max) across six independent app processes per variant. "
        "The first short note after each launch is reported separately. The corpus opens are fresh tabs in a warmed app; "
        "the tests close each tab before opening the next. Ready requires the expected DOM, loaded image count (complete, nonzero intrinsic width), and source-disclosure/error counts. "
        "The two difference columns are medians of within-trial differences, not differences between best runs.",
        "", "| Fixture | Bytes / lines | Raw ready | Base ready | Δ base−raw | Stack text | Stack ready | Δ stack−base |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"]
for name in cases[:-3]:
    s = rows("base", name)[0]
    text.append(f"| {name} | {s['bytes']:,} / {s['lines']:,} | {ms(ready('raw', name))} | {ms(ready('base', name))} "
                f"| {delta('base','raw',name):+.0f} | {ms(samples('stack',name,'openMs'))} | {ms(ready('stack', name))} "
                f"| {delta('stack','base',name):+.0f} |")
text.extend(["", "First short note, app already launched and window ready (not launch time or a cold filesystem): " +
             "; ".join(f"**{v}** {ms([r['first']['readyMs'] for r in latency[v]])}" for v in variants) + ".",
             "", "## Editing and saving", "", "Native input is the synchronous Bench → focused NSTextView → reply time, including moving the insertion point. "
             "Live is measured from that same input request through the matching tail of the preview DOM and decoded images, including the 140 ms debounce. "
             "Three edits per file per trial (18 samples); Edit-mode entry and explicit Save have six samples. "
             "Median / maximum per column. The tests verified the disk was unchanged before Save and compared exact bytes after Save, including BOM/CRLF. "
             "Paused previews have no live update; raw has no document editor.", "",
             "| Fixture | Base Edit entry | Stack Edit entry | Base input | Stack input | Base live | Stack live | Base Save | Stack Save |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
for name in cases[:-3]:
    text.append("| " + name + " | " + " | ".join(edit(v, name, key) for key in
                ["editModeMs", "inputMs", "liveMs", "saveMs"] for v in ["base", "stack"]) + " |")
text.extend(["", "## Changing the diagram itself", "",
             "The last fence is open at EOF. In Edit, extend the flow with a valid edge, leave a second edge incomplete, then finish it. "
             "In the eight-fence case the other seven diagrams must stay decoded on the stack. Each row is six paired samples. "
             "Text is the first matching new source in the DOM (including the disclosure); ready additionally requires the correct decoded image count. "
             "The incomplete edge must fall back to source, and the repaired edge must render again.", "",
             "| Fences | Edit | Base source, median (range) | Stack input | Stack source | Stack ready | Stack PNGs |",
             "|---:|---|---:|---:|---:|---:|---:|"])
for n in ("1", "8"):
    for i, label in enumerate(["new edge", "incomplete edge", "repaired edge"]):
        b = [r["mutations"][n][i] for r in latency["base"]]
        s = [r["mutations"][n][i] for r in latency["stack"]]
        text.append(f"| {n} | {label} | {ms([e['readyMs'] for e in b])} | {ms([e['inputMs'] for e in s])} "
                    f"| {ms([e['sourceMs'] for e in s])} | {ms([e['readyMs'] for e in s])} | {s[0]['images']} |")
text.extend(["", "## Input that must not become an editor", "",
             "From the open request through the expected refusal and byte-for-byte disk check; no document model or focused editor. "
             "The raw control deliberately does not open these as plain documents.", "",
             "| Input | Bytes | Base, median (range) | Stack, median (range) |", "|---|---:|---:|---:|"])
for name in rejected:
    text.append(f"| {name} | {rows('base',name)[0]['bytes']:,} | {ms(samples('base',name,'rejectMs'))} | {ms(samples('stack',name,'rejectMs'))} |")
text.extend(["", "## CPU and physical footprint", "",
             "A separate experiment, three fresh processes per cell. Median sampled peak increase / settled increase in MiB above the same process’s empty window; "
             "CPU is observed user + system milliseconds from opening the fixture through 750 ms after its verified result. "
             "Samples sum Search and its responsible/descendant processes, including attributable WebContent, GPU and Networking. "
             "Approximately 25 ms between samples plus collection time: short-lived processes can be missed, and retained WebKit memory can outlive the worker. "
             "These are not system-wide measurements or peak allocation counters.", "",
             "| Fixture | Raw peak / settled | Base peak / settled | Stack peak / settled | Raw CPU | Base CPU | Stack CPU |",
             "|---|---:|---:|---:|---:|---:|---:|"])
for name in ["short", "large-log", "ten-diagrams"]:
    cost = {v: [files[f"cost-{name}-{v}-{i}"] for i in range(3)] for v in variants}
    def m(v, k):
        return median(r[k] for r in cost[v])
    memory = [f"{m(v,'peakExtraMiB'):.1f} / {m(v,'settledExtraMiB'):.1f}" for v in variants]
    cpu = [f"{m(v,'observedCpuMs'):.0f}" for v in variants]
    text.append("| " + name + " | " + " | ".join(memory + cpu) + " |")
text.extend(["", "## Unchanged default path against pre-feature Search", "",
             "Separate matched release builds; same normal `split/open` and `eval` verbs, file bytes, window size, and marker. "
             "No feature flag written. Four fresh processes per build, alternating build order; each first opens the same short note. "
             "Unlike the main corpus these builds do not include the DEBUG-only Markdown probe.", "",
             "| Fixture | Before #2286 | After #2286, default off |", "|---|---:|---:|"])
for name in ["first", "short", "readme", "prose", "large-log", "mixed-diagrams"]:
    text.append("| " + name + " | " + " | ".join(ms([files[f"control-{v}-{i}"]["samples"][name] for i in range(4)])
                                                  for v in ["main", "base"]) + " |")
text.extend(["", "See [method and commands](README.md), [machine-readable observations](samples.json.gz), and the "
             "[raw](raw.png), [base](base.png), and [stack](stack.png) captures of the same file."])
args.report.write_text("\n".join(text) + "\n")
if args.samples.is_dir():
    (args.report.parent / "samples.json.gz").write_bytes(gzip.compress(json.dumps(files, separators=(",", ":")).encode(), mtime=0))
