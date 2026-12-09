
trials — all times in milliseconds. Input/live: median of three edits in each process, then median across six.
| Fixture | Open before / after | Input before / after | Live before / after | Paired live Δ (range) |
|---|---:|---:|---:|---:|
| short | 137.2 / 146.5 | 0.9 / 0.9 | 157.8 / 160.0 | +2.1 (-5.9 to +12.4) |
| readme | 136.8 / 134.2 | 1.4 / 1.3 | 174.4 / 167.8 | -5.4 (-14.4 to +4.2) |
| images | 136.6 / 123.8 | 1.2 / 1.1 | 163.1 / 160.5 | -1.3 (-7.0 to +3.9) |
| unicode-crlf | 120.0 / 156.1 | 1.2 / 1.3 | 159.7 / 160.4 | +0.1 (-4.1 to +13.4) |
| prose | 135.3 / 143.1 | 1.7 / 1.6 | 285.1 / 255.8 | -27.4 (-39.3 to -7.7) |
| swift-code | 136.4 / 133.6 | 1.4 / 1.5 | 199.5 / 189.8 | -8.7 (-13.4 to +0.6) |
| large-log | 155.0 / 174.1 | 2.5 / 2.5 | 709.7 / 543.6 | -154.3 (-168.4 to -124.6) |
| line-limit | 115.2 / 124.1 | 51.8 / 53.5 | — | — |

snapshot-trials — all times in milliseconds. Input/live: median of three edits in each process, then median across six.
| Fixture | Open before / after | Input before / after | Live before / after | Paired live Δ (range) |
|---|---:|---:|---:|---:|
| short | 111.3 / 106.2 | 1.0 / 0.9 | 158.6 / 160.1 | +2.6 (-11.6 to +4.3) |
| readme | 127.2 / 128.7 | 1.3 / 1.7 | 178.8 / 172.5 | -6.2 (-28.8 to +1.2) |
| images | 121.5 / 119.6 | 1.3 / 1.3 | 162.7 / 163.2 | +0.8 (-8.0 to +4.8) |
| unicode-crlf | 115.5 / 112.7 | 1.4 / 1.6 | 161.0 / 161.3 | -0.7 (-3.9 to +2.6) |
| prose | 122.9 / 122.3 | 1.5 / 4.4 | 291.2 / 219.8 | -74.7 (-83.3 to -64.3) |
| swift-code | 118.7 / 108.2 | 1.4 / 2.6 | 207.5 / 177.9 | -26.6 (-34.5 to -24.3) |
| large-log | 147.8 / 139.5 | 2.4 / 18.0 | 695.6 / 268.3 | -426.4 (-438.8 to -413.4) |
| line-limit | 108.5 / 106.7 | 50.1 / 8.2 | — | — |

draft-trials — all times in milliseconds. Input/live: median of three edits in each process, then median across six.
| Fixture | Open before / after | Input before / after | Live before / after | Paired live Δ (range) |
|---|---:|---:|---:|---:|
| short | 111.5 / 107.9 | 1.1 / 1.0 | 161.0 / 158.3 | -1.0 (-8.7 to +8.6) |
| readme | 125.6 / 121.0 | 1.3 / 1.3 | 175.9 / 164.2 | -14.5 (-15.5 to -6.8) |
| images | 121.5 / 113.0 | 1.2 / 1.2 | 162.6 / 162.6 | -0.8 (-3.3 to +9.4) |
| unicode-crlf | 116.2 / 114.5 | 1.5 / 1.3 | 161.8 / 159.3 | -2.9 (-3.8 to +3.1) |
| prose | 119.5 / 113.9 | 1.6 / 1.6 | 292.0 / 214.8 | -72.1 (-89.8 to -70.0) |
| swift-code | 113.6 / 109.8 | 1.5 / 1.4 | 202.6 / 174.0 | -28.5 (-32.0 to -25.5) |
| large-log | 147.7 / 153.1 | 2.6 / 2.5 | 693.9 / 281.9 | -414.8 (-421.4 to -398.4) |
| line-limit | 110.6 / 102.3 | 50.4 / 5.1 | — | — |

cost: five edits to the large log, including DOM verification and a 750 ms settle, three processes per version:
before {'fiveEditsCpuMs': 2996.1, 'splitBaselineMiB': 258.5, 'peakExtraMiB': 65.4, 'elapsedMs': 4209.5}
after {'fiveEditsCpuMs': 858.5, 'splitBaselineMiB': 258.1, 'peakExtraMiB': 87.2, 'elapsedMs': 2170.1}

draft-cost: five edits to the large log, including DOM verification and a 750 ms settle, three processes per version:
before {'fiveEditsCpuMs': 2928.7, 'splitBaselineMiB': 355.8, 'peakExtraMiB': 0.0, 'elapsedMs': 4168.1}
after {'fiveEditsCpuMs': 957.4, 'splitBaselineMiB': 259.3, 'peakExtraMiB': 87.9, 'elapsedMs': 2247.5}

burst: twelve back-to-back insertions in the near-limit multilingual file, three processes per version:
before insertion median / max: 1052.9 / 1153.8 ms; last insert to verified DOM: 3602.3 ms
after insertion median / max: 100.0 / 114.1 ms; last insert to verified DOM: 846.0 ms

draft-burst: twelve back-to-back insertions in the near-limit multilingual file, three processes per version:
before insertion median / max: 1040.3 / 1080.4 ms; last insert to verified DOM: 3507.9 ms
after insertion median / max: 7.5 / 18.0 ms; last insert to verified DOM: 899.3 ms
