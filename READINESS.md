# Draft-exit verification — Search #2324

**Search 1.0.28:** upstream `4eea469a`, PR `a4e123a7`. Apple silicon,
macOS 27.2.1. The packaged tests ran in isolated Search profiles.

## Final result

- `fresh_window_matrix.py`: **84 passed**, across 17 restart scenarios.
- `fresh_window.py`: **15 passed**. Related app suites: `profiles_one_window`
  (53), `mirror_tabs` (31), `data_loss_1458` (37), `space_links` (14).
- Supplemental probes: **21 passed**. They cover an external link that
  cold-launches into a browser tab, Spaces off and re-enabled, a split
  kept while temporarily disabled, recovery of both `windows.json` and a
  profile session from backup, an actual isolated `SIGKILL` after a newer
  group colour reaches disk, reading stock 1.0.27 saves in the new app,
  and a group containing a Unicode-named HTML file and Search’s History.
- `Tests/relaunch_probe.sh`: **5/5** automatic launches of the replacement
  probe bundle. This exercises the updater's LaunchServices handoff;
  the stock-build migration probe exercised the real app's session reads.
- **140 targeted Swift tests passed** on the final commit. The broad earlier
  run still has the upstream Settings row-budget failure documented in the PR.

## Gap found and fixed

A group in an independent secondary window kept its profile's original
file owner. If that owner was tucked behind a different profile, the first
patch dropped the visible profile anyway. `merged-owner-chain` failed on
`d5048b59` and passes on `a4e123a7`. The retained windows now follow both
ownership and merged-window membership, including when one leads to the other.

## Boundaries and upstream controls

- `local_paths.py` reports the same six failures on upstream and the PR here:
  the test compares the literal Unicode file URL while the loaded/saved URL
  uses a decomposed filename. The supplemental group probe compares the actual
  file and verifies that both it and the built-in page restore.
- Two valid but deliberately mixed mirrored snapshots alone cannot prove
  whether an entry seen only in the secondary file was just opened or just
  closed. Both probes recover one copy in each window. The stale-close case
  is tracked separately in [#2327](https://github.com/driceroland/Search/issues/2327).
  The interrupted-save probe above tested a real kill, but the precise
  mirrored ambiguity is a constructed cross-file checkpoint.
- No macOS 14 or Intel host, live two-Mac iCloud sync, or machine-wide
  restart was tested.

## Run the supplemental probes

After `./build.sh debug` in a Search checkout, with a packaged stock 1.0.27
build available separately:

```sh
PYTHONPATH="$PWD/Tests" SEARCH_2324_OLD_APP=/path/to/stock-1.0.27/Search.app \
  python3 /path/to/evidence/ready-checks.py direct-link features-off recover abrupt upgrade page-types
```

The separate `mixed-closed-twin` and `mixed-new-twin` cases characterize
the recovery policy described above. They are excluded from the 21-check count.
