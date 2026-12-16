# Move a tab group or copy it with Option

**Heading tests updated:** [Results and rerun commands for `f9718f78`](heading-checks/). The pictures, capture patches and measurements on this page describe `572cc29f` against `f1ac87d3`.

Review materials for [Search #2487](https://github.com/driceroland/Search/pull/2487). The PR contains one feature commit. The fixtures, screenshots and composites live on this branch.

| Build | Raw frames | Test-only patch | Capture results |
| --- | --- | --- | --- |
| [Main at rebase, `f1ac87d3`](https://github.com/driceroland/Search/commit/f1ac87d3620c82c4674bc672779a5e4fd3ecc5cc) | [Before pickup](base/group-at-rest.png) | [base.patch](base.patch) | [1/1](results/base.tsv) |
| [PR head, `572cc29f`](https://github.com/Shreyasdbz/Search/commit/572cc29f0a04b8da78ae79f99b9f0f64229a4dbe) | [All stages](feature/) | [feature.patch](feature.patch) | [7/7](results/captures.tsv) |

## What to look for

- **[Move](move.png) · [slow replay](move.gif).** Start on Travel 12 pt from the top of the rows. Send 12 drag events to 195 pt. Release below Museum. Both Travel members move after Weekend, with Timetable still active. The replay includes the initial frame, drag events, the first sample after release, six settling samples and the final frame. Playback is slowed for inspection.
- **[Fold and copy](folded.png).** Fold Travel and Option-drag its heading from 66 to 8 pt. A folded group still shows the active tab, so the original shows Timetable while the inactive copy shows only the heading. The assertions check the hidden members too.
- **[Copy one tab](option.png) · [cancel](cancel.png).** Both paths go from 44 to 240 pt. Escape before mouse-up leaves the tab IDs unchanged. Release without Escape adds one loose tab.
- **[Top strip](strip.png) · [split identities](split.png) · [icons](icons.png).** The strip shows a horizontal pair copied intact. The diagram illustrates a separate vertical split test with example labels. It checks focus on the copied second pane and independent sizing. In icons-only mode the two headings trade places with Reduce Motion on.
- **[Ordinary](ordinary-drop.png) · [private](private-drop.png) · [existing pin](copy-pin.png).** Both Report fixtures use `https://example.org/report`, x = 80 pt, y = 174 → 14 pt relative to the listed rows. The ordinary drop adds a pin to Work. The private drop preserves both ordered ID lists. A listed pin copied into Docs keeps its original pin ID outside the folder.

## Measurements

Offscreen AppKit windows host the app’s SwiftUI views at 2×. The [figure script](figures.py) crops, adds captions and places the transparent strip over white. The app draws the insertion guides and copy badges. The split diagram is explanatory artwork.

[Pixel results](results/pixels.txt): the full 464 × 800 pre-drag buffers match in every RGBA channel. For each Report drag the script checks x = 250…419 px to the right of the label, y = 104…349 px. It counts rows where every pixel has blue > 200 and red < 100. Only the ordinary drag has a continuous guide (y = 218…221 px). The test verifies the resulting model independently of the image.

## Verification

**[225/225 tests in 23 suites](results/final.tsv)** on the unpatched PR head. `git diff --check` passed. Capture runs are separate and do not increase this count.

| Coverage | Passed |
| --- | ---: |
| Group gestures and placement | 25 |
| Pin folder rules and column | 48 |
| Pin dragging, stuck pins and pinned splits | 31 |
| Row carry, sidebar splits and merges, pair separation, multi-pane splits | 58 |
| Selection and moving picked tabs | 17 |
| Private windows, new private tabs and duplicate history | 16 |
| Option-click, folded and icon columns, peek, group close and window lookup | 30 |

[An earlier development run](results/matrix.tsv) passed 213/214. The icon-column test ended with one group instead of two. The final fixture gives the active row room to fit, locates the headings relative to the rendered tile, and checks both memberships as well as the final order. It passed in the final matrix and again during capture.

## Reproduce

Apple silicon, macOS 27.2.1, Swift 6.4.4. From a Search checkout, use fresh worktrees:

```sh
set -e
fork=https://github.com/Shreyasdbz/Search.git
git fetch "$fork" feature/group-drag-copy
git worktree add --detach ../drag-base f1ac87d3620c82c4674bc672779a5e4fd3ecc5cc
git worktree add --detach ../drag-feature 572cc29f0a04b8da78ae79f99b9f0f64229a4dbe
git fetch "$fork" evidence/drag-copy-rebased
git worktree add --detach ../drag-evidence FETCH_HEAD
evidence="$PWD/../drag-evidence/review"
out="$(mktemp -d)"

matrix='TabGroupDragOutTests|TabGroupDropTests|PinFolderColumnTests|PinFoldersTests|SidebarMergeTests|SidebarSplitDragTests|OptionClickTests|PinDragTests|RowCarryTests|PinStuckTests|FoldedColumnDragTests|GroupPeekTests|PairSeparateTests|IconColumnTests|MovePickedTests|TabSelectionTests|PinSplitTests|PrivateWindowTests|NewTabsPrivateTests|SplitManyTests|DuplicateTabHistoryTests|TabGroupWindowShimTests|GroupCrossClosesTests'
(cd ../drag-feature && git diff --check HEAD^ HEAD && swift test --filter "$matrix")

capture() (
  cd "../drag-$1"
  mkdir -p "$out/$1"
  git apply "$evidence/$1.patch"
  trap 'git apply -R "$evidence/$1.patch"' EXIT
  SNAPSHOT_DIR="$out/$1" swift test --filter "$2"
)
capture base 'TabGroupDragOutTests/testEvidenceAtRest'
capture feature 'TabGroupDragOutTests/test(MovingAndOption|OptionDraggingAMember|CopyAGroupInTheTop|FoldedHeadingInTheIcon)|PinFolderColumnTests/test(Evidence|AFolderIsMovedByDraggingItsHeading)'
(cd "$out" && uv run --no-project --with pillow python "$evidence/figures.py")
echo "$out"
```

Only use the capture patches with their listed filters. They add fixture names, frame sampling and a wider strip window for legibility. No application source is patched.
