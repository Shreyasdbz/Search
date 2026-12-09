### When a shortcut or another control needs the room

The badge fits **inside the title’s remaining space**. The number, buttons and leading indicators are laid out first. If there isn’t room for the 12-point mark, its gap, and a readable title, Search draws the original title alone. This also applies to each pane of a split and to titles beside expanded icon tiles.

| What shares the tab | What happens |
| --- | --- |
| ⌘1–9, or ⌃1–9 when the space and tab keys are swapped | The number keeps its slot. Pins, folded group headings, and a split’s single shortcut keep their usual numbering. |
| Close or put-down, speaker/mute, loading, pinned-page peek | These keep their existing hit targets or slots. The sidebar also leaves the badge outside the hover-close fade. |
| Domain at rest, memory on hover, editable address, custom or tidy title | The visible address or memory readout takes precedence. Editing replaces the title and badge together. A long page title can truncate normally. |
| Split View | Each pane fits independently after its number, close button, speaker or ring, layout map, question dot, popup or translation sign. |
| Private/script, recording, camera/mic, blocked popups, translation | Existing indicators consume their own space. There is no separate list of widths to keep in sync with the badge. |
| Icon-only tabs, square pins, groups and drag/selection decoration | No badge in the favicon/number slot, pin corners, or group heading. Unread count, sleep moon, agent dot, peek, reading progress, selection outline and drop indicators keep their existing layers. |

#### Reproduce

From feature commit `1149d9fd33eb71f082d68007cea51936e21501bb`, build the debug app and run:

```sh
swift test --filter PullRequestStatusTests
swift test --filter 'PullRequestStatusTests|TabShortcutHintTests|SpaceShortcutHintTests|IconColumnTests|FoldIconsEdgeTests|TabBarCrossTests|SplitTabCrossTests|PinSplitTests|NarrowStripTests|TabEditAsideTests|PinSpeakerTests|PinNumberBackTests|AtRestTests|BlockedPopupsTests|TabCaptureTests|FoldTitleTests|MutedTabRestoreTests|SplitLayoutTests|TidyTitlesTests|testPullRequestStatusIsOptInAndFindable'
swift test --filter NarrowColumnTests
SEARCH_DEV=1 SEARCH_SIGN_IDENTITY=- ./build.sh debug
codesign --verify --strict build/Search.app
python3 /path/to/verify_shortcut_layout.py /path/to/output
```

Keep `verify_rendered_tabs.py` beside `verify_shortcut_layout.py`; they share the public test URLs and stroke colors. The script needs Pillow to inspect PNGs. The app has no new dependencies.

- 141 related Swift tests passed together; all three `NarrowColumnTests` passed separately. When included in the same batch, two existing narrow-column assertions could not find their fixture row at width 232 on both the PR and clean upstream `82952512`. The new four-pane assertion was also rerun in the feature suite.
- The hidden packaged app received AppKit modifier-change and key events. Both ⌘2 and the swapped ⌃2 focused the numbered PR. Releasing the modifier restored the original tab strip pixel for pixel.
- At a 760-point window width with four numbered PRs and one muted tab, the **entire captured strip** with detection enabled was pixel-identical to the strip with detection disabled. The same comparison passed on the collapsed icon column. In wider rows, numbers and all four status shapes appeared together. The expanded icon column, full sidebar, address-at-rest and split screenshots use the same four public PRs.
- Native render fixtures exercise a split with a hovered close target and number, then add mute, blocked popup and translation together; the mark disappears and comes back as the space changes. Another fixture contrasts two and four panes in a one-line sidebar. Title fixtures cover a long title, full domain, memory readout and the sidebar close fade.
- The component inventory above also includes cases checked in source rather than reproduced together on a live PR: real camera/mic use, private/agent marks, pinned peeks, unread counts, drag/drop overlays and multi-selection. These do not borrow the badge's slot.
