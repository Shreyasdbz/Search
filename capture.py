"""Capture Search's own window drawing from a hidden, isolated test world."""
import json
import sys
import time
from pathlib import Path

import split_view as sv

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
layout = sys.argv[2]
sv.use(f"fresh-review-{layout}")


def command(kind, window=1, **fields):
    return sv.cmd({"do": kind, "window": window, **fields})


def tab(window, path, title=None):
    item = sv.sp("open", window=window, url=f"{sv.BASE}/{path}")["resultID"]
    if title:
        sv.sp("name", window=window, id=item, name=title)
    return item


def picture(name, window):
    time.sleep(0.5)
    return command("picture", window, path=str(out / f"{name}.png"), page=False)


try:
    sv.setup(sidebar=layout == "sidebar", **{"start.fresh": True, "news.note": False, "home.theme": False})
    sv.launch()
    command("window")
    reference = tab(1, "reference", "Start here")
    command("pin", id=reference)
    command("windows", action="frame", n=1, frame=[160, 130, 1040, 670])
    command("windows", action="new")
    command("windows", action="frame", n=2, frame=[160, 130, 1040, 670])
    a = tab(2, "train-tickets", "Train tickets")
    b = tab(2, "itinerary", "Itinerary")
    tab(2, "loose")
    command("group", 2, id=a, new=True, name="Trip planning")
    command("group", 2, id=b, name="Trip planning")
    command("group", 2, name="Trip planning", colour=2)
    sv.sp("newTab", window=2)
    before = command("group", 2)["groups"]
    before_img = picture("before-quitting", 2)
    sv.quit()
    records = json.loads(Path(sv.SUPPORT, "windows.json").read_text())
    sv.launch()
    command("window")
    after = command("windows")["windows"]
    n = 2 if len(after) > 1 else 1
    after_groups = command("group", n)["groups"]
    after_img = picture("after-relaunch", n)
    assert before[0]["name"] == "Trip planning" and len(before[0]["tabs"]) == 2
    assert len(records) == 2 and any(shape["groups"] for shape in records[1]["rows"].values())
    (out / "captures.json").write_text(json.dumps({
        "layout": layout,
        "groups_before": [group["name"] for group in before],
        "windows_saved": len(records),
        "windows_after": len(after),
        "groups_after": [group["name"] for group in after_groups],
        "before_pixels": before_img["pixels"],
        "after_pixels": after_img["pixels"],
    }, indent=2) + "\n")
    print((out / "captures.json").read_text())
finally:
    sv.finish()
