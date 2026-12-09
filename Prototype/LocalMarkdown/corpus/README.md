# Measuring local Markdown in Search

[Full results](REPORT.md) · [Raw observations (gzip JSON)](samples.json.gz) · [Individual regression checks](regressions.json) · [Release sizes and revisions](size.json)

## What is being compared?

* **Raw**: the parent binary with `markdown.local` off. A file goes to the ordinary WebKit tab. No native editing, parse or diagrams.
* **Base**: the same binary with the setting on. The tab opens in Preview; Edit has a native `NSTextView`. Local images render. Mermaid fences are source.
* **Stack**: the child binary with the setting on. Supported fences become PNGs in a second navigation; rejected fences remain source. There is no worker for an ordinary document.
* **Production control**: the stripped arm64 executable from `82952512` and the stripped parent executable, with default settings, in identical app shells. This verifies the default path independently of the on/off comparison.

### Corpus and correctness checks

The generator is [`fixtures()`](measure.py). It reads Search’s actual README at `82952512`, stages its screenshot, and generates the remaining local files deterministically. Each observation records the byte size, line count and file SHA-256. None of the fixtures or tools here ship.

| Document | What has to be true |
|---|---|
| Empty; short task list; real README | The correct raw or local preview is mounted. The README has its 13 table rows, two fenced code blocks and decoded screenshot. An empty file can be edited and saved. |
| Multilingual with BOM/CRLF | Arabic, Japanese, combining marks and emoji are in the source. After three native insertions, the exact original bytes plus CRLF-encoded additions must match disk. |
| 512 data rows; 2,400 formatted paragraphs; 3,000 lines of Swift; ~1 MiB fenced log | The tail is present, the table/fence counts match, edit mode gains focus, each insertion reaches the live DOM, and Save writes the expected bytes. |
| 16 local images plus missing and remote references | Exactly 16 images actually decode. The missing/remote references cannot substitute for the expected images. |
| Unclosed link, inline-code delimiter and code fence | The unfinished fence remains a code block through the final marker; continued editing and saving work. Markdown accepts incomplete text; it is not treated as a file-read failure. |
| One flow; release checklist with table + flow; mixed valid/malformed/unsupported diagrams | Source figures on base. On stack: valid fences produce decoded images and source disclosures; the malformed flow produces an error caption, the unsupported diagram stays source, and following prose survives. |
| Ten distinct eligible flows; eight repeated flows; unsupported-only file | The stack renders the first eight of ten, displays all eight occurrences of a repeated flow, and renders zero on the unsupported-only input. Original text survives Save. |
| >50,000 lines | Preview reports the limit, the native editor still accepts changes, and saved bytes match. There is no edit-to-preview timing for a paused preview. |
| Invalid UTF-8, embedded NUL, 5 MiB + 1 byte | Both feature builds report the expected reason and expose neither an editor nor a document model. The input is unchanged. These are not meaningful raw text/render timing comparisons. |

### Method

* M5 Pro, arm64, macOS 27.2.1, local filesystem, 1180 × 760 pt. The hidden app is in an isolated repository test world. Six **serial** matched trials per variant, each in a fresh Search process. All six build orders are used; a seeded shuffle gives the same case order to each variant in each trial. No builds or other benchmark variants are run concurrently during the timed series.
* The corpus binaries use `-c release -Xswiftc -Osize -Xswiftc -DDEBUG`. The extra define enables the existing hidden test hooks. These are optimized instrumented binaries, **not shipping size measurements**. The control uses stock `-Osize`, with no extra define, same packaged resources and the same old `split` and `eval` verbs on both sides. The file/OS caches are **not** cleared.
* A common short note is the first open after launch; timing starts at the open request, after the window is ready. Each subsequent document opens in a fresh tab, then closes. Text readiness means the expected mounted DOM and final text (or explicit fallback), not a model callback. Final readiness additionally requires the correct counts of table rows, source blocks, figures, error captions, disclosures and loaded images (`complete && naturalWidth > 0`). The probe returns counts and a short suffix, not the whole source. Observation granularity is a 10 ms poll interval plus IPC/DOM-query time; these aren't GPU frame times or a per-pixel check. The separate WebKit regression checks the labels in the PNG pixels. Rejection time also includes rereading the unchanged fixture from disk.
* Edit measurements begin after the split preview is mounted and settled, so worker startup doesn't masquerade as cached-edit cost. For each of three individual edits we time the native insertion round trip, and separately wait for the latest text and expected images. Exact disk bytes must be unchanged until explicit Save; subsequent comparison is outside the Save timer. Traditional raw mode is read-only. Prior burst-of-typing checks are [separate](../mermaid-stacked/stack-check.json).
* CPU/memory are measured in a **separate series** on fresh empty windows: three trials per variant for the task list, large log and ten-diagram document. A native macOS sampler records physical footprint and cumulative user/system CPU across Search and its attributable descendants. It samples through 750 ms after the correct result, so absolute peak is a lower bound. Reported footprint is a delta from the pre-open sample, including WebKit services when attributable. Raw samples include times, process names and counters.
* Six samples give useful medians and ranges, **not release thresholds**. Max input/preview latencies include scheduling and occasional first-input work. A small positive or negative difference can be normal run-to-run noise. These tests don't measure scrolling FPS, Finder latency, network files, macOS 14, or Intel hardware.
* In the last raw trial, the harness detected that the app had been brought forward during warm-up and stopped before recording any corpus samples. That trial was restarted in a fresh process; completed trials were retained.

### Reproduce

Use isolated parent/child worktrees and an evidence checkout. From each feature worktree, package the resources with `SEARCH_DEV=1 ./build.sh debug`, then run `bash "$CORPUS/build-bench.sh"`. `$CORPUS` is the absolute directory containing this README.

```sh
python3 -B "$CORPUS/run.py" "$PARENT" "$CHILD" "$OUTPUT"
python3 -B "$CORPUS/run.py" "$PARENT" "$CHILD" "$OUTPUT" --resources
```

For the production control, set `UPSTREAM` to a checkout of `82952512`. Use absolute paths; keep the sample output directory separate from the build directories.

```sh
bash "$CORPUS/build-control.sh" "$UPSTREAM" "$PARENT/build/Search.app" "$PARENT/.build/MarkdownLab/corpus/control-main"
bash "$CORPUS/build-control.sh" "$PARENT" "$PARENT/build/Search.app" "$PARENT/.build/MarkdownLab/corpus/control-base"
python3 -B "$CORPUS/run.py" "$PARENT" "$CHILD" "$OUTPUT" --controls
python3 -B "$CORPUS/report.py" "$OUTPUT" "$OUTPUT/REPORT.md"
```

To regenerate the published tables without running Search, use `python3 -B "$CORPUS/report.py" "$CORPUS/samples.json.gz" /path/to/REPORT.md`. The usual Swift and packaged regression suites remain in each PR.
