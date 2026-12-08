# Local Markdown in Search

The feature is off by default. In **Settings → General → Advanced → Downloads and local files**, turn on **Preview and edit Markdown files**, then open a local `.md` or `.markdown`. Preview has a **Full Width** checkbox. At 720 pt of document width, Edit has a draggable source/preview divider; at smaller widths switch between the two modes. Nothing is written until Save or Save As. **Save As…** is in the toolbar’s Save dropdown and the File menu (⇧⌘S). On success it moves the tab to the new path. Turning the setting off takes effect on the next open or reload.

[Narrow reading column](screenshots/preview-light-1180.png) · [Full width](screenshots/preview-dark-1180.png) · [Wide Edit](screenshots/source-dark-1180.png) · [Narrow Edit](screenshots/source-light-700.png) · [All six screenshots](screenshots/)

## What worked in the packaged app

On `06c24836`, all **62 hidden packaged-app checks** passed. They press the Full Width checkbox in both states, measure both panes before and after moving the native divider, verify editor focus, route undo/redo through the keyboard hook and native responder, and write exact bytes with both toolbar Save and ⌘S. File → Save As… is present in clean Preview and Edit and absent in the ordinary text tab. Selecting it reached the system save panel. Cancel was supplied before presentation; successful Save As retargeting and the next Save were tested in Swift. The tests did not drive Finder, a desktop mouse drag, or a visible system picker. [Checks and OCR](ui-checks.json)

```sh
SEARCH_DEV=1 ./build.sh debug
python3 Tests/local_markdown.py
python3 Tests/local_markdown.py --measure
python3 Tests/open_html_file.py
python3 -B Prototype/LocalMarkdown/document_flows.py
swift test -j 8 --filter 'Markdown|CloseTabsBelowTests|SettingsIndexTests|FullScreenTransitionTests|LocalTextTests|FileReadRootTests|FollowFileTests|OpenedBehindNoticeTests|TwinsTests|ReaderTwinTests'
```

`document_flows.py` exercises external file delivery and a trusted link click from local HTML, including a filename with a space and `#`. It looks for a known local image in the captured pixels; checks a missing image and a Mermaid fence in the same document; and opens both a 138 KB note and a 50,001-line file, verifying the complete source is still editable when the preview pauses.

The ordinary local-HTML probe passed **10/10**. Markdown tests passed **70/70**; the wider selection passed **169/170**. `SettingsIndexTests.testHalfAsLong` also fails on untouched `82952512`: 114 rows against a 112-row budget. Runs were on M5 Pro, macOS 27.2.1; the arm64 executable targets macOS 14.0. No macOS 14 or Intel runtime was tested.

On a 4,311-byte fixture, first open to matching DOM took **307 ms**; four subsequent opens took **125–137 ms**. Median native insertion round trip was **1.47 ms**, and insertion to updated DOM was **185 ms**, including 140 ms debounce. At **0 / 1 / 3 / 5** tabs with one pane visible, Search plus attributable WebContent used **44 / 106 / 209 / 209 MiB**. These are hidden debug-app timings, not frame-presentation times. [Raw measurements](measurements.json) · [Large document, file delivery and image checks](document-flows.txt)

## Why AppKit for editing and WebKit for preview

Both prototype paths use the same `NSTextView` source editor. Foundation supplies semantic Markdown runs; tables, local image attachments, task boxes and diagrams need layout code. Search’s existing Markdown-to-HTML path can use WebKit’s table and image layout. The app uses a separate nonpersistent preview with no website scripts, extension handlers or browser bridge. It retains the source editor across mode and tab switches but mounts the rich pane only while visible.

**Release size without a renderer dependency:** 18,094,768 → 18,231,088 bytes (**+136,320 bytes**, +0.75%). These are arm64 `Search` executables built in separate directories with `swift build --product Search -c release -Xswiftc -Osize` and `strip -x`, excluding app packaging, signing, symbols and test executables. The fixtures and screenshots here do not ship.

| Same fixture | Foundation / WebKit first visible snapshot | Foundation / WebKit edit → snapshot, p95 |
|---|---:|---:|
| Short note | 38 / 212 ms | 11 / 7 ms |
| 197 KB, 8,801 lines | 130 / 348 ms | 122 / 149 ms |
| 32 distinct local images | 82 / 236 ms | 52 / 12 ms |
| 36 diagrams (Foundation: source; WebKit lab: SVG) | 40 / 526 ms | 14 / 245 ms |

First open is median across 360/1024 pt and light/dark, from ready fixture to snapshot in fresh processes. Edit p95 is over 20 updates without debounce; warm images were cached by WebKit. Five retained mixed-document previews used 140 MiB RSS with Foundation versus 461 MiB with WebKit (361 MiB in WebContent). This deliberate five-pane stress test differs from the packaged app’s single visible tab.

**Reproduce the comparison** from the repository root. Only the standalone lab needs the pinned Mermaid 11.12.2 script. The command verifies its measured SHA-256; neither packaging nor normal runtime contacts a CDN.

```sh
lab=.build/markdown-comparison
mkdir -p "$lab"
cp -R Prototype/LocalMarkdown/fixtures Prototype/LocalMarkdown/prototype "$lab/"
curl -fsSL https://cdn.jsdelivr.net/npm/mermaid@11.12.2/dist/mermaid.min.js -o "$lab/prototype/mermaid-11.12.2.min.js"
(cd "$lab" && echo 'd0830a6c05546e9edb8fe20a8f545f3e0dc7c4c3134d584bad9c13a99d7a71e0  prototype/mermaid-11.12.2.min.js' | shasum -a 256 -c - && python3 prototype/run.py)
```

## VS Code compatibility and the Mermaid decision

**Stacked draft:** The separate `local-markdown-mermaid` branch uses Mermaid Tiny 12.4.1 for a limited set of plain flowcharts, sequences, and pies. At `e3235198`, all 74 Markdown/Mermaid tests and all 62 parent packaged UI checks passed. [Light](mermaid-stacked/light.png) · [Dark](mermaid-stacked/dark.png) · [Release pie chart](mermaid-stacked/release-pie.png) · [Timings](mermaid-stacked/results.json) · [Eight-diagram edit burst](mermaid-stacked/stack-check.json) · [Release size](mermaid-stacked/stack-size.json). The comparisons below describe the earlier renderer selection experiments; #2286 itself renders source only.

Reference: stock VS Code’s [Markdown preview](https://code.visualstudio.com/docs/languages/markdown), installed stable 1.148.0, without user extensions. Search handles ordinary headings, lists, quotes, task boxes, tables, anchors and code fences. It uses basic keyword coloring rather than VS Code’s language grammars. Raw HTML appears literally; relative document links remain text; local single-frame raster images are bounded; remote images are blocked. There is no math renderer or synchronized source scrolling. Source remains editable when rendering reaches a limit.

**Mermaid is source-only in the app.** VS Code has included it since [1.121](https://code.visualstudio.com/updates/v1_121); the installed version contains Mermaid 12.2.0. Full 12.2.0 is **5,494,801 bytes** of JavaScript (1,566,718 gzip). Tiny is **2,811,424 bytes** (743,777 gzip); it handled flowcharts, sequences and pies but rejected mindmaps and architecture diagrams. Mermaid is MIT-licensed and the bundled third-party notices also need review and distribution. Neither bundle was added to Search.

If an exception to Search’s [dependency policy](../../CONTRIBUTING.md) is approved, use pinned full Mermaid, lazily loaded for diagram fences. In a separate offline worker experiment, passing raster output to the preview preserved a malformed middle fence as source while rendering its two neighbors. Median first document time was **734 ms** versus **214 ms** for source alone; warm **61 ms** versus **3.75 ms**. Show source first rather than delaying the document. The renderer request is tracked separately in [#1572](https://github.com/driceroland/Search/issues/1572).

[Diagram and size comparison](mermaid-lab/measured.json) · [Offline raster experiment screenshot](mermaid-lab/receiver.png). Reproduce the full/Tiny comparison with `python3 -B Prototype/LocalMarkdown/mermaid-lab/measure.py --cache .build/mermaid-packages`. Initial acquisition checks pinned package hashes; rendering uses local resources.
