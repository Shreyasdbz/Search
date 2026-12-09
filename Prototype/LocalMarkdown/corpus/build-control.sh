#!/bin/bash
# Source checkout (82952512 or PR head), packaged parent app template, destination.
# Reuses the template's resources and metadata on both sides; the binary is a
# standard -Osize release, without the extra DEBUG flag used by measure.py.
set -eu
src="$1"
template="$2"
out="$3"
mkdir -p "$out"
scratch="$out/objects"
flags=(--arch "$(uname -m)" -j 6 -c release --scratch-path "$scratch" -Xswiftc -Osize)
swift build --package-path "$src" "${flags[@]}" --product Search
ditto "$template" "$out/Search.app"
strip -x -o "$out/Search.app/Contents/MacOS/Search" "$(swift build --package-path "$src" "${flags[@]}" --show-bin-path)/Search"
codesign --force --sign - "$out/Search.app"
