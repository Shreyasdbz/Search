#!/bin/bash
# Run in a feature worktree after SEARCH_DEV=1 ./build.sh debug. Preserve the
# normal app and package its resources with a size-optimized, probe-enabled binary.
set -eu
out=.build/MarkdownLab/corpus
app="$out/Search.app"
mkdir -p "$out"
flags=(--arch "$(uname -m)" -j 6 -c release --scratch-path "$out/objects" -Xswiftc -Osize -Xswiftc -DDEBUG)
swift build "${flags[@]}" --product Search
ditto build/Search.app "$app"
cp "$(swift build "${flags[@]}" --show-bin-path)/Search" "$app/Contents/MacOS/Search"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
