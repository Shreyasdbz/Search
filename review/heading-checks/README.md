# Sidebar drag checks for #2487

Feature: [`f9718f78`](https://github.com/Shreyasdbz/Search/commit/f9718f780c9f9b38e284bd5dc4093b52184ae9c9). Base: [`408f6139`](https://github.com/driceroland/Search/commit/408f6139db60ff6a44c2737a88b90fee6425c070). Apple silicon, macOS 27.2.1, Swift 6.4.4. Test windows were ordered in offscreen with the app inactive.

## What changed

The old press was 64 pt from the top of the window. A space heading moved the first group to 80 pt; narrowing the column to 140 pt moved it to 84 pt. In a 275 pt tall window, revealing the active tab could scroll the first group out of view. In another control the heading was picked up, but an unbound window let an outside mouse-up commit a copy. Binding the window without moving the synthetic pointer instead rejected the preview as outside.

The revised tests measure the current headings, move the synthetic pointer with each event and check the actual source and insertion destination. Escape must clear a live drag before mouse-up. The move and folded copy each start with their own groups. These controls reproduce fixture problems; the original report alone doesn't identify which one occurred on the other Mac.

## Rerun

From a Search checkout, after fetching this evidence branch into a separate directory:

```sh
git fetch https://github.com/Shreyasdbz/Search.git feature/group-drag-copy
git worktree add --detach ../drag-candidate f9718f780c9f9b38e284bd5dc4093b52184ae9c9
git worktree add --detach ../drag-upstream 408f6139db60ff6a44c2737a88b90fee6425c070
git fetch https://github.com/Shreyasdbz/Search.git evidence/drag-copy-rebased
git worktree add --detach ../drag-evidence FETCH_HEAD
evidence="$PWD/../drag-evidence/review/heading-checks"
cd ../drag-candidate
swift test --filter TabGroupDragOutTests
python3 "$evidence/config.py"
python3 "$evidence/check-gestures.py"
```

`check-gestures.py` runs the suite, the heading cases together and separately in fresh processes, a French locale run and a 27-class filter. It reports failures with a nonzero exit. For comparison, run the same filter in `drag-upstream`:

```sh
matrix=$(python3 -c 'import runpy,sys; print(runpy.run_path(sys.argv[1])["matrix"])' "$evidence/check-gestures.py")
(cd ../drag-upstream && swift test --filter "$matrix")
```

## Results

| Run | Passed |
| --- | ---: |
| [Exact drag suite](fix-suite.tsv) | 26/26 |
| Heading cases [first](fix-headings.tsv), [second](fix-headings-2.tsv), [third](fix-headings-3.tsv) | 7/7 each |
| [French locale](fix-fr.tsv) | 7/7 |
| [Upstream](upstream-408f6139.tsv) | 243/250 |
| [Candidate, separate run](serial-matrix.tsv) | 262/269 |
| [Candidate, overlapping other work](fix-matrix.tsv) | 261/269 |

The separate run matched all 250 shared outcomes and all ten failing assertion locations. Five navigation-button tests in `NarrowColumnTests`, one square pickup in `PinStuckTests` and one reorder in `SidebarSplitDragTests` failed on both sides. All 19 new tests passed, including the private-tab and mixed-selection folder refusals. The overlapping run also failed `RowCarryTests.testAPinCarriedOffTheRowDoesNotLift` at pickup. It passed alone and in the separate comparison. All eight affected methods passed individually on the candidate. The tables label the five `testLooks` methods that return immediately without a screenshot directory.

## AZERTY and display simulation

The [configuration runner](config.py) applies a [test-only patch](config.patch) to an archive. Each configuration runs in a separate XCTest process. The [recorded events](config-results.txt) include checks at mouse-down and at the Escape key event.

| Configuration | Observed inputs | Passed |
| --- | --- | ---: |
| Control | key codes 6, 13 → z, w; one screen, window offscreen | 7/7 |
| French AZERTY | 6, 13 → w, z; Option-Escape → 27 | 7/7 |
| No displays reported | zero screens, main screen nil, window screen nil | 7/7 |
| French AZERTY + no displays reported | both checks, full drag suite | 26/26 |
| Same, reporting 1× window scale | both checks, seven heading cases | 7/7 |
| Previously reported `572cc29f` | French AZERTY + no displays reported, original suite | 22/22 |

The old version passed too, including both reported cases. These two simulated differences alone did not reproduce the maintainer's failure.

The keyboard mock reads Apple's installed `com.apple.keylayout.French` data through Carbon, supplies it to Search's layout lookup and translates the Escape event. It does not switch the user's input source. The display mock changes the values returned by `NSScreen.screens`, `NSScreen.main`, `NSWindow.screen` and optionally `NSWindow.backingScaleFactor` inside XCTest. The host still has a WindowServer and a physical display. This does not simulate a different macOS build or a real 1× display.

For the same combined configuration on the previously reported version, use:

```sh
git fetch https://github.com/Shreyasdbz/Search.git 572cc29f0a04b8da78ae79f99b9f0f64229a4dbe
python3 "$evidence/config.py" --legacy
```

## Controlled failures

`variants.py` instruments a disposable copy of the candidate. Its three cases are move, folded copy, and Escape followed by releasing Option. Default, space heading, short window, fast event delivery, narrow sidebar, right sidebar and reduced motion passed (21/21). [All 12 injected faults failed as intended](controls.tsv): a missed press failed at pickup, cancellation lost the carry, moving outside the guide kept the carry but lost the guide, and an outside pointer on release blocked mutation.

```sh
out=$(mktemp -d)
mkdir "$out/Search-2487-control"
git archive f9718f780c9f9b38e284bd5dc4093b52184ae9c9 | tar -xf - -C "$out/Search-2487-control"
mkdir -p "$evidence/results"
(cd "$out/Search-2487-control" && python3 "$evidence/variants.py")
```

`trace-2487.py` separately traces the originally reported `572cc29f` if that object is available locally. It only edits a temporary archive. To compare both original cases on an affected Mac, run `python3 "$evidence/trace-2487.py" --suite` and keep the `2487` lines.
