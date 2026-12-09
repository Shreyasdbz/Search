# Markdown review captures and checks

The screenshots are real Search windows captured from installed-style debug app bundles. They show `survey.md` (headings, table, task list and an unsaved edit) and `release.md` (the same fenced flowchart on parent and stack). The additional stack fixtures show an invalid fence followed by a valid sequence, and an 80/20 pie. The probes checked the mounted DOM and verified the unsaved survey edit was absent from disk until Save. Vision OCR checked the visible labels in the PNGs. The capture manifests identify the source revisions and binary hashes.

The width follow-up shows the same `field-plan.md` at 1180 pt: the [centered reading column](plan-centered.png) is 708 CSS px, and [Full Width](plan-full-width.png) uses 1116 px with 32 px on each side. The underlying text stays left-aligned. The packaged test checks centering, page overflow and the available width at 700, 960 and 1180 pt.

To reproduce, build each branch with `SEARCH_DEV=1 ./build.sh debug`. From the parent worktree run `python3 -B /path/to/capture.py base OUTPUT_DIRECTORY`. Run with `stack` from the stacked worktree. Use the same output directory, then run `swift verify-pixels.swift OUTPUT_DIRECTORY`.

`release.py` uses the common Bench verbs on a signed release app, with no Markdown-specific DEBUG probe. It looks for the document heading, source disclosure and trailing text in the window pixels. On the stack it also requires the actual flowchart labels and the absence of the closed fence's source in those pixels. The baseline release uses `corpus/raw_control.py` separately with default preferences.

## What changed during review

- With two dirty tabs in a group, **Discard Changes → Cancel** previously reset the first draft even though the group stayed open. The regression test drove the real group-close method and answered the two alerts. It failed with `["saved", "pending 1"]` before the fix and passed with both drafts intact afterward. Group close, window close and quit now share the deferred-discard path. Restart to Update schedules its helper only after the quit is committed.
- Reopening the same file via external delivery with reuse enabled now respects the Markdown switch. The packaged check disables the switch while the draft exists, verifies a raw tab opens, then re-enables and finds the original dirty draft.
- Mermaid now leaves a failed WebKit evaluation uncached. A renderer-reported parse rejection still shows the per-block fallback. Good neighbors, the plain-note path, exact source and image text are covered by the WebKit and packaged checks.

The [earlier corpus](../corpus/REPORT.md) and [tuning measurements](../tuning/README.md) are pinned to the builds that produced them. They are separate from the regression results for this review.

## Review limits

The final targeted suites include tab/group close, quit and updater tests, native documents and previews, file routing, and Reader Markdown. The wider suite attempts stopped without a green result, including on untouched upstream. The named checks record these as broader runs with timeouts/host-dependent failures, not passing CI. The isolated download check passed on retry, and the Settings row-budget assertion failed on both upstream and the parent. The visible system Save As panel opened, but automation did not complete its acceptance on the desktop; Swift tests separately exercise retargeting and later saves. No macOS 14 or Intel runtime was tested.

Two interactions are worth calling out: the held Back menu lists WebKit entries, while simple Back/Forward also crosses the local native-document boundary; diagram promotion preserves a numeric scroll offset, so an image growing or shrinking above it can change which text is at that offset.
