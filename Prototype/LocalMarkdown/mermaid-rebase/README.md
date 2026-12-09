# Mermaid review after local Markdown shipped

The original request is [driceroland/Search#1572](https://github.com/driceroland/Search/issues/1572), roadmap idea 1230. Local Markdown itself was landed in [`c8d0f9fb`](https://github.com/driceroland/Search/commit/c8d0f9fb), before the 1.0.27 release. The revision and binary hashes in [results.json](results.json) pin the rebased review. The older [20-file corpus](../corpus/REPORT.md) and [competitor measurements](../tuning/competitors.md) remain separately pinned.

| Boundary | What the check verifies |
|---|---|
| Admission | The last permitted byte, statement length and line count are accepted, the next is refused, and unsupported or malformed blocks remain readable. |
| Real WebKit worker | Eight distinct sources give distinct PNGs. ImageIO checks type, frame count, dimensions and reported pixels. OCR in the coordinator tests checks labels inside the actual PNGs. |
| Pending work | A WebKit render delayed past a short test deadline doesn't consume its completed neighbor or continue to the next fence; canceling during engine load returns without waiting for the normal deadline. |
| Editing and delivery | A byte-distinct Unicode spelling gets a fresh render. An old diagram can't be served from the next document's resource handler. In the packaged app, break and repair an edge, keep the seven valid neighbors, and append fence nine. Check complete images, exact saved bytes and reopen. |
| Tab and mode switches | Three rapid native edits, a different diagram in another tab, return to the draft, Undo and Redo, Preview and back to Edit, and byte-for-byte Save. The same fixture first opens as raw source with no setting written. |
| Presentation | A WebKit characterization records scroll offset, paragraph position and selection before and after promotion. It also opens the source disclosure and checks the source was hidden by default and readable on expansion. |
| Offline | The ordinary web tab reaches a loopback control. The remote image and diagram link in the test note never reach their loopback endpoints. |
| Release | Two same-configuration signed arm64 apps, with the same local note: upstream shows a labeled source block, the feature shows a diagram with real labels. Compare byte counts and linked libraries, and compare the four packaged Mermaid resource files to the source tree. |

## Reproduce

Use separate clean worktrees at the `base` and `head` in `results.json`. On the feature checkout:

```sh
swift test --filter 'Markdown|Mermaid|CloseTabsBelowTests|FullScreenTransitionTests|FileReadRootTests|FollowFileTests|LittleLinksDefaultTests|LocalTextTests'
SEARCH_DEV=1 ./build.sh debug
python3 -B Tests/local_mermaid.py
python3 -B Tests/local_markdown.py
python3 -B Tests/open_html_file.py
```

`Tests/local_mermaid.py` writes its mounted-app observations and binary hash under `.build/MarkdownLab/mermaid/`. To reproduce the packaged editing burst, run `python3 -B /path/to/switches.py build/Search.app switches.json` from the feature checkout. The entire [20-fixture run](corpus-regression.json) comes from `python3 -B /path/to/corpus/measure.py stack 1572 corpus-regression.json --app build/Search.app`. Repeat with `base` from the upstream checkout for the [matching control](base-corpus.json).

For the scroll and disclosure characterization, copy [`LocalMermaidPresentationTests.swift`](LocalMermaidPresentationTests.swift) to `Tests/SearchTests/` in an isolated feature checkout and run `swift test --filter LocalMermaidPresentationTests`. This test records the current reload behavior. Retaining `scrollY` can move the viewed paragraph when diagrams above it change height, and WebKit drops the text selection.

## Matched measurements

Save separate debug apps built with `SEARCH_DEV=1 ./build.sh debug` in each checkout. Run the [comparison driver](compare.py):

```sh
python3 -B compare.py \
  /path/to/base /path/to/base-debug/Search.app \
  /path/to/feature /path/to/feature-debug/Search.app \
  /path/to/trials
```

The [raw trials](trials/) use alternating build order, one app process at a time: six processes per latency variant and three per resource cell. The first-open flowchart starts when the app window is ready. Warm cases are fresh documents in that same process. Readable means the expected note text is present; ready also requires the expected decoded images and fallback/disclosure counts. These are DOM observables. The resource probe samples every 25 ms plus collection overhead through 750 ms after ready. Footprint is the peak increase over that process's empty window, and CPU is the observed user plus system delta for Search and the associated processes. This sampling cannot establish the instant WebKit or an in-progress PNG encode stops.

For the [release inventory](bundle.json), independently run `./build.sh release` in each checkout, then apply [`bundle_delta.py`](../tuning/bundle_delta.py) to the two resulting `Search.app` bundles. These releases are ad-hoc signed. From an isolated feature checkout, run [`release.py`](../review/release.py) with `base` or `stack`, the absolute app path, and an output directory. The two release captures use the same fixture, window and appearance. For the debug captures, use [`capture.py`](../review/capture.py) with `stack` and an output directory, then [`verify-pixels.swift`](../review/verify-pixels.swift) with the same directory and `stack`. Both screenshot exercises check text in the actual pixels using Vision OCR.

Recorded on Apple M5 Pro with macOS 27.2.1. Runtime coverage does not include macOS 14 or Intel. The short deadline and canceled-engine tests inject only the test inputs and timing; the other cases use the pinned engine and production deadline. The Save As checks cover panel presentation and cancellation in the packaged app and retargeting in Swift; they did not accept the Finder panel.
