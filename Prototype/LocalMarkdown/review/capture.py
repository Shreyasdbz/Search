"""Capture real windows of the packaged DEBUG builds; run from each feature checkout."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path.cwd() / "Tests"))
import local_markdown as md

command = argparse.ArgumentParser(description=__doc__)
command.add_argument("variant", choices=["base", "stack"])
command.add_argument("out", type=Path)
args = command.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
md.sv.use(f"markdown-ui-review-{os.getpid()}")

SURVEY = """# Estuary survey

The crew measured three stations at **low tide**.

| Station | Depth | Bottom |
| --- | ---: | --- |
| Alder | 2.4 m | Gravel |
| Willow | 1.8 m | Sand |
| Heron | 3.1 m | Silt |

## Next pass

- [x] Check the gauges
- [ ] Repeat at dusk
"""

FIELD_PLAN = """# Estuary field plan

Start at Alder while the tide is still falling, then follow the eastern channel past the willow stand. Take a depth and temperature reading at each station before moving on, and mark any station you could not reach on the return walk.

## Station order

```text
Alder → Willow → Heron
```

Run the same route at dusk so the two sets of readings can be compared.
"""

def fence(source):
    return "```mermaid\n" + source + "\n```"

FLOW = "flowchart LR\nA[Draft] --> B[Review]\nB --> C[Publish]"
SEQUENCE = "sequenceDiagram\nWriter->>Editor: Draft\nEditor-->>Writer: Ready"
MALFORMED = "flowchart TD\nend"
PIE = 'pie title Release checks\n"Passed" : 8\n"Pending" : 2'
RELEASE = "# Release checklist\n\nThe draft goes through **review** before publication.\n\n" + fence(FLOW) + "\n"


def viewport(width, height, look="light"):
    md.bench("ui", look=look, sidebar=False)
    assert md.bench("resize", width=width, height=height, steps=1)["size"] == [width, height]


def wait(matches):
    sample = md.mounted("sample", matches, interval=.04)
    assert matches(sample), sample
    return sample


def shot(name, pixels):
    # Wait for tab/resize transitions to finish, independently of DOM readiness.
    time.sleep(.4)
    path = args.out / (name + ".png")
    reply = md.bench("picture", path=str(path.resolve()))
    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    return (name, pixels, reply["pixels"])


def enter_edit():
    assert md.probe("editing", on=True)["pressed"]
    wait(lambda s: s["focused"])


root = Path(md.sv.SUPPORT, "markdown-fixtures")
captures = []
try:
    md.sv.setup(**{"markdown.local": args.variant == "stack"})
    root.mkdir(parents=True)
    md.sv.launch()
    viewport(960, 550)
    if args.variant == "base":
        survey = root / "survey.md"
        survey.write_text(SURVEY)
        raw = md.opened(survey)
        wait(lambda s: s.get("dom", {}).get("scheme") == "file:" and "Repeat at dusk" in s["dom"]["tail"])
        captures.append(shot("survey-raw", ["Estuary survey", "Repeat at dusk"]))
        md.bench("split", action="close", id=raw)
        md.sv.setup(**{"markdown.local": True})
        root.mkdir(parents=True)
        survey.write_text(SURVEY)
        md.sv.launch()
        viewport(960, 550)
        survey_tab = md.opened(survey)
        wait(lambda s: s.get("dom", {}).get("rows") == 4)
        captures.append(shot("survey-preview", ["Estuary survey", "Next pass", "Repeat at dusk"]))
        assert md.probe("width")["pressed"]
        captures.append(shot("survey-full-width", ["Estuary survey", "Full Width"]))
        viewport(1110, 565)
        enter_edit()
        addition = "\nEvening sample: **13 °C**."
        md.probe("append", text=addition)
        wait(lambda s: s.get("dom", {}).get("tail", "").endswith("Evening sample: 13 °C."))
        captures.append(shot("survey-edit", ["Evening sample", "Edited", "Station"]))
        viewport(660, 500, "dark")
        wait(lambda s: s["focused"] and "dom" not in s)
        captures.append(shot("survey-narrow", ["Estuary survey", "Evening sample", "Edited"]))
        assert survey.read_text() == SURVEY
        md.probe("save")
        assert survey.read_text() == SURVEY + addition
        md.bench("split", action="close", id=survey_tab)

        plan = root / "field-plan.md"
        plan.write_text(FIELD_PLAN)
        viewport(1180, 540)
        plan_tab = md.opened(plan)
        for full, name in [(False, "plan-centered"), (True, "plan-full-width")]:
            if full:
                assert md.probe("width")["pressed"]
            page = md.mounted("page", lambda r: r.get("heading") == "Estuary field plan" and r.get("fullWidth") == full)
            assert page["fullWidth"] == full and abs(page["left"] - page["right"]) < 1
            assert abs(page["width"] - (1116 if full else 708)) < 1
            captures.append(shot(name, ["Estuary field plan", "Station order", "Willow"]))
        md.bench("split", action="close", id=plan_tab)

        note = root / "release.md"
        note.write_text(RELEASE)
        viewport(960, 500)
        md.opened(note)
        wait(lambda s: s.get("dom", {}).get("figures") == 1)
        captures.append(shot("release-source", ["Release checklist", "Mermaid diagram source", "flowchart LR"]))
    else:
        note = root / "release.md"
        note.write_text(RELEASE)
        viewport(960, 500)
        release_tab = md.opened(note)
        wait(lambda s: s.get("dom", {}).get("images") == 1)
        captures.append(shot("release-preview", ["Release checklist", "Draft", "Review", "Publish"]))
        viewport(1110, 500)
        enter_edit()
        wait(lambda s: s.get("dom", {}).get("images") == 1)
        captures.append(shot("release-edit", ["Release checklist", "flowchart LR", "Publish"]))
        md.bench("split", action="close", id=release_tab)
        for name, title, source, images, errors, size, look, words in [
            ("mixed-fallback", "Release handoff", "\n\n".join(map(fence, [MALFORMED, SEQUENCE])), 1, 1,
             (760, 705), "light", ["Release handoff", "Couldn’t render", "Writer", "Editor", "Ready"]),
            ("release-pie", "Release check results", fence(PIE), 1, 0,
             (760, 690), "light", ["Release check results", "Passed", "Pending", "80%"]),
        ]:
            path = root / (name + ".md")
            path.write_text(f"# {title}\n\n{source}\n")
            viewport(*size, look)
            tab = md.opened(path)
            wait(lambda s: s.get("dom", {}).get("images") == images and s["dom"]["errors"] == errors)
            captures.append(shot(name, words))
            md.bench("split", action="close", id=tab)
    result = {"sourceCommit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "binarySHA256": md.binary_sha256(), "captures": captures}
    (args.out / (args.variant + "-captures.json")).write_text(json.dumps(result, indent=2) + "\n")
finally:
    md.cleanup()
