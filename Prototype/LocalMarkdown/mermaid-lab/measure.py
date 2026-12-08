"""macOS + Xcode CLI tools + Python 3. Run: python3 measure.py [--cache /external/temp/path]

First run downloads pinned npm tarballs to scratch; a populated cache needs no network.
No npm install, lifecycle scripts, local server, VS Code runtime, CDN or repo vendoring.
"""
import argparse
import base64
import gzip
import hashlib
import io
import json
import platform
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINS = {
    ("mermaid", "12.2.0"): "w7nr/SFrLO7BaVTs3dQTvYSV6nYSBj0Yy9DjBhsIJtAcHqRzXSq4Pg32ujHZ/AdWsAMNEvvhbm5dt9E2tOiHzw==",
    ("@mermaid-js/tiny", "12.2.0"): "9bEE+R974NTh1YJlfc6ztgwhy6+9sE+wAFiFrqvSdtlJHdxGfLytQmHYHNpFKmj94+Z+uMicYrQeGXnTTjILAQ==",
    ("mermaid", "12.4.1"): "8uCLCSeow+N6CrNzAB54lbNFipC1DOPXZeOTeSlfvJaNUohg0A9eebmJNxs4Ik/OyEDqmF2thvyCzkwkmNnTtg==",
    ("@mermaid-js/tiny", "12.4.1"): "7J/PqHLNKM3ElSIHuhnmGXZ+Qca9OAQVubhKvAD+6Rd+9OM7mdCBPH6uw4/TcmTqRTThIcOxgwl8WEL/WLdDQA==",
}


def prepare(cache, root, name, version):
    basename = name.split("/")[-1] + "-" + version + ".tgz"
    path = cache / basename
    data = path.read_bytes() if path.exists() else urllib.request.urlopen(
        f"https://registry.npmjs.org/{name}/-/{basename}", timeout=40).read()
    if base64.b64encode(hashlib.sha512(data).digest()).decode() != PINS[name, version]:
        raise ValueError(f"Unexpected digest for {basename}")
    if not path.exists():
        path.write_bytes(data)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        license_text = archive.extractfile("package/LICENSE").read().decode()
        for member in archive:
            path = member.name.removeprefix("package/dist/")
            if path in {"mermaid.tiny.js", "mermaid.min.js", "mermaid.esm.min.mjs"} or (
                    path.startswith("chunks/mermaid.esm.min/") and path.endswith(".mjs")):
                assert ".." not in Path(path).parts
                output = root / path
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(archive.extractfile(member).read())
        return license_text.splitlines()[:3]


def sizes(files):
    data = [p.read_bytes() for p in files]
    return {"files": len(data), "raw": sum(map(len, data)),
            "gzip9_per_file": sum(len(gzip.compress(b, compresslevel=9, mtime=0)) for b in data)}


def run(exe, root, entry, compact=False):
    module = entry.endswith(".mjs")
    boot = ("import mermaid from './" + entry + "';\nglobalThis.mermaid = mermaid;\n") if module else ""
    (root / "check.js").write_text(boot + (HERE / "fixtures.js").read_text())
    # No remote schemes, inline scripts, blob URLs, network connections or frames.
    csp = "default-src 'none'; script-src lab:; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'"
    tag = '<script type="module" src="check.js"></script>' if module else (
        f'<script src="{entry}"></script><script src="check.js"></script>')
    (root / "index.html").write_text(f"""<!doctype html><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="{csp}">
    <body data-compact="{'yes' if compact else ''}">{tag}</body>""")
    result = json.loads(subprocess.check_output([exe, root], timeout=55))
    evidence = result["result"]
    for key in ["flow", "sequence"]:
        assert evidence.get(key, {}).get("kind") == "svg", evidence
    assert evidence["invalid"]["kind"] == "fallback" and evidence["invalid"]["sourceIntact"], evidence
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="mermaid-compat-") as temp:
        scratch = Path(temp)
        cache = args.cache or scratch
        cache.mkdir(parents=True, exist_ok=True)
        exe = scratch / "probe"
        subprocess.run(["swiftc", HERE / "Offline.swift", "-o", exe], check=True)
        report = {"macOS": platform.mac_ver()[0], "machine": platform.machine(), "variants": {}}
        for name, version in PINS:
            root = scratch / (name.split("/")[-1] + "-" + version)
            root.mkdir()
            license_lines = prepare(cache, root, name, version)
            entries = ["mermaid.tiny.js"] if "tiny" in name else ["mermaid.min.js", "mermaid.esm.min.mjs"]
            for entry in entries:
                is_module = entry.endswith(".mjs")
                files = [root / entry] + (list(root.glob("chunks/**/*.mjs")) if is_module else [])
                record = {"size": sizes(files), "licenseHeader": license_lines, "run": run(exe, root, entry)}
                report["variants"][version + " " + entry] = record
                if is_module:
                    # Retest the observed subset alone. Entry still names other, absent chunks.
                    touched = run(exe, root, entry, compact=True)["resources"]
                    subset = scratch / ("subset-" + version)
                    subset.mkdir()
                    subset_files = []
                    for resource in sorted(set(p for p in touched if p.endswith(".mjs"))):
                        dest = subset / resource
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(root / resource, dest)
                        subset_files.append(dest)
                    record["flow_sequence_subset"] = {"size": sizes(subset_files), "replay": run(exe, subset, entry, compact=True)}
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
