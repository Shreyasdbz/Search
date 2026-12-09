# Local Markdown: three paths through the same corpus

Times are milliseconds. **Raw** is the parent build with the switch off; **base** is #2286 with the switch on; **stack** adds offline Mermaid. A separate control below uses production executables from before and after #2286 with default settings.

## Opening a document

Median (min–max) across six independent app processes per variant. The first short note after each launch is reported separately. The corpus opens are fresh tabs in a warmed app; the tests close each tab before opening the next. Ready requires the expected DOM, loaded image count (complete, nonzero intrinsic width), and source-disclosure/error counts. The two difference columns are medians of within-trial differences, not differences between best runs.

| Fixture | Bytes / lines | Raw ready | Base ready | Δ base−raw | Stack text | Stack ready | Δ stack−base |
|---|---:|---:|---:|---:|---:|---:|---:|
| empty | 0 / 0 | 100 (91–113) | 113 (103–218) | +15 | 109 (104–215) | 109 (104–215) | -2 |
| short | 68 / 6 | 103 (98–126) | 112 (106–157) | +11 | 114 (108–123) | 114 (108–123) | +3 |
| readme | 16,970 / 148 | 122 (100–140) | 124 (116–146) | +5 | 113 (100–116) | 125 (114–130) | -3 |
| unicode-crlf | 2,386 / 99 | 126 (105–136) | 114 (108–155) | -7 | 114 (109–146) | 114 (109–146) | -3 |
| tables | 9,675 / 519 | 98 (90–105) | 118 (107–140) | +22 | 111 (106–137) | 111 (106–137) | -3 |
| prose | 187,223 / 4,805 | 101 (89–130) | 122 (112–224) | +17 | 121 (117–125) | 122 (117–125) | -3 |
| swift-code | 66,040 / 3,006 | 103 (94–124) | 108 (99–173) | +5 | 118 (112–172) | 118 (112–172) | +7 |
| large-log | 1,087,538 / 14,506 | 104 (101–126) | 157 (147–161) | +55 | 155 (141–222) | 155 (142–222) | -0 |
| images | 439 / 39 | 111 (91–139) | 123 (115–150) | +25 | 107 (98–139) | 119 (109–139) | -5 |
| unfinished | 83 / 10 | 112 (99–123) | 111 (103–236) | +11 | 104 (100–113) | 104 (100–113) | -7 |
| Release checklist | 224 / 18 | 121 (97–133) | 119 (102–125) | -3 | 133 (118–144) | 218 (207–242) | +104 |
| one-diagram | 83 / 8 | 105 (93–131) | 109 (105–132) | +10 | 131 (116–144) | 221 (207–240) | +107 |
| mixed-diagrams | 269 / 30 | 114 (97–124) | 115 (106–119) | -3 | 134 (131–142) | 289 (277–312) | +174 |
| ten-diagrams | 588 / 53 | 111 (90–131) | 106 (101–125) | -5 | 132 (128–157) | 309 (300–334) | +200 |
| duplicates | 474 / 43 | 100 (94–104) | 106 (98–113) | +6 | 131 (128–140) | 219 (208–228) | +114 |
| unsupported | 94 / 8 | 98 (92–104) | 108 (102–111) | +11 | 109 (94–122) | 109 (94–122) | +0 |
| line-limit | 300,034 / 50,006 | 112 (105–138) | 110 (101–120) | -6 | 107 (96–112) | 107 (96–112) | -3 |

First short note, app already launched and window ready (not launch time or a cold filesystem): **raw** 201 (187–305); **base** 237 (225–301); **stack** 235 (216–243).

## Editing and saving

Native input is the synchronous Bench → focused NSTextView → reply time, including moving the insertion point. Live is measured from that same input request through the matching tail of the preview DOM and decoded images, including the 140 ms debounce. Three edits per file per trial (18 samples); Edit-mode entry and explicit Save have six samples. Median / maximum per column. The tests verified the disk was unchanged before Save and compared exact bytes after Save, including BOM/CRLF. Paused previews have no live update; raw has no document editor.

| Fixture | Base Edit entry | Stack Edit entry | Base input | Stack input | Base live | Stack live | Base Save | Stack Save |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| empty | 71.9 / 78.2 | 64.7 / 74.1 | 0.9 / 2.4 | 0.9 / 2.5 | 158.0 / 166.3 | 157.9 / 170.6 | 12.9 / 20.5 | 17.5 / 20.2 |
| short | 72.5 / 81.9 | 71.0 / 178.2 | 1.0 / 1.8 | 1.0 / 2.7 | 158.0 / 168.7 | 159.7 / 162.9 | 17.4 / 19.8 | 12.9 / 18.0 |
| readme | 79.6 / 84.3 | 76.0 / 84.4 | 1.3 / 1.8 | 1.3 / 1.6 | 178.1 / 189.7 | 177.3 / 189.5 | 13.7 / 15.1 | 13.8 / 15.9 |
| unicode-crlf | 76.0 / 85.3 | 81.6 / 86.3 | 1.5 / 2.9 | 1.5 / 2.3 | 162.1 / 169.3 | 160.0 / 174.0 | 15.9 / 18.9 | 18.9 / 20.1 |
| tables | 76.8 / 78.2 | 75.7 / 84.4 | 1.5 / 5.0 | 1.5 / 5.4 | 170.0 / 179.3 | 169.4 / 183.9 | 14.7 / 29.5 | 14.4 / 29.8 |
| prose | 79.6 / 84.6 | 81.3 / 83.5 | 1.6 / 1.9 | 1.5 / 2.4 | 288.9 / 298.7 | 292.3 / 302.4 | 14.7 / 16.9 | 14.4 / 15.1 |
| swift-code | 69.1 / 77.5 | 73.8 / 79.8 | 1.4 / 2.0 | 1.4 / 1.9 | 209.0 / 215.1 | 206.1 / 211.4 | 13.2 / 14.5 | 13.2 / 14.5 |
| large-log | 75.2 / 113.5 | 67.8 / 78.1 | 2.4 / 6.6 | 2.4 / 6.6 | 693.3 / 729.5 | 694.0 / 708.6 | 31.6 / 43.6 | 31.4 / 42.2 |
| images | 73.2 / 88.0 | 73.9 / 81.6 | 1.2 / 5.6 | 1.3 / 5.0 | 158.7 / 177.4 | 160.1 / 170.8 | 14.3 / 24.7 | 14.6 / 34.3 |
| unfinished | 70.1 / 72.6 | 67.9 / 83.3 | 1.0 / 1.8 | 1.1 / 1.9 | 158.6 / 171.8 | 158.6 / 167.7 | 18.4 / 21.2 | 18.1 / 21.0 |
| Release checklist | 72.6 / 76.1 | 95.1 / 100.8 | 1.1 / 5.5 | 1.1 / 5.0 | 160.8 / 168.9 | 160.3 / 171.7 | 15.3 / 23.2 | 15.8 / 22.9 |
| one-diagram | 71.1 / 74.1 | 92.9 / 97.0 | 1.1 / 5.0 | 1.1 / 5.0 | 158.4 / 166.6 | 159.9 / 175.9 | 18.4 / 35.5 | 18.2 / 37.5 |
| mixed-diagrams | 67.3 / 79.6 | 97.2 / 101.5 | 1.0 / 1.6 | 0.9 / 1.6 | 158.2 / 165.2 | 159.7 / 169.1 | 13.5 / 20.1 | 14.1 / 15.7 |
| ten-diagrams | 74.8 / 75.0 | 93.3 / 102.9 | 1.1 / 2.0 | 1.3 / 1.6 | 159.9 / 166.9 | 165.7 / 172.1 | 14.9 / 19.7 | 15.3 / 18.0 |
| duplicates | 68.6 / 76.5 | 81.6 / 96.2 | 1.3 / 2.4 | 1.3 / 2.4 | 158.6 / 169.4 | 163.3 / 176.4 | 18.0 / 20.4 | 16.5 / 18.1 |
| unsupported | 69.0 / 75.4 | 65.8 / 78.6 | 1.0 / 1.7 | 1.0 / 1.9 | 159.9 / 169.1 | 158.4 / 163.7 | 11.9 / 20.2 | 16.7 / 18.0 |
| line-limit | 67.3 / 75.8 | 65.7 / 83.0 | 53.0 / 85.1 | 50.3 / 77.9 | — | — | 92.6 / 95.1 | 89.9 / 95.0 |

## Changing the diagram itself

The last fence is open at EOF. In Edit, extend the flow with a valid edge, leave a second edge incomplete, then finish it. In the eight-fence case the other seven diagrams must stay decoded on the stack. Each row is six paired samples. Text is the first matching new source in the DOM (including the disclosure); ready additionally requires the correct decoded image count. The incomplete edge must fall back to source, and the repaired edge must render again.

| Fences | Edit | Base source, median (range) | Stack input | Stack source | Stack ready | Stack PNGs |
|---:|---|---:|---:|---:|---:|---:|
| 1 | new edge | 159 (158–165) | 1 (1–1) | 179 (149–187) | 307 (297–309) | 1 |
| 1 | incomplete edge | 159 (156–163) | 1 (1–1) | 158 (155–169) | 159 (156–170) | 0 |
| 1 | repaired edge | 160 (150–166) | 1 (1–2) | 187 (158–193) | 317 (302–329) | 1 |
| 8 | new edge | 157 (153–164) | 1 (1–2) | 181 (160–186) | 302 (293–319) | 8 |
| 8 | incomplete edge | 162 (152–164) | 1 (1–1) | 159 (157–161) | 159 (157–162) | 7 |
| 8 | repaired edge | 164 (161–166) | 1 (1–4) | 186 (180–193) | 321 (316–325) | 8 |

## Input that must not become an editor

From the open request through the expected refusal and byte-for-byte disk check; no document model or focused editor. The raw control deliberately does not open these as plain documents.

| Input | Bytes | Base, median (range) | Stack, median (range) |
|---|---:|---:|---:|
| invalid-utf8 | 11 | 32 (29–45) | 34 (30–44) |
| nul | 13 | 33 (28–47) | 37 (32–41) |
| byte-limit | 5,242,881 | 27 (23–44) | 31 (29–36) |

## CPU and physical footprint

A separate experiment, three fresh processes per cell. Median sampled peak increase / settled increase in MiB above the same process’s empty window; CPU is observed user + system milliseconds from opening the fixture through 750 ms after its verified result. Samples sum Search and its responsible/descendant processes, including attributable WebContent, GPU and Networking. Approximately 25 ms between samples plus collection time: short-lived processes can be missed, and retained WebKit memory can outlive the worker. These are not system-wide measurements or peak allocation counters.

| Fixture | Raw peak / settled | Base peak / settled | Stack peak / settled | Raw CPU | Base CPU | Stack CPU |
|---|---:|---:|---:|---:|---:|---:|
| short | 269.5 / 268.5 | 270.7 / 269.6 | 267.7 / 266.3 | 487 | 519 | 488 |
| large-log | 305.9 / 290.9 | 306.6 / 289.1 | 303.9 / 292.3 | 543 | 568 | 608 |
| ten-diagrams | 272.9 / 272.3 | 275.6 / 274.5 | 417.5 / 320.0 | 505 | 491 | 847 |

## Unchanged default path against pre-feature Search

Separate matched release builds; same normal `split/open` and `eval` verbs, file bytes, window size, and marker. No feature flag written. Four fresh processes per build, alternating build order; each first opens the same short note. Unlike the main corpus these builds do not include the DEBUG-only Markdown probe.

| Fixture | Before #2286 | After #2286, default off |
|---|---:|---:|
| first | 176 (170–181) | 177 (162–180) |
| short | 86 (81–90) | 85 (81–89) |
| readme | 89 (81–91) | 83 (82–89) |
| prose | 83 (82–90) | 84 (79–88) |
| large-log | 95 (91–96) | 93 (89–99) |
| mixed-diagrams | 85 (83–89) | 91 (75–92) |

See [method and commands](README.md), [machine-readable observations](samples.json.gz), and the [raw](raw.png), [base](base.png), and [stack](stack.png) captures of the same file.
