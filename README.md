# Where a dragged tab will land

Review captures for [Search #2401](https://github.com/driceroland/Search/pull/2401). [Original PNGs](captures/) are offscreen AppKit windows hosting the real Search sidebar and tab strip on macOS 27.2.1. Orange boxes, the two pointer-position circles and captions were added after capture. Blue marks, floating labels, plus badges and colour washes were drawn by Search. The top strip’s unpainted area is shown on white in the annotated crops; the original PNGs retain their alpha channel.

| Try it | Follow in the capture |
|---|---|
| [Move Travel](move.png) · [replay](move-travel.gif) · [mouse-up and settling](settle.png) | The line crosses Weekend before the groups change places. The GIF uses sampled frames with extra time to read each stage; it isn’t a real-time performance recording. |
| [Same pointer path on both builds](gutter.png) | Start at x=70 pt, 44 pt below the rows’ origin; release at x=14 pt, 73 pt below the origin. The circles mark the identical release position. Compare the colour behind Tickets and its indentation. |
| [Same selected tab](inset.png) | Green remains below Timetable on the PR. The test window is rendered at 2×; the new 4 pt inset is 8 image pixels. |
| [Change your mind](reverse.png) · [reorder within Travel](within.png) | Watch which edge the last guide occupies before release. |
| [Copy one tab](tab-copy.png) · [cancel](escape.png) · [move a loose tab back in](back-in.png) | The plus belongs to the lifted copy preview. After Escape there is no extra tab. |
| [Copy a folded group](group-copy.png) · [copy a group with a split](strip.png) | The new heading has its own group. The test also checks the copied members and split IDs, which aren’t visible in a screenshot. |
| [Nest Home](folders.png) · [place Docs before Work](folder-edge.png) · [copy a pin into Docs](pin-copy.png) | Read the line against the parent heading. Compare the landed indentation. |
| [Icons only, Reduce Motion](icons.png) | The folded T moves below W and stays folded. |

## Reproduce on macOS

The capture patches change only XCTest fixtures: readable tab and group names, additional snapshots at mouse events, one wider top-strip window and matched gutter gestures. Application sources are the exact commits linked below. Each command uses an isolated worktree; start in a Search checkout with both commits available.

```sh
# Absolute path to a checkout of this evidence branch.
evidence=/path/to/sidebar-drag-evidence

git worktree add --detach ../drag-base 258ef5bfd05bcf4040fef0c6c258e0f8a5ee3333
git -C ../drag-base apply "$evidence/base-capture.patch"
mkdir -p ../drag-base/shots
(cd ../drag-base && SNAPSHOT_DIR="$PWD/shots" swift test \
  --filter 'TabGroupDragOutTests/testEvidence')

git worktree add --detach ../drag-pr 3c317a89397a442be96a4584bf283d732ba73ae0
git -C ../drag-pr apply "$evidence/pr-capture.patch"
mkdir -p ../drag-pr/shots
(cd ../drag-pr && SNAPSHOT_DIR="$PWD/shots" swift test \
  --filter 'TabGroupDragOutTests/test(Evidence|GutterGuide|MovingAndOption|OptionDraggingAMember|ReversingOver|CopyAGroupInTheTop|FoldedHeadingInTheIcon)|PinFolderColumnTests/testAFolderIsMovedByDraggingItsHeading')
```

The unmodified [PR](https://github.com/Shreyasdbz/Search/commit/3c317a89397a442be96a4584bf283d732ba73ae0) already includes the hosted gestures and pixel regression. To run the 14 feature and adjacent suites without patching tests:

```sh
swift test --filter 'TabGroupDragOutTests|TabGroupDropTests|PinFolderColumnTests|PinFoldersTests|SidebarMergeTests|SidebarSplitDragTests|OptionClickTests|PinDragTests|RowCarryTests|PinStuckTests|FoldedColumnDragTests|GroupPeekTests|PairSeparateTests|IconColumnTests'
```
