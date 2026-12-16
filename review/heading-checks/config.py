"""From a Search checkout with the PR commit: python3 /path/to/config.py

Build and run only in a temporary archive. Each variant has its own XCTest
process. No change to the system keyboard, screens, or checkout.
"""
from pathlib import Path
import os
import re
import subprocess as sp
import sys
import tempfile

REV = "f9718f780c9f9b38e284bd5dc4093b52184ae9c9"
LEGACY = "572cc29f0a04b8da78ae79f99b9f0f64229a4dbe"
HERE = Path(__file__).resolve().parent
GROUPS = "TabGroupDragOutTests"
HEADINGS = GROUPS + "/test(Heading|MovingAGroupFromItsHeading|OptionCopyingAFoldedGroupFromItsHeading|FoldedHeadingInTheIconColumnWithReducedMotion)"
MODES = {
    "control": (),
    "french": ("USE_AZERTY",),
    "zero": ("ZERO_DISPLAYS",),
    "combined": ("USE_AZERTY", "ZERO_DISPLAYS"),
    "combined-1x": ("USE_AZERTY", "ZERO_DISPLAYS", "ONE_X"),
}


def check(mode, text, rc, legacy=False):
    cases = re.findall(r"Test Case '-\[SearchTests.TabGroupDragOutTests (\w+)\]' (passed|failed|skipped)", text)
    downs = [line for line in text.splitlines() if line.startswith("CONFIG down ")]
    escapes = [line for line in text.splitlines() if line.startswith("CONFIG Escape ")]
    expected = 22 if legacy else (26 if mode == "combined" else 7)
    ok = (rc == 0 and len(cases) == len({name for name, result in cases}) == expected
          and all(result == "passed" for _, result in cases) and len(downs) >= 8)
    if "USE_AZERTY" in MODES[mode]:
        ok &= all("keys6,13=wz" in line for line in downs)
        ok &= bool(escapes) and all("code=53 typed=27 held=1" in line for line in escapes)
    if "ZERO_DISPLAYS" in MODES[mode]:
        ok &= all("screens=0 mainNil=true windowNil=true" in line for line in downs)
    if "ONE_X" in MODES[mode]:
        ok &= all("scale=1.0" in line for line in downs)
    print(mode, "PASS" if ok else "FAIL", len(cases), "cases,", len(downs), "presses", flush=True)
    for line in sorted(set(downs + escapes)):
        print(" ", line)
    if not ok:
        print("\n".join(line for line in text.splitlines() if "error:" in line or "failed (" in line)[-2000:])
    return ok


def run(root, mode, build, legacy=False):
    env = os.environ.copy()
    for key in MODES["combined-1x"]:
        env.pop(key, None)
    env.update({key: "1" for key in MODES[mode]})
    args = ["swift", "test", "--jobs", "6", "--filter", GROUPS if mode == "combined" else HEADINGS]
    if not build:
        args.append("--skip-build")
    proc = sp.run(args, cwd=root, env=env, stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
    return check(mode, proc.stdout, proc.returncode, legacy)


if __name__ == "__main__":
    legacy = "--legacy" in sys.argv
    modes = ["combined"] if legacy else list(MODES)
    with tempfile.TemporaryDirectory(prefix="search-2487-") as tmp:
        with sp.Popen(["git", "archive", LEGACY if legacy else REV], stdout=sp.PIPE) as archive:
            sp.run(["tar", "-xf", "-", "-C", tmp], stdin=archive.stdout, check=True)
            if archive.wait():
                raise SystemExit("Fetch the PR commit before running.")
        patch = "legacy-config.patch" if legacy else "config.patch"
        sp.run(["git", "apply", str(HERE / patch)], cwd=tmp, check=True)
        failed = [mode for index, mode in enumerate(modes) if not run(tmp, mode, index == 0, legacy)]
        if failed:
            raise SystemExit("Failed: " + ", ".join(failed))
