# Is a smaller Mermaid bundle also faster?

These experiments keep Search’s document preview script-disabled and keep the upstream Tiny 12.4.1 JS **byte-identical**. Neither proposal was adopted.

| Foundation codec | Stored engine, B | Decompress + construct UTF-8 Swift String, ms |
|---|---:|---:|
| LZFSE, current | 828,025 | 3.33 |
| LZ4 | 1,295,828 | 2.20 |
| Zlib | 845,134 | 17.32 |
| LZMA | 624,884 | 20.01 |

Median of 20 sequential runs per codec. The timer excludes compression and the SHA-256 equivalence check. LZMA saves **203,141 resource bytes (24.5%)** at about **17 ms** extra to get the script. This is a resource delta, not a measured release ZIP saving. LZ4 buys about 1 ms for roughly 468 KB extra. [Raw samples](codec.tsv) · [code](codec.swift).

## Worker-level test

The lab compiles the child’s actual `LocalMermaidWorker` into a minimal hidden app. It constructs a fresh worker for each workload and times through the returned PNGs and malformed result, not receiving-pane paint. Six fresh host processes per version; all six implementation orders used, case order rotated. Each output's PNG hash, width and pixel count were checked across all three variants; the malformed flow did not erase its good neighbors. This is a different boundary from the [mounted VS Code and Search results](competitors.md).

| Worker, ms median (range) | One flow | Eight distinct flows | Flow + malformed flow + sequence + pie |
|---|---:|---:|---:|
| Current LZFSE; initialize per diagram | 173 (161–373) | 273 (254–378) | 241 (212–411) |
| Initialize once in each worker’s content world | 180 (160–420) | 265 (248–475) | 253 (201–363) |
| LZMA; same per-diagram initialization | 207 (173–377) | 355 (264–406) | 258 (246–410) |

The once-per-worker change moved the eight-flow median by 8.5 ms, but the other two medians went the other way. It doesn't establish a consistent user-visible gain. LZMA makes the package smaller but points away from the **141 ms VS Code single-diagram open target**. For latency, keep LZFSE. A higher-value follow-up is to measure the source-to-first-PNG gap separately from time to the last PNG, then test updating just the current document’s image slots without a second full navigation. That experiment must preserve stale-result cancellation, the private resource origin, scroll, malformed-source fallback and a zero-worker path for plain notes.

Reproduce with `swiftc -Osize codec.swift -o /path/to/codec` and run it on the child’s `Sources/Search/Mermaid/mermaid.tiny.lzfse`. Run `python3 -B worker.py CHILD_CHECKOUT SCRATCH_DIRECTORY` with child `4cd91e6b` or `2080198f` (identical worker). [Worker driver](worker.swift) · [variant definitions](worker.py) · [raw per-output times and hashes](worker-samples.json.gz).
