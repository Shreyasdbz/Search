# The PR glyphs at their shipping size

![Old Search marks, WebKit references, and corrected native marks enlarged at nearest-neighbor scale](octicon-comparison.png)

## Which originals?

GitHub’s PR headers use the **16-unit** Octicons, not the separately drawn 24-unit versions. All four vendored SVGs are byte-for-byte copies from [primer/octicons at 3373ca6](https://github.com/primer/octicons/tree/3373ca66d742139a82ba6cac8e25bde287b79c15/icons). Their `path d` strings also match the open, draft, merged and closed GitHub headers saved during the first live check. The app ships these local vectors and their license. The glyph occupies the same 12 pt slot as before; the surrounding text and controls aren't part of its silhouette.

## What was off?

Coordinates here refer to the 16 × 16 design grid, with y increasing downwards.

- **Open:** the old chevron was drawn with two 1.6-unit strokes and the curved stem met its tip. GitHub’s arrowhead is filled, with a flat back at x=10, a short horizontal shoulder and a vertical right stem. The left stem also moves from x=3 to 3.75; the lower nodes move from y=13 to 12.75. At Retina tab size, that left-stem shift is over one backing pixel. The green was already right: `#1a7f37` / `#3fb950` (light/dark).
- **Draft:** the old right-hand dot centers were at y=2 and 6.5. The reference centers are 3.25 and 7.5, on the same x=12.75 axis as the bottom ring. Its holes are slightly smaller: the official node radius is 2.25 with a 0.75-unit hole, versus 2.4 and 0.8 in the old stroke drawing.
- **Merged:** the old left spine reused x=3 from the other icons. GitHub’s merge spine is at x=4.25, with a right-hand junction centered on y=8.25 instead of 9. The reference also finishes the curve with a horizontal segment. This was the largest mask mismatch.
- **Closed:** the original has a centered X with rounded ends and a separate right stem; the old X and stem were drawn on x=12.5 rather than 12.75, and the stem began lower. GitHub’s light closed foreground resolves to `#d1242f`, rather than the previous `#cf222e`; dark `#f85149` already matched. The merged and draft foregrounds also matched both themes.

## How the comparison was made

Rendered the previous native drawing from `1149d9fd` and the corrected SwiftUI view from `d0681915` on a fixed 12 pt grid. Independently rasterized each original SVG in WebKit at 12 or 24 physical pixels using its unchanged `viewBox`. For each raster, coverage overlap is `sum(min(alphaA, alphaB)) / sum(max(alphaA, alphaB))`; no alignment search or colour threshold. The montage uses those alpha masks with the same dark-theme ink, enlarged by nearest neighbour. Small edge-coverage differences remain between native and WebKit rasterization even with identical source paths. The numbers describe these renderers on this Mac, not bit equality on all displays.

| State | 1× before → after | 2× before → after |
| --- | ---: | ---: |
| Open | 57.2% → 96.1% | 50.4% → 95.1% |
| Draft | 77.8% → 94.1% | 71.5% → 92.2% |
| Merged | 45.2% → 95.5% | 41.6% → 94.6% |
| Closed | 69.5% → 96.3% | 64.0% → 94.8% |

[Permanent 1×/2× regression](https://github.com/Shreyasdbz/Search/blob/d06819159e9bf76e3f2eeddeb1d630b3beb08ba9/Tests/SearchTests/PullRequestStatusTests.swift#L251): `swift test --filter testTabGlyphsMatchTheSmallOcticonsAtBothDisplayScales`. Set `SEARCH_RENDER_DIR` to an existing directory to export transparent PNGs. A separate check ran the packaged arm64 app against four public PRs, captured normal-size tab strips in light and dark, and compared the rendered states in each tab before and after refresh/disable/navigation. The draft page used previously is now open; the refreshed captures use primer/react#8993 for draft.
