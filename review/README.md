# Where the drop lands

Evidence for [#2401](https://github.com/driceroland/Search/pull/2401) and [#2487](https://github.com/driceroland/Search/pull/2487). This directory contains the **split** builds. The files one level up are from the earlier combined PR.

| Build | Captures | Test-only patch |
|---|---|---|
| `e023597e` upstream | [Control](control/) | [control.patch](control.patch) |
| `034241c1` preview | [Fix](fix/) | [fix.patch](fix.patch) |
| `ed20bbe3` group drag and copy | [Feature](feature/) | [feature.patch](feature.patch) |

The fix pictures were taken at `0c1bc219`. The only change through `034241c1` is in `OptionClickTests.swift`, outside the capture fixtures. The application sources and the captured tests are the same. The feature tree is identical to `65bd7bc3`, with the Option-click fixture now in its parent.

## What to compare

- **Same mouse path.** Start Tickets at x = 70 pt, y = 44 pt from the top of the rows, then send 12 evenly spaced drag events to (14, 73) and release. Check the [control](control/gutter-released.png) and [fix](fix/gutter-released.png). Both show Tickets second. Only on the fix is the second row outside Travel. The tests check membership independently of the images.
- **No change at rest.** Compare the full 464 × 800 RGBA buffers before pickup, both for the five-tab gutter case and for Travel and Weekend with Timetable selected. `figures.py` counts a pixel if any channel differs.
- **Folder edge and centre.** The edge test drops Docs 3 pt below the top of Work. The nesting test drops Home 4 pt below the middle of Work. The test checks both the sibling order and the new parent ID.
- **Change direction.** The intermediate frames are taken on the same drag. Compare [the loose position](fix/reverse-220.png), [the position inside Weekend](fix/reverse-120.png) and [the result](fix/reverse-release.png).
- **Move or copy.** The [slow replay](move.gif) uses 12 drag events, mouse-up and six settling samples, with extra time to read each stage. It is not a frame-rate or latency measurement. See the [original frames](feature/) for the rendered labels, plus badges, split ticks and icons-only column.

- **Private and ordinary.** Both fixtures drag `https://example.org/report` at x = 80 pt from y = 174 pt to y = 14 pt relative to the listed rows, with Option held. Compare the [ordinary](feature/ordinary.png) and [private](feature/private.png) frames. The image check looks for an uninterrupted blue line to the right of the floating label. The ordinary drop adds one tab and one pin under Work. The private drop preserves both ID lists exactly. Neither original becomes pinned.

The original PNGs are offscreen AppKit windows hosting Search’s SwiftUI views. `figures.py` adds the orange release circles, crops the images and arranges them. The top-strip montage uses a dark backing for transparent pixels. All insertion lines come from Search.

## Test results

| Unmodified branch | Tab groups¹ | Pin folders² | Other 10 suites | Total |
|---|---:|---:|---:|---:|
| [Preview `034241c1`](results/fix-final.tsv) | 13 | 40 | 83 | 136/136 |
| [Heading and copy `ed20bbe3`](results/feature-final.tsv) | 18 | 42 | 83 | 143/143 |

¹ `TabGroupDragOutTests` and `TabGroupDropTests`. ² `PinFolderColumnTests` and `PinFoldersTests`.

The other suites exercise pin drag and cancellation, Option-click, split and merge, pair separation, row carry and tear-off, the folded column, icons and group peek. Counts are per run, not cumulative.

**Earlier runs.** On `0c1bc219`, [seven suites passed](results/fix2401.tsv) but [four Option-click tests failed](results/fix-matrix.tsv) in the wider run. [Running icons before Option-click](results/fix-order.tsv) reproduced the first failure. With the existing session still present, the first Option-click fixture had eight tabs instead of four. `034241c1` moves the fresh-session setup into the first PR and asserts the starting count and absence of splits.

On `65bd7bc3`, the [three core suites](results/core2401.tsv) passed; a [different 14-suite selection](results/feature2401.tsv) had intermittent failures in pin cancellation and sidebar split dragging. A top-strip drag-out also failed on a separate rerun. Those cases passed in the final matrix. The fixture change concerns Option-click only.

**Captures, counted separately:** [2 control](results/control.tsv), [8 fix](results/fix.tsv), [7 feature](results/feature-shots.tsv). These use the test patches, not extra product changes.

## Reproduce

Apple silicon, macOS 27.2.1, Swift 6.4.2. Run from a Search checkout with the three commits available. First check the unmodified heads; the capture patches are separate, so capture cases don’t inflate the test totals.

```sh
git fetch https://github.com/Shreyasdbz/Search.git feature/sidebar-drag-targets feature/group-drag-copy
git fetch https://github.com/Shreyasdbz/Search.git evidence/drag-review-dec14
git worktree add --detach ../drag-control e023597e
git worktree add --detach ../drag-fix 034241c1
git worktree add --detach ../drag-feature ed20bbe3
git worktree add --detach ../drag-evidence FETCH_HEAD

matrix='TabGroupDragOutTests|TabGroupDropTests|PinFolderColumnTests|PinFoldersTests|SidebarMergeTests|SidebarSplitDragTests|OptionClickTests|PinDragTests|RowCarryTests|PinStuckTests|FoldedColumnDragTests|GroupPeekTests|PairSeparateTests|IconColumnTests'
(cd ../drag-fix && swift test --filter "$matrix")
(cd ../drag-feature && swift test --filter "$matrix")

evidence="$PWD/../drag-evidence/review"
out="$(mktemp -d)"
capture() (
  set -e
  cd "../drag-$1"
  git apply "$evidence/$1.patch"
  mkdir -p "$out/$1"
  SNAPSHOT_DIR="$out/$1" swift test --filter "$2"
)
capture control 'TabGroupDragOutTests/testEvidence'
capture fix 'TabGroupDragOutTests/test(Evidence|SidebarDrag|ReversingOver|GutterGuide|TopStripDrag)|PinFolderColumnTests/testAFolderIsMovedByDraggingItsHeading'
capture feature 'TabGroupDragOutTests/test(MovingAndOption|OptionDraggingAMember|CopyAGroupInTheTop|FoldedHeadingInTheIcon)|PinFolderColumnTests/test(Evidence|AFolderIsMovedByDraggingItsHeading)'
(cd "$out" && uv run --no-project --with pillow python "$evidence/figures.py")
```

The patches are for capturing only. For instance, the wider top-strip window makes the split readable and changes the coordinates of other tests. Use the filters shown above. No application code is patched.
