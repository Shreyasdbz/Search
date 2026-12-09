#!/usr/bin/env python3
"""Static macOS census. Run: python3 size-census.py > size-census.json"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import plistlib
import stat
import struct
import subprocess


def census(app):
    files = {}
    seen = set()
    links = Counter()

    def visit(directory):
        for path in sorted(directory.iterdir()):
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                links["symlink_paths"] += 1
                links["symlink_target_string_bytes_excluded"] += info.st_size
            elif stat.S_ISDIR(info.st_mode):
                visit(path)
            elif stat.S_ISREG(info.st_mode):
                inode = (info.st_dev, info.st_ino)
                if inode in seen:
                    links["hardlink_aliases"] += 1
                    links["hardlink_alias_bytes_excluded"] += info.st_size
                else:
                    files[path.relative_to(app).as_posix()] = info.st_size
                    seen.add(inode)
            else:
                raise ValueError(f"Unexpected non-regular file: {path}")

    visit(app)
    return files, links


def by_content(app, files):
    """Secondary metric: one copy of each byte-identical whole file."""
    groups = defaultdict(list)
    for path, size in files.items():
        groups[size].append(path)
    total = 0
    for size, paths in groups.items():
        if len(paths) == 1:
            total += size
            continue
        hashes = set()
        for path in paths:
            digest = sha256()
            with (app / path).open("rb") as f:
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    digest.update(block)
            hashes.add(digest.digest())
        total += size * len(hashes)
    return total


def members(archive):
    """ASAR: read header only; packed leaves are offsets relative to payload."""
    with archive.open("rb") as f:
        _, header_size, _, json_size = struct.unpack("<IIII", f.read(16))
        tree = json.loads(f.read(json_size))
    start = 8 + header_size
    end = archive.stat().st_size
    entries = {}

    def visit(prefix, nodes):
        for name, node in nodes.items():
            path = prefix + name
            if "files" in node:
                visit(path + "/", node["files"])
            elif not node.get("unpacked") and "link" not in node:
                offset = start + int(node["offset"])
                size = node["size"]
                if not start <= offset <= offset + size <= end:
                    raise ValueError(f"Invalid packed entry {path}")
                entries[path] = (offset, size)

    visit("", tree["files"])
    return entries


def subtree(files, path):
    return {k: v for k, v in files.items() if k == path or k.startswith(path + "/")}


def inspect(app):
    files, links = census(app)
    info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
    exe = "Contents/MacOS/" + info["CFBundleExecutable"]
    out = {
        "bundle_path": str(app),
        "version": info["CFBundleShortVersionString"],
        "build": info["CFBundleVersion"],
        "main_executable_archs": subprocess.check_output(
            ["/usr/bin/lipo", "-archs", app / exe], text=True
        ).split(),
        "main_executable_bytes": files[exe],
        "unique_regular_files": len(files),
        "symlink_paths": links["symlink_paths"],
        "hardlink_aliases": links["hardlink_aliases"],
        **links,
        "logical_bytes": sum(files.values()),
        "unique_whole_file_content_bytes": by_content(app, files),
        "frameworks_bytes_included": sum(subtree(files, "Contents/Frameworks").values()),
    }
    resources = "Contents/Resources/"
    if app.stem == "Visual Studio Code":
        root = resources + "app/"
        product = json.loads((app / root / "product.json").read_text())
        out["commit"] = product["commit"]
        out["extensions"] = {}
        for name in ["markdown-basics", "markdown-language-features", "markdown-math",
                     "mermaid-markdown-features"]:
            folder = root + "extensions/" + name
            entries = subtree(files, folder)
            parts = Counter()
            for path, size in entries.items():
                parts[path[len(folder) + 1:].split("/")[0]] += size
            out["extensions"][name] = {
                "logical_bytes": sum(entries.values()),
                "unique_whole_file_content_bytes": by_content(app, entries),
                "by_top_level_entry": parts,
            }
        out["markdown_document_icon_bytes"] = files[resources + "markdown.icns"]
        asar = members(app / root / "node_modules.asar")
        out["shared_katex_packed_member_bytes"] = sum(
            size for _, size in subtree(asar, "katex").values()
        )
    elif app.stem == "Obsidian":
        archive = app / resources / "obsidian.asar"
        entries = members(archive)
        out["obsidian_asar_bytes"] = archive.stat().st_size
        out["packed_file_or_subtree_bytes"] = {
            name: sum(size for _, size in subtree(entries, name).values())
            for name in ["lib/mermaid.min.js", "lib/codemirror", "lib/codemirror/markdown.js",
                         "lib/mathjax", "lib/prism.min.js", "lib/turndown.js", "app.js"]
        }
        with archive.open("rb") as f:
            offset, size = entries["package.json"]
            f.seek(offset)
            out["bundled_app_version"] = json.loads(f.read(size))["version"]
            f.seek(entries["lib/mermaid.min.js"][0])
            out["mermaid_source_comment"] = f.read(256).splitlines()[0].decode()
    else:
        out["file_bytes"] = files
    return out


if __name__ == "__main__":
    print(json.dumps({
        name: inspect(Path("/Applications") / (name + ".app"))
        for name in ["Visual Studio Code", "Obsidian", "Zed"]
    }, indent=2, sort_keys=True))
