# Search PR #2324 — restart regression evidence

- `659f6d0c` → `75f3b80e`: matched builds and screenshots.
- `fresh_window_matrix.py`: **81 checks across 16 scenarios** passed on the PR. The older upstream base failed 13 matrix checks; the current base still reproduces the restart loss and passes the Continue control.
- **18 additional packaged app suites** passed.
- **315/316 targeted Swift tests** passed. The only failure, `SettingsIndexTests.testHalfAsLong` (XCTAssertLessThanOrEqual failed: ("114") is greater than ("112") - rows with Advanced open), also reproduces on the matching upstream base.

Coverage is local: Apple silicon on macOS 27.2.1, isolated packaged Search builds, localhost fixtures, and synthetic stale/missing save files. Two-Mac iCloud sync, Intel, macOS 14 runtime, and a system-wide restart were not exercised. The unfiltered Swift suite did not complete within the run limit on the initial pair.

## What to look at

The same two-window fixture saves *Trip planning* with *Train tickets* and
*Itinerary*, plus a loose tab outside the group. After a fresh restart, upstream
opens one window; the PR side opens the second with both grouped tabs and a
New Tab in front. The loose tab is gone. Full captures and matching crops are
supplied. Nothing was captured from a personal browser window.

## Reproduce

In a checkout of the commit to test, run `./build.sh debug`. Then:

```sh
python3 Tests/fresh_window.py
python3 Tests/fresh_window_matrix.py
# From the Search checkout, with the evidence folder outside the repo:
PYTHONPATH="$PWD/Tests" python3 /path/to/evidence/capture.py /path/to/output sidebar
```

Run `capture.py` with `strip` for the tabs-across-the-top view. `results.json`
lists the named app probes. The matrix script accepts case names as arguments
for focused replays; both full runs and subsets use the same isolated harness.

The `stale-profile` and `stale-mirror` fixtures deliberately edit one saved
copy after a clean quit to simulate a partially updated session. The first PR
version failed those controls and also lost a pin-only file owner and the
loose-only head of a merged window. The revised code passes all four paths.
