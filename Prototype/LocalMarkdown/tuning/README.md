# Local Markdown: performance and size decisions

The 1,087,538-byte log improved from **693.9 → 281.9 ms** from a native insertion to the updated preview. Native input itself took **2.6 → 2.5 ms**. VS Code 1.148.0 took **313 ms** to update its mounted preview on the same bytes. The apps have different editors and polling boundaries; these are single-machine comparisons, not universal latency budgets.

**Implemented on the base PR:** `ff72fb02` (stack `2080198f`). The data source is still TextKit. Its `NSString` can be fragmented, so walking it repeatedly is unusually expensive. A 6-second macOS `sample` of Search during repeated log edits found `NSBigMutableString characterAtIndex:`, SwiftUI `AGDispatchEquatable` → `_stringCompareSlow`, the preview coordinator’s bytewise `elementsEqual`, and parser normalization/splitting. The tab now publishes an immutable **draft object** for each character edit. The preview compares draft identity instead of walking the old and new strings. Only an admitted, debounced render makes its own contiguous UTF-8 string on the rendering actor. This preserves exact spelling (including canonically equivalent Unicode), the 140 ms debounce, and the editor’s own storage and undo manager. No persistent cache, renderer replacement, new dependency, or new shipped resource.

| Same packaged-app fixture | Open, before → after | Native input | Input → live preview | Explicit Save |
|---|---:|---:|---:|---:|
| Short note | 111.5 → 107.9 | 1.1 → 1.0 | 161.0 → 158.3 | 14.6 → 15.4 |
| Real README | 125.6 → 121.0 | 1.3 → 1.3 | 175.9 → 164.2 | 12.8 → 12.3 |
| 2,400 paragraphs | 119.5 → 113.9 | 1.6 → 1.6 | 292.0 → 214.8 | 15.5 → 16.1 |
| 3,000 lines of Swift | 113.6 → 109.8 | 1.5 → 1.4 | 202.6 → 174.0 | 13.7 → 14.8 |
| 1.09 MB fenced log | 147.7 → 153.1 | 2.6 → 2.5 | 693.9 → 281.9 | 31.7 → 32.8 |
| 50,006 lines | 110.6 → 102.3 | 50.4 → 5.1 | paused | 90.2 → 19.2 |

Times are ms. Six baseline/candidate process pairs, alternating binary order with the same case order within a pair. Each table entry for input/live is a median of six within-process medians (three serial edits per file). Other system activity was not controlled. Small changes should be read against the [per-pair ranges](paired-results.md). The benchmark binaries used the same `-Osize -DDEBUG` test hooks; release sizes below did not. Exact bytes after explicit Save, unchanged disk before Save, expected source/table/image counts and native focus were asserted. The wider original [20-file matrix](../corpus/REPORT.md) remains pinned to `ea6512b0`/`4cd91e6b`; this follow-up remeasured eight of those inputs plus the near-limit burst.

### Trade-offs and rejected candidates

* Converting to UTF-8 **only inside the parser** cut the large log’s live median from 710 to 544 ms, but left UI comparisons walking the fragmented string. Forcing UTF-8 **on every native edit** got 696 → 268 ms live but pushed the same insertion from 2.4 to 18.0 ms. The final change separates revision detection from conversion.
* Five edits to the log consumed **2929 → 957 ms aggregate CPU**. Absolute sampled peak physical footprint was **356 → 345 MiB**. The pre-edit split editor already occupied **356 → 259 MiB**, so the within-run peak *increase* of **0.0 → 87.9 MiB** is sensitive to where that baseline landed. Three process pairs are too few to claim a memory win. Includes Search and attributable WebKit/helper processes; samples about 25 ms apart plus collection time, ending 750 ms after the last matching DOM.
* At the other extreme, twelve back-to-back insertions into a ~5 MB multilingual fenced log took **1040 → 7 ms** median per insertion (**1080 → 18 ms** worst observed, three runs). All twelve changes reached the preview and disk with exact bytes. This stress case includes moving the caret to EOF and forcing layout in the hidden test window; it is not normal short-note typing latency.
* A [byte-oriented line-splitting microbenchmark](parser/) preserved the eight output hashes but saved only about 7 ms on the large log and did not help prose. No change to the parser shared with remote Reader.
* For diagrams, [four system codecs and two worker changes](diagram-costs.md) failed to improve both package size and worker latency. Keep the shipped LZFSE payload and the short-lived offline worker. [Competitor measurements](competitors.md) put the remaining warm-short and one-diagram **open** targets at 86 ms and 141 ms in VS Code. Test lazy worker start-up and replacing the second document navigation before changing renderer or relaxing isolation. Ten-diagram comparisons must say that VS Code draws ten SVGs and Search currently draws eight PNGs.

### What shipped in the bundle?

Same-architecture, ad-hoc signed release shells, upstream `82952512`, previous base `ea6512b0`, previous stack `4cd91e6b`.
* Base tuning alone: **+0 app bytes**, **-69 ZIP bytes**; [changed entries and linked libraries](updated-base-size.json).
* Stack tuning alone: **+0 app bytes**, **-1,544 ZIP bytes**; [inventory](updated-stack-size.json).
* [Current incremental cost of diagrams over the new parent](updated-parent-stack-size.json); [original base cost](main-base-size.json). Archives include timestamp/signature metadata, so small ZIP variations aren't a useful hard budget. The inventories show whether an executable, signature, library or resource actually changed.

`python3 bundle_delta.py BEFORE/Search.app AFTER/Search.app` verifies both signatures and reports installed logical bytes, same-method ZIPs, executable and payload changes, and added/removed linked libraries. Supply `--max-app-growth BYTES`, `--max-zip-growth BYTES` and/or `--no-new-linked-libraries` to turn the comparison into a failing check. On the known +939,078 B Mermaid addition a zero-growth check was verified to fail. These tools and all benchmark data live only on this evidence branch.

### Reproduce or inspect

The raw `commit` field identifies the worktree running the harness. **`binary` identifies the measured executable**, including when the previous executable ran from the new checkout. Baseline `ea6512b0`: `f6775364212b…`; [renderer-only candidate](renderer-only.patch): `1c1abca11827…`; [input-snapshot candidate](input-snapshot.patch): `d90a8ee40c3b…`; chosen `ff72fb02`: `ac01a204adcf…`. To recreate either rejected candidate, apply its patch to `ea6512b0` with `git apply --unidiff-zero` before building. Exact application binary hashes can vary with local signing and toolchain.

* [Search trial archive](paired-samples.json.gz) · [all tables](paired-results.md) · `python3 summarize.py paired-samples.json.gz`
* To rerun Search: use [the optimized corpus build recipe](../corpus/README.md) in each isolated checkout, save each app separately, then from the parent run `python3 compare.py CORPUS_DIR OLD_APP NEW_APP OUTPUT_DIR`. Use a fresh output directory for each candidate. `edit_cost.py APP OUTPUT.json` and `burst.py APP OUTPUT.json` are separate series to avoid polluting latency timings.
* [VS Code workloads, thresholds and cue points](competitors.md) · [twelve isolated VS Code profiles’ raw results and driver](vscode/) · [installed competitor inventory](size-census.json)
* On the final heads: **71/71 parent and 75/75 stacked Swift Markdown tests; 62/62 packaged checks on each; 10/10 ordinary file checks on parent and dedicated Mermaid packaged check passed.** No physical Intel/macOS 14 result, no matched cross-editor memory benchmark, and no conclusion about animation frame time.
