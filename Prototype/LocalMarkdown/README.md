# Local Markdown in Search

The feature is off by default. In **Settings → General → Advanced → Downloads and local files**, turn on **Preview and edit Markdown files**, then open a local `.md` or `.markdown`. At 720 pt of document width Edit shows source and preview together; at smaller widths switch between them. Nothing is written until Save or Save As. On success Save As moves the tab to the new path. Turning the setting off takes effect on the next open or reload.

[Narrow reading column](screenshots/preview-light-1180.png) · [Full width](screenshots/preview-dark-1180.png) · [Wide Edit](screenshots/source-dark-1180.png) · [Narrow Edit](screenshots/source-light-700.png) · [All six screenshots](screenshots/)

## What worked in the packaged app

At `9f8a2272`, all **46 hidden debug-app checks** passed, including selecting Edit, keyboard focus, native undo/redo, switching tabs with a draft, ⌘S and reopening exact bytes. The probe dispatched ⇧⌘S, ⌘W and ⌘R to the window’s shortcut handler and supplied Cancel to the resulting dialogs before presentation. Width was set through the picker’s binding. Save As success and retargeting were tested in Swift. Finder and the system file pickers were not driven through a visible desktop. [Checks and OCR](ui-checks.json)

```sh
SEARCH_DEV=1 ./build.sh debug
python3 Tests/local_markdown.py
python3 Tests/local_markdown.py --measure
python3 Tests/open_html_file.py
swift test -j 8 --filter 'Markdown|SettingsIndexTests|FullScreenTransitionTests|LocalTextTests|FileReadRootTests|FollowFileTests|OpenedBehindNoticeTests|TwinsTests|ReaderTwinTests'
```

The ordinary local-HTML probe passed **10/10** and `swift test --filter Markdown` passed **66/66**. The wider Swift selection passed **145/146**. The failure, `SettingsIndexTests.testHalfAsLong`, also fails on untouched `82952512`: 114 rows with Advanced open against a budget of 112. The Markdown switch lives inside an existing row. Tests ran on an Apple M5 Pro, macOS 27.2.1. The packaged Mach-O declares macOS 14.0 minimum; no macOS 14 runtime or Intel Mac was tested.

For a 4,311-byte document, the first open reached the matching preview DOM in **241 ms**; four subsequent opens took **118–130 ms**. Five native insertions had median **1.36 ms** round trip and **185 ms** insertion-to-updated-DOM, including a 140 ms debounce. These timings include the probe, not frame presentation. With **0 / 1 / 3 / 5** open Markdown tabs and only one visible, Search plus attributable WebContent used **44 / 205 / 207 / 208 MiB** of physical footprint, sampled after one second idle. GPU and networking are excluded. [Raw measurements and binary hash](measurements.json)

## Why AppKit for editing and WebKit for preview

Both prototype paths use the same `NSTextView` source editor. Foundation supplies semantic Markdown runs; tables, local image attachments, task boxes and diagrams need layout code. Search’s existing Markdown-to-HTML path can use WebKit’s table and image layout. The app uses a separate nonpersistent preview with no website scripts, extension handlers or browser bridge. It retains the source editor across mode and tab switches but mounts the rich pane only while visible.

**Release size without a renderer dependency:** 18,094,768 → 18,230,672 bytes (**+135,904 bytes**, +0.75%). These are arm64 `Search` executables built in separate directories with `swift build --product Search -c release -Xswiftc -Osize` and `strip -x`, excluding app packaging, signing, symbols and test executables. The fixtures and screenshots here do not ship.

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

Reference: stock VS Code’s [Markdown preview](https://code.visualstudio.com/docs/languages/markdown), installed stable 1.148.0, without user extensions. Search handles ordinary headings, lists, quotes, task boxes, tables, anchors and code fences. It uses basic keyword coloring rather than VS Code’s language grammars. Raw HTML appears literally; relative document links remain text; local single-frame raster images are bounded; remote images are blocked. There is no math renderer or synchronized source scrolling. Source remains editable when rendering reaches a limit.

**Mermaid is source-only in the app.** VS Code has included it since [1.121](https://code.visualstudio.com/updates/v1_121); the installed version contains Mermaid 12.2.0. Full 12.2.0 is **5,494,801 bytes** of JavaScript (1,566,718 gzip). Tiny is **2,811,424 bytes** (743,777 gzip); it handled flowcharts, sequences and pies but rejected mindmaps and architecture diagrams. Mermaid is MIT-licensed and the bundled third-party notices also need review and distribution. Neither bundle was added to Search.

If an exception to Search’s [dependency policy](../../CONTRIBUTING.md) is approved, use pinned full Mermaid, lazily loaded for diagram fences. In a separate offline worker experiment, passing raster output to the preview preserved a malformed middle fence as source while rendering its two neighbors. Median first document time was **734 ms** versus **214 ms** for source alone; warm **61 ms** versus **3.75 ms**. Show source first rather than delaying the document. The full local [research report, sources and raw experiments](../../.build/MarkdownLab/reports/Local%20Markdown%20in%20Search.md) are in this worktree’s ignored lab.

[Diagram and size comparison](mermaid-lab/measured.json) · [Offline raster experiment screenshot](mermaid-lab/receiver.png). Reproduce the full/Tiny comparison with `python3 -B Prototype/LocalMarkdown/mermaid-lab/measure.py --cache .build/mermaid-packages`. Initial acquisition checks pinned package hashes; rendering uses local resources.
