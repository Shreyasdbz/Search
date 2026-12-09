# GitHub PR status on tabs: review evidence

Search `d6e6d21d28c5450e3fffb6554d876dc1e0bb4ab5`, based on `driceroland/Search` `82952512`. Recorded on arm64, macOS 27.2.1 (26B131), Swift 6.4.2. These files live on the fork, outside the feature diff.

## Reproduce

From a checkout of the feature commit:

```sh
swift test --filter PullRequestStatusTests
swift test --filter 'PullRequestStatusTests|SettingsIndexTests|IconColumnTests|FoldIconsEdgeTests|TabBarCrossTests|SplitTabCrossTests|PinSplitTests' --skip SettingsIndexTests.testHalfAsLong
SEARCH_DEV=1 SEARCH_SIGN_IDENTITY=- ./build.sh debug
codesign --verify --strict build/Search.app
python3 /path/to/verify_rendered_tabs.py /path/to/output
```

The first command uses simulated WebKit documents and does not depend on a real PR’s state. The packaged check uses `Tests/split_view.py` to start the actual app in a disposable probe profile. Pillow is used by the review script to read the PNGs, not by Search. The script verifies stroke colors in the app-reported frame of **each** tab, excluding the favicon and close slot. Its reference colors are from this Mac’s PNGs. The check intentionally fails if GitHub changes the pages, their state, or markup so that an expected badge is missing.

## Results

- 63 related Swift tests passed. `SettingsIndexTests.testHalfAsLong` was run separately on both the PR and clean upstream: **114 rows vs. a budget of 112** on each. This switch adds a line inside an existing group.
- Negative control: temporarily removing only `pullRequestRead == read` made `testInPageNavigationAndSwitchInvalidatePendingReads` fail twice: `XCTAssertNil failed: "draft"` after the tab’s address went away and came back, and `XCTAssertNil failed: "merged"` after the switch was turned off. Restoring the guard passed both assertions. The same test checks that an active DOM observer is disconnected and stays disconnected on the next PR navigation while disabled.
- [Packaged results](packaged-checks.txt): all eight captures matched all four tab expectations. Public PRs in tab order: [open #2288](https://github.com/driceroland/Search/pull/2288), [draft #2286](https://github.com/driceroland/Search/pull/2286), [merged #1723 / Files](https://github.com/driceroland/Search/pull/1723/files), and [closed #2262](https://github.com/driceroland/Search/pull/2262). The refresh check staged a closed label **only in the probe’s DOM**, then verified a new document and the open badge after reload. No PR was modified on GitHub.
- `swift build`, packaging, strict signature verification, `git diff --check`, and gitleaks for the feature commits passed.

## Captures

[Full window on Files](files-window.png) · [Light](live-light.png) · [Dark](live-dark.png) · [Sidebar](live-column.png) · [Narrow tabs](narrow.png) · [Pinned](with-pin.png) · [Muted](with-speaker.png) · [Loading](loading.png)

[Default off](default-off.png) · [Disabled with PRs open](disabled.png) · [Commits](live-commits.png) · [Locally staged closed](fixture-closed.png) · [After reload](after-refresh.png) · [After navigating to the repository](non-pr.png)

The full-window and layout captures are from the same implementation at `2afcf829`; the subsequent commit changes only tests and the changelog. The header detail is a crop of the full-window PNG. Live verification used public, signed-out GitHub pages; private PRs, VoiceOver, Intel, and macOS 14 were not exercised.
