# Colour below the last tab

[Before and after](comparison.png) · [Roomier, split and folded with selection](more.png) · [Settings](setting.png) · [Pixel counts](results/pixels.txt) · [XCTest](results/tests.txt)

Captured from `SideBar` and `SettingsPanel` in an offscreen AppKit window on macOS 27.2.1 (26B131), arm64, Swift 6.4.2. The sidebar is 232 × 400 pt at 2×, except for Icons Only. The plates use original pixels with headings added outside the crops.

## Reproduce

From a checkout of this evidence commit, with both revisions fetched, run the following in the repository root. Use separate worktrees so the capture helpers never enter the production patch.

```sh
proof="$PWD/review"
git worktree add --detach ../inset-before e023597e67b05a6685b80ef2303de7ce8fbd8356
git worktree add --detach ../inset-after f88dfeb52d9cf15a09968a949957143f8dc9b69e
cd ../inset-before
git apply "$proof/control.patch"
SNAPSHOT_DIR="$proof/base" swift test --filter 'TabGroupDragOutTests/testEvidenceAtRest|SettingsIndexTests/testHalfAsLong'
cd ../inset-after
swift test --filter 'TabGroupDragOutTests|TabGroupDropTests|SettingsIndexTests|SettingsTransferTests|SpaceWashTests|SpaceLookPreviewTests|GroupPeekTests|IconColumnTests|FoldedColumnDragTests|ColumnCarryTests|PinFolderColumnTests'
git apply "$proof/head.patch"
SNAPSHOT_DIR="$proof/head" swift test --filter 'TabGroupDragOutTests/testInsetCaptures'
cd "$proof"
uv run --no-project --with pillow python figures.py
```

Use the same system appearance for both runs. The control is the resting Travel fixture from the drag review. The capture on the fix reads the default before writing either switch value. The helpers run separately from the regression suites. The head capture used the same rendering code as `f88dfeb5`; the final geometry test was revised to read the hosted layout synchronously.

## Reading the measurements

- `figures.py` compares all RGBA channels, including alpha. The upstream and fresh-default captures match across 371,200 pixels. Plain groups and the icons-only column match between off and on.
- At x = 300 px, the first background pixel below Travel moves from y = 272 to 280 in light and dark mode. The eight new pixels match the heading's tint. The right strip occupies x = 436…443 at y = 244. Below Travel, the next block matches after shifting it down eight pixels.
- In `swipe.png` the sidebar is 8 pt into a space swipe. Translating the Travel crop back 16 px gives the same pixels as `dark-on.png`.
- With Travel folded and Weather selected, the heading and gap through the Weekend title (y = 104…199) match exactly. The full frames differ by 204 pixels outside that area. The hosted test also checks that the following row's position and total height stay fixed.
- Render timing, display scale and system fonts can affect pixel counts. The raw captures are in `base/` and `head/`.
