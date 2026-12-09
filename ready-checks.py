"""PR #2324 draft-exit probes, run using the checkout's split_view harness."""
import json
import os
import signal
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

import fresh_window_matrix as matrix
import split_view as sv

action, open_tab, groups, state, windows = (matrix.action, matrix.open_tab, matrix.groups, matrix.state, matrix.windows)
make_group, set_pref, restart, url = matrix.make_group, matrix.set_pref, matrix.restart, matrix.url
app = sv.APP


def check(t, label, condition, detail=""):
    t.ok(label, condition, detail)
    if not condition:
        raise AssertionError(label)


def direct_link(t):
    sv.setup(**{"links.little": False})
    sv.launch()
    windows(action="new")
    a = open_tab(2, "link-group")
    open_tab(2, "previous-loose")
    saved = make_group(2, "Link launch", a, folded=True)
    restart(True, link=url("new-external-link"))
    live = windows()
    check(t, "cold external link opens once in a browser tab",
          sum(w["tabs"].count(url("new-external-link")) for w in live) == 1, live)
    check(t, "the cold link launch restores the second window and its original group",
          len(live) == 2 and groups(2) == saved, live)
    check(t, "the old loose tab was left behind", not any(url("previous-loose") in w["tabs"] for w in live))
    restart(True)
    live = windows()
    check(t, "another fresh start keeps the group but leaves the external link behind",
          len(live) == 2 and groups(2) == saved and not any(url("new-external-link") in w["tabs"] for w in live), live)


def features_off(t):
    sv.setup(spaces=True, splitView=True)
    sv.launch()
    action("space", action="new", name="Work")
    action("space", action="go", index=1)
    windows(action="new")
    action("space", 2, action="go", index=2)
    a, b = (open_tab(2, name) for name in ("feature-a", "feature-b"))
    pair = sv.sp("pair", window=2, id=b, **{"with": a}, side="right")["splits"][0]
    sv.sp("fraction", window=2, split=pair["id"], fraction=0.35)
    saved = make_group(2, "Features toggled", a)
    sv.quit()
    set_pref("start.fresh", True)
    set_pref("spaces", False)
    sv.launch()
    sv.sp("enabled", window=2, on=False)
    live = windows()
    check(t, "while Spaces and Split View are off both windows start at home with no visible split",
          len(live) == 2 and live[1]["space"] == "Personal" and not state(2)["enabled"]
          and matrix.on_blank(2), live)
    sv.quit()
    set_pref("spaces", True)
    sv.launch()
    action("space", 2, action="go", index=2)
    check(t, "re-enabling Spaces brings back the preserved group", groups(2) == saved, groups(2))
    splits = state(2)["splits"]
    check(t, "the same split and its divider come back after re-enabling Split View",
          len(splits) == 1 and len(splits[0]["tabs"]) == 2 and abs(splits[0]["fraction"] - .35) < .01, splits)


def recover(t):
    sv.setup(spaces=True)
    sv.launch()
    profile = action("profile", action="new", name="Office")
    action("profile", action="window", name="Office")
    a = open_tab(2, "file-backed")
    open_tab(2, "loose-file")
    file_group = make_group(2, "Profile file", a)
    windows(action="front", n=1)
    windows(action="new")
    b = open_tab(3, "window-backed")
    open_tab(3, "loose-window")
    window_group = make_group(3, "Window file", b)
    sv.quit()
    names = ["windows.json", f"session-{profile['home']}.json"]
    for name in names:
        backup = Path(sv.SUPPORT, "Backups", "latest", name)
        live_file = Path(sv.SUPPORT, name)
        check(t, f"{name} has a real quit-time backup",
              json.loads(backup.read_text()) == json.loads(live_file.read_text()))
        live_file.write_text("{ incomplete")
    set_pref("start.fresh", True)
    sv.launch()
    live = windows()
    check(t, "a fresh start recovers both damaged files without reviving loose tabs",
          len(live) == 3 and groups(2) == file_group and groups(3) == window_group
          and not any(url("loose-file") in w["tabs"] or url("loose-window") in w["tabs"] for w in live), live)
    for name in names:
        check(t, f"sets aside the unreadable {name}", any(Path(sv.SUPPORT).glob(f"{name[:-5]}.unreadable-*.json")))


def interrupted_save(t):
    sv.setup(spaces=True)
    sv.launch()
    profile = action("profile", action="new", name="Office")
    action("profile", action="window", name="Office")
    a = open_tab(2, "interrupted-save")
    saved = make_group(2, "Earlier", a, folded=True)
    sv.quit()
    sv.launch()
    # The colour menu writes the profile's session file synchronously.
    changed = action("group", 2, name="Earlier", colour=4)["groups"]
    saved[0]["colour"] = changed[0]["colour"]
    path = Path(sv.SUPPORT, "windows.json")
    old_group = json.loads(path.read_text())[1]["rows"][profile["home"]]["groups"][0]
    current = sv.session(profile["home"])["groups"][0]
    check(t, "the live app produced different window and profile snapshots",
          old_group["colour"] == 2 and current["colour"] == 4, (old_group, current))
    pids = sv.pids()
    check(t, "only this isolated probe's PID owns its socket", len(pids) == 1 and set(pids) <= sv.holding())
    os.kill(int(pids[0]), signal.SIGKILL)
    until = time.monotonic() + 5
    while sv.pids() and time.monotonic() < until:
        time.sleep(.1)
    check(t, "the isolated app exited without the quit handler", not sv.pids())
    set_pref("start.fresh", True)
    sv.launch()
    check(t, "after abrupt termination the newer property survives in memory and on disk",
          len(windows()) == 2 and groups(2) == saved
          and sv.session(profile["home"])["groups"][0]["colour"] == 4, groups(2))


def upgrade(t, old_app):
    sv.setup()
    sv.APP = old_app
    sv.launch()
    windows(action="new")
    a, b = (open_tab(2, name) for name in ("older-a", "older-b"))
    open_tab(2, "old-loose")
    saved = make_group(2, "Saved by 1.0.27", a, b, folded=True)
    sv.quit()
    check(t, "stock 1.0.27 wrote the additional window", len(json.loads(Path(sv.SUPPORT, "windows.json").read_text())) == 2)
    set_pref("start.fresh", True)
    sv.APP = app
    sv.launch()
    live = windows()
    check(t, "the new build restores old group metadata, member order and a blank active tab",
          len(live) == 2 and groups(2) == saved and url("old-loose") not in live[1]["tabs"]
          and matrix.on_blank(2), live)


def page_types(t):
    sv.setup()
    sv.launch()
    windows(action="new")
    file = Path(sv.SUPPORT, "résumé.html")
    file.write_text("<!doctype html><title>Timeline</title><p>Local page</p>")
    addresses = [file.as_uri(), "search://history"]
    a, b = (sv.sp("open", window=2, url=address)["resultID"] for address in addresses)
    make_group(2, "Reference pages", a, b)

    def members():
        tabs = {row["id"]: row["internal"] or row["url"] for row in state(2)["tabs"]}
        return action("group", 2)["groups"], tabs

    def match(group, tabs):
        local, history = (tabs[tab] for tab in group["tabs"])
        parsed = urlparse(local)
        return parsed.scheme == "file" and Path(unquote(parsed.path)).samefile(file) and history == addresses[1]

    expected, tabs = members()
    check(t, "the original group contains a local file and Search's History page",
          match(expected[0], tabs), expected)
    restart(True)
    actual, tabs = members()
    check(t, "both saved page types restore in the same group",
          len(windows()) == 2 and actual[0]["id"] == expected[0]["id"] and match(actual[0], tabs), actual)
    hold = state(2)["tabs"]
    check(t, "History remains a native Search page",
          any(tab.get("internal") == "search://history" for tab in hold))


def mixed_mirrored_checkpoints(t, closed):
    sv.setup(**{"tabs.mirror": True})
    sv.launch()
    windows(action="new")
    anchor = open_tab(1, "shared-anchor")
    url_path = "closed-before-crash" if closed else "new-before-crash"
    if closed:
        target = open_tab(1, url_path)
        make_group(1, "Shared", anchor, target)
        check(t, "before close, both windows contain the grouped target",
              all(url(url_path) in w["tabs"] for w in windows()), [groups(1), groups(2)])
    else:
        make_group(1, "Shared", anchor)
    sv.quit()
    primary = Path(sv.SUPPORT, "session.json")
    other = Path(sv.SUPPORT, "windows.json")
    earlier = (primary.read_bytes(), other.read_bytes())
    sv.launch()
    if closed:
        target = next(tab["id"] for tab in state(1)["tabs"] if tab["url"] == url(url_path))
        sv.sp("close", window=1, id=target)
        check(t, "both windows applied the close before taking the second snapshot",
              not any(url(url_path) in w["tabs"] for w in windows()), [groups(1), groups(2)])
    else:
        target = open_tab(2, url_path)
        action("group", 2, id=target, name="Shared")
    sv.quit()
    # Two valid snapshots from real user operations, combined at the
    # boundary where only one of the two files reached disk.
    if closed:
        other.write_bytes(earlier[1])
    else:
        primary.write_bytes(earlier[0])
    main_tabs = json.loads(primary.read_text())["tabs"]
    secondary_tabs = [tab for row in json.loads(other.read_text())[1]["rows"].values() for tab in row["tabs"]]
    contains = lambda tabs: any(tab["url"] == url(url_path) for tab in tabs)
    check(t, "interrupted snapshot has the tab only in its secondary row",
          not contains(main_tabs) and contains(secondary_tabs), (contains(main_tabs), contains(secondary_tabs)))
    set_pref("start.fresh", True)
    sv.launch()
    live = windows()
    check(t, "both windows qualify through the shared anchor", len(live) == 2
          and all(url("shared-anchor") in w["tabs"] for w in live))
    observed = [w["tabs"].count(url(url_path)) for w in live]
    print(f"  observed {'closed' if closed else 'new'} twin copies after the mixed checkpoint: {observed}")
    check(t, "the secondary-only durable copy can be recovered without duplicates", observed == [1, 1], live)


if __name__ == "__main__":
    cases = {"direct-link": direct_link, "features-off": features_off, "recover": recover, "abrupt": interrupted_save,
             "upgrade": lambda t: upgrade(t, os.environ["SEARCH_2324_OLD_APP"]), "page-types": page_types,
             "mixed-closed-twin": lambda t: mixed_mirrored_checkpoints(t, True),
             "mixed-new-twin": lambda t: mixed_mirrored_checkpoints(t, False)}
    t = sv.T()
    for name in sys.argv[1:] or cases:
        sv.use(f"ready-{name}")
        print(f"— {name}", flush=True)
        try:
            cases[name](t)
        finally:
            sv.finish()
            sv.APP = app
    t.done()
    sys.exit(int(bool(t.failed)))
