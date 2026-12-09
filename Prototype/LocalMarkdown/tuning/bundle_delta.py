"""Compare two signed Search.app bundles. Optional review budgets are in bytes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def inspect(app, folder):
    subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
    files = {}
    for path in app.rglob("*"):
        if path.is_symlink():
            data = os.fsencode(os.readlink(path))
        elif path.is_file():
            data = path.read_bytes()
        else:
            continue
        files[path.relative_to(app).as_posix()] = (len(data), hashlib.sha256(data).hexdigest())
    archive = Path(folder, "Search.zip")
    subprocess.run(["ditto", "-c", "-k", "--norsrc", "--noextattr", "--noacl", "--keepParent", app, archive], check=True)
    binary = app / "Contents/MacOS/Search"
    links = subprocess.check_output(["otool", "-L", binary], text=True).splitlines()[1:]
    return files, {"appBytes": sum(n for n, _ in files.values()), "zipBytes": archive.stat().st_size,
                   "signedExecutableBytes": binary.stat().st_size,
                   "arch": subprocess.check_output(["lipo", "-archs", binary], text=True).strip(),
                   "linked": sorted({line.strip().split(" (compatibility version")[0] for line in links})}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before", type=Path)
    cli.add_argument("after", type=Path)
    cli.add_argument("--max-app-growth", type=int)
    cli.add_argument("--max-zip-growth", type=int)
    cli.add_argument("--no-new-linked-libraries", action="store_true")
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
        a, before = inspect(args.before, first)
        b, after = inspect(args.after, second)
    if before["arch"] != after["arch"] or args.before.name != args.after.name:
        cli.error("Compare bundles of the same architecture and basename.")
    keys = ("appBytes", "zipBytes", "signedExecutableBytes")
    delta = {k: after[k] - before[k] for k in keys}
    new_links = sorted(set(after["linked"]) - set(before["linked"]))
    report = {"before": {k: v for k, v in before.items() if k != "linked"},
              "after": {k: v for k, v in after.items() if k != "linked"},
              "delta": delta, "linkedAdded": new_links,
              "linkedRemoved": sorted(set(before["linked"]) - set(after["linked"])),
              "changedEntries": {k: {"before": a.get(k, (0,))[0], "after": b.get(k, (0,))[0]}
                                 for k in sorted(a.keys() | b.keys()) if a.get(k) != b.get(k)}}
    print(json.dumps(report, indent=2))
    if ((args.max_app_growth is not None and delta["appBytes"] > args.max_app_growth)
        or (args.max_zip_growth is not None and delta["zipBytes"] > args.max_zip_growth)
        or (args.no_new_linked_libraries and new_links)):
        raise SystemExit("Bundle exceeded the requested comparison budget.")


if __name__ == "__main__":
    main()
