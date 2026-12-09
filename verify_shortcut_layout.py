"""From the PR checkout: python3 /path/to/verify_shortcut_layout.py OUTPUT_DIR.

Requires build/Search.app and Pillow. Runs in a fresh, hidden probe. Reference
colors are from the four public PRs and the light appearance used for review.
"""
from pathlib import Path
import sys
import time

from PIL import Image, ImageChops

sys.path.insert(0, str(Path.cwd() / "Tests"))
import split_view as sv
from verify_rendered_tabs import BASE, PALETTES, SETTING, cmd, switch

OUT = Path(sys.argv[1]).resolve()


def picture(name, sidebar=False):
    time.sleep(0.5)
    path = OUT / f"{name}.png"
    cmd("picture", page=False, path=str(path))
    with Image.open(path) as full:
        area = (0, 0, 464, 650) if sidebar else (0, 0, full.width, 104)
        image = full.convert("RGB").crop(area)
    image.save(path)
    return image


def modifier(held=None):
    cmd("press", flagsOnly=True, code=59 if held == "ctrl" else 55,
        chars="", mods=[held] if held else [])


def has_all_states(image):
    colors = image.getcolors(image.width * image.height)
    for reference in PALETTES["light"]:
        if sum(count for count, rgb in colors
               if max(abs(a - b) for a, b in zip(rgb, reference)) <= 3) < 25:
            return False
    return True


def identical(first, second):
    return first.size == second.size and ImageChops.difference(first, second).getbbox() is None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sv.use("pr-shortcut-review")
    try:
        sv.setup(sidebar=False, splitView=True, **{"tabs.shortcuts": True, "tabs.address": False, SETTING: True})
        sv.launch()
        cmd("resize", width=1180, height=780, steps=1)
        cmd("ui", look="light")
        ids = []
        for page in ("2288", "2286", "1723/files", "2262"):
            url = f"{BASE}/pull/{page}"
            if ids:
                tab = sv.sp("open", url=url)["resultID"][:8].lower()
            else:
                tab = cmd("tabs")["tabs"][0]["id"]
                cmd("go", id=tab, url=url)
            ids.append(tab)
            assert cmd("wait", id=tab, seconds=25)["url"] == url

        resting = picture("command-released")
        modifier("cmd")
        numbered = picture("command-held")
        assert has_all_states(numbered) and not identical(resting, numbered)
        modifier()
        assert identical(resting, picture("command-released-again"))

        modifier("cmd")
        assert cmd("press", code=19, chars="2", mods=["cmd"], letgo=True)["active"] == ids[1]
        cmd("select", id=ids[-1])
        cmd("mute", id=ids[1])
        modifier("cmd")
        picture("command-muted")
        cmd("resize", width=760, height=740, steps=1)
        crowded = picture("command-narrow")
        switch(False)
        assert identical(crowded, picture("command-narrow-off")), "A badge or gap displaced a control"
        switch(True)
        modifier()
        cmd("resize", width=1180, height=780, steps=1)
        cmd("ui", address=True)
        assert has_all_states(picture("address"))
        cmd("ui", address=False, spaces=True, spacesOnCommand=True)
        modifier("ctrl")
        picture("control-held")
        assert cmd("press", code=19, chars="2", mods=["ctrl"], letgo=True)["active"] == ids[1]

        cmd("ui", spacesOnCommand=False, spaces=False, sidebar=True)
        modifier("cmd")
        assert has_all_states(picture("sidebar-numbers", sidebar=True))
        cmd("icons", on=True, opened=False)
        folded = picture("icons-only", sidebar=True)
        switch(False)
        assert identical(folded, picture("icons-only-off", sidebar=True))
        switch(True)
        cmd("icons", on=True, opened=True)
        assert has_all_states(picture("icons-opened", sidebar=True))
        cmd("icons", on=False, opened=False)
        cmd("ui", sidebar=False)
        sv.sp("pair", id=ids[1], **{"with": ids[0]}, side="right")
        modifier("cmd")
        picture("split-number")
        print("Passed modifier hold/release, both switching keys, cramped and icon-only pixel comparisons, "
              "address display, and both titled sidebar layouts.")
    finally:
        sv.finish()


if __name__ == "__main__":
    main()
