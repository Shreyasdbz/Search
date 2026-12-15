# Pinned folder colors

[Light and dark](comparison.png) · [Nested folders](nested.png) · [Who supplies the tint](ownership.png) · [Pixel checks](results/pixels.txt) · [XCTest](results/tests.txt)

323 of 324 tests passed. `SettingsIndexTests.testHalfAsLong` counted 113 rows with Advanced open against a budget of 112 both [on the original revision](results/base.txt) and on this branch. The folder command lives in the context menu and the explanatory text uses the existing `pins.folders` entry.

The hidden app probe passed [39/39 checks](results/picker.txt). Its [original expectation](results/base-picker.txt) omitted Bold, the fourth existing strength in `SpaceStrength.allCases`. The final commit updates just that Python probe; the app binary, Swift suites and captures are from `ab9c74bd`.

The captures are from the SwiftUI sidebar hosted in AppKit on macOS 27.2.1, arm64, Swift 6.4.2. The window is never ordered in. At 2× the 232 × 464 pt sidebar yields a 464 × 928 px PNG. `swatches.png` is a separate render of the shared swatch control with Green selected, not a capture of an open context menu.

## Reproduce on a Mac

From this evidence commit with the upstream and feature commits fetched:

```sh
proof="$PWD/review"
git worktree add --detach ../colors-base f1ac87d3620c82c4674bc672779a5e4fd3ecc5cc
git worktree add --detach ../colors-head 05dfdd73f12127016fc3660e57b48d7d3135d96e
cd ../colors-base
swift test --filter SettingsIndexTests/testHalfAsLong  # known failure, same on both
git apply "$proof/base.patch"
SNAPSHOT_DIR="$proof/base" swift test --filter PinFolderColumnTests/testFolderColorPictures
cd ../colors-head
swift test --filter 'PinFolderColumnTests|PinFoldersTests|LiveFoldersTests|ICloudSyncTests|SyncTests|SpacesExportTests|SettingsIndexTests|SettingsTransferTests|SpaceGradientTests|SpaceWashTests|SpaceLookPreviewTests|ChromeThemeTests|TabGroupDragOutTests|TabGroupDropTests|GroupPeekTests|ColumnCarryTests|FoldedColumnDragTests|IconColumnTests'
SEARCH_SIGN_IDENTITY=- ./build.sh debug
python3 Tests/space_gradient.py
git apply "$proof/head.patch"
SNAPSHOT_DIR="$proof/head" swift test --filter PinFolderColumnTests/testFolderColorPictures
cd "$proof"
uv run --no-project --with pillow python figures.py
```

`base.patch` and `head.patch` add just a capture fixture in the two worktrees. For the recorded suite run the head fixture was present and excluded with `--skip testFolderColorPictures`; running the suites before applying it selects the same tests. The fixture makes the same four folders on both builds before applying any colors. The news feed uses a fixed cached post. The screenshots in `head/` include Icons Only, Roomier tabs, High contrast text, a space swipe and the two folded states. Pixel checks depend on scale and macOS rendering; use the included originals to regenerate the plates independently of the Swift build.

## Check by hand

1. In the sidebar with pinned rows, make Travel with Timetable and Tickets, and Weekend with Museum map. Right-click Travel → **Color…** → Green. Open it again: Green is ringed.
2. Move Weekend into Travel. Choose Violet on Weekend, then None. Only the inner folder and its contents should switch back to green. Move Weekend to the top: it has no color of its own.
3. Give Weekend a color, then move it between spaces, fold it and reopen it. Check again after relaunching. Try the same with the sidebar on the right and in Icons Only.
4. Pick None on every top-level folder. The sidebar should return to its original appearance. Search Settings for both `folder color` and `folder colour`.

The iCloud tests relay records between two simulated Macs. They do not contact a real iCloud account. The scripted captures use the same model action as the menu; use the steps above to check pointer interaction.
