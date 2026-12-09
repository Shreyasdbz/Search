# Measured competitor targets

Installed VS Code **1.148.0**, M5 Pro, 48 GiB, macOS 27.2.1. Six independent processes per series, three edits after each warm open. The nine corpus files have the same SHA-256 as Search's. Times are median milliseconds; [raw trials and aggregation](vscode/) include ranges and runtime metadata.

| Workload | Search before tuning, open / edit | VS Code, open / edit |
|---|---:|---:|
| 68-byte task list, warm | 112 / 158 | 86 / 306 |
| Real README and screenshot | 124 / 178 | 125 / 308 |
| Table, 513 rows | 118 / 170 | 101 / 311 |
| 2,400 prose paragraphs | 122 / 289 | 180 / 373 |
| Swift fence, 3,000 lines | 108 / 209 | 307 / 476 |
| Plain-text log, 1,087,538 bytes | **157 / 693** | **224 / 313** |
| 16 local images + missing/remote refs | 123 / 159 | 118 / 307 |
| One flowchart | 221 / 160 | 141 / 317 |
| Ten distinct flowcharts | 309 / 166 (eight PNGs) | 238 / 404 (ten SVGs) |

**What was timed.** Search opened a new preview tab and edited via its mounted `NSTextView`. VS Code started with a ready workbench, opened the file and a locked side preview, and used the source editor’s `TextEditor.edit`. Both clocks stop on verified DOM, not first paint. Search used its optimized hidden-app probe, a 1180×760 pt window and a 140 ms edit debounce. VS Code used its installed distribution, a 1440×900 CSS-pixel viewport and its shipped 300 ms preview refresh timer. These are separate trial series, not paired process observations. Source-side highlighting, diagram support and renderer isolation differ. In particular, the diagram *edits* appended prose after unchanged diagrams. Search's pre-tuning heads and full corpus are [here](../corpus/REPORT.md).

The same VS Code renderer in isolation returned HTML for a changed log in **2.52 ms** and for a changed Swift fence in **9.20 ms**. That operation includes neither DOM nor diagram pixels. The mounted log result, **313 ms**, is the useful comparison for the Search edit, not 2.52 ms. [VS Code Markdown](https://code.visualstudio.com/docs/languages/markdown) · [renderer trial](vscode/preview-renderer-0.json)

## Installed sizes and coverage

| App | Whole installed app | Identifiable diagram content |
|---|---:|---|
| VS Code 1.148.0, arm64 | 1,000.43 MiB | 19,088,004 B Mermaid preview output; 68,023,866 B for all extension surfaces combined |
| Obsidian 1.14.4, universal | 527.28 MiB | 2,964,042 B Mermaid library inside its archive; integration code extra |
| Zed 1.30.2, arm64 | 175.74 MiB | Native renderer linked into the executable; no separable installed cost |
| Search, arm64 (before this tuning) | 18.17 MiB base; 19.07 MiB stacked | 828,025 B compressed engine; **939,078 B** additional signed app bytes with integration and notices |

[Size census](size-census.json) · [reproduce](size-census.py) · [Zed renderer](https://github.com/zed-industries/zed/blob/v1.30.2/crates/mermaid_render/Cargo.toml) · [Search before and after diagram payload inventory](base-stack-size.json).

Competitor totals count regular-file lengths once per inode, excluding symlink aliases. Obsidian has two main-executable architectures. These totals are not incremental feature budgets, memory footprints or download sizes. Separately, [Typora 1.14.18's Mac DMG](https://downloads.typora.io/mac/Typora-1.14.18.dmg) was **15,711,799 bytes** and [iA Writer 8.2.4](https://apps.apple.com/us/app/ia-writer-markdown-editor/id775737590?mt=12) had a **26.4 MB** store listing. No matched mounted-preview timing was obtained for these four other editors.

## Alternatives worth distinguishing

* A local cmark-gfm 0.29.0.gfm.13 C API microbenchmark converted a **different**, 197,394-byte repeated-section fixture to HTML in **1.92 ms** median (11 passes; includes AST, HTML copy and cleanup). Replacing Search's parser would add a library, licenses and behavior differences before any screen update is measured. [API and licenses](https://github.com/github/cmark-gfm/tree/0.29.0.gfm.13)
* On one four-node graph, three fresh standalone WebKit runs with full Mermaid 12.4.1 / Tiny 12.4.1 / Pele 1.12.0 gave median first SVG-string render times of **153 / 30 / 6 ms** after script load. Raw JS was **5,757,583 / 3,067,636 / 730,358 B**. This does not include PNG creation or receiving-pane layout, and Pele is a separate implementation with different syntax/layout coverage. For Search, a swap would need pixel-label and fallback parity, actual signed-size and mounted-preview measurements. [Mermaid variants](https://mermaid.js.org/config/usage.html#tiny-mermaid) · [Pele](https://github.com/obsidianmd/pele)

To reproduce VS Code, run `vscode/preview-run.py --mode desktop --trial N --out PATH` from the Search parent worktree for `N=0..5`; repeat with `--mode renderer`. It uses the sibling evidence checkout's corpus generator, an already-installed `playwright-core` (`PREVIEW_PLAYWRIGHT` can specify its path), and a new temporary VS Code profile and workspace each time. `python3 vscode/preview-summary.py` reads the saved trials beside it.
