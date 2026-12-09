"""Capture the packaged app using Tests/split_view.py's isolated probe.

Run from the feature checkout: python3 verify_rendered_tabs.py OUTPUT_DIRECTORY
Requires build/Search.app and Pillow for *reading screenshots*. The four public
pages below were open, draft, merged and closed respectively on 2026-12-09.
"""
from pathlib import Path
import sys
import time

from PIL import Image

sys.path.insert(0, str(Path.cwd() / "Tests"))
import split_view as sv

OUT = Path(sys.argv[1]).resolve()
BASE = "https://github.com/driceroland/Search"
PAGES = [f"{BASE}/pull/2288", "https://github.com/primer/react/pull/8993",
         f"{BASE}/pull/1723/files", f"{BASE}/pull/2262"]
SETTING = "tabs.pullRequestStatus"
STATES = ["open", "draft", "merged", "closed"]
# Interior stroke colors sampled in Search's light and dark PNGs on this Mac.
PALETTES = {
    "light": [(61, 125, 63), (91, 99, 109), (123, 82, 215), (192, 55, 55)],
    "dark": [(100, 183, 93), (146, 152, 160), (164, 127, 241), (229, 94, 81)],
}


def cmd(action, **fields):
    return sv.cmd({"do": action, **fields})


def switch(on):
    assert cmd("settings", set=SETTING, value=on)["values"][SETTING] == on


def strip(name, ids, expected, look="light"):
    path = OUT / f"{name}.png"
    geometry = cmd("strip", path=str(path), width=1150, appearance=look)
    image = Image.open(path).convert("RGB")
    scale = image.width / 1150
    observed = []
    for tab in ids:
        left, right = geometry["items"][tab]
        # Exclude the leading favicon and trailing slot reserved for controls.
        area = image.crop((round((left + 30) * scale), 0,
                           round((right - 16) * scale), image.height))
        colors = area.getcolors(maxcolors=area.width * area.height)
        found = []
        for state, rgb in zip(STATES, PALETTES[look]):
            pixels = sum(n for n, c in colors if max(abs(a - b) for a, b in zip(c, rgb)) <= 3)
            if pixels >= 25:
                found.append(state)
        observed.append(found)
    wanted = [[state] if state else [] for state in expected]
    assert observed == wanted, (name, observed, wanted)
    print(f"{name}: {observed}", flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sv.use("pr-status-render-proof")
    try:
        sv.setup(sidebar=False, **{"tabs.address": False})
        sv.launch()
        assert not cmd("settings")["values"][SETTING]
        ids = []
        for url in PAGES:
            if not ids:
                tab = cmd("tabs")["tabs"][0]["id"]
                cmd("go", id=tab, url=url)
            else:
                tab = sv.sp("open", url=url)["resultID"][:8].lower()
            ids.append(tab)
            assert cmd("wait", id=tab, seconds=25)["url"] == url
        strip("default-off", ids, [None] * 4)
        switch(True)
        strip("live-light", ids, STATES)
        strip("live-dark", ids, STATES, "dark")
        switch(False)
        strip("disabled", ids, [None] * 4)
        switch(True)
        tab = ids[0]
        sv.ev(tab, """document.querySelector('a[data-telemetry-action="pull_requests.navigation.commits"]').click(); true""")
        deadline = time.monotonic() + 15
        while not sv.ev(tab, "location.pathname.endsWith('/commits')"):
            if time.monotonic() > deadline:
                raise AssertionError("Commits link did not navigate")
            time.sleep(0.1)
        cmd("wait", id=tab, seconds=25)
        strip("live-commits", ids, STATES)

        # Change only this probe's DOM. Nothing is sent to GitHub. Turn the
        # feature on again so it reads the staged label, then reload normally.
        switch(False)
        sv.ev(tab, """document.querySelector('[data-component="PageHeader.Description"] [data-status]').dataset.status = 'pullClosed'""")
        switch(True)
        strip("fixture-closed", ids, ["closed", *STATES[1:]])
        before = sv.ev(tab, "performance.timeOrigin")
        cmd("devmode", id=tab, reload=True)
        cmd("wait", id=tab, seconds=25)
        assert sv.ev(tab, "performance.timeOrigin") != before, "same document after reload"
        strip("after-refresh", ids, STATES)

        cmd("go", id=tab, url=BASE)
        assert cmd("wait", id=tab, seconds=25)["url"] == BASE
        strip("non-pr", ids, [None, *STATES[1:]])
    finally:
        sv.finish()


if __name__ == "__main__":
    main()
