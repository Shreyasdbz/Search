"""Run from the Search-local-markdown root. Requires installed VS Code and playwright-core."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--mode", choices=["desktop", "renderer"], required=True)
parser.add_argument("--trial", type=int, required=True)
parser.add_argument("--cases", default="short,readme,tables,prose,swift-code,large-log,images,one-diagram,ten-diagrams")
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()
here = Path(__file__).resolve().parent
repo = Path.cwd()
app = Path("/Applications/Visual Studio Code.app/Contents")
resources = app / "Resources/app"
bench = repo.parent / "Search-markdown-evidence/Prototype/LocalMarkdown/corpus/measure.py"
spec = importlib.util.spec_from_file_location("measure", bench)
measure = importlib.util.module_from_spec(spec)
sys.modules["measure"] = measure
spec.loader.exec_module(measure)
playwright = os.getenv("PREVIEW_PLAYWRIGHT") or str(next((Path.home()/".npm/_npx").glob("*/node_modules/playwright-core")))
tempbase = Path(tempfile.gettempdir()) / "opencode"
tempbase.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix="preview-", dir=tempbase) as temp:
    root = Path(temp)
    files = root / "workspace"
    files.mkdir()
    fixtures = {c.name: c.contents for c in measure.fixtures(files)}
    names = args.cases.split(",")
    for name in names:
        (files / f"{name}.md").write_bytes(fixtures[name])
    (files / "first-short.md").write_bytes(fixtures["short"])
    ext = root / "instrument"
    ext.mkdir()
    (ext / "package.json").write_text(json.dumps(dict(name="preview-benchmark", publisher="local",
        version="0.0.1", engines={"vscode": "^1.100.0"}, main="./activate.js")))
    (ext / "activate.js").write_text("exports.activate = () => {};\n")
    shutil.copy(here / "preview-test.cjs", ext / "test.cjs")
    profile = root / "profile"
    settings = profile / "User"
    settings.mkdir(parents=True)
    (settings / "settings.json").write_text(json.dumps({"workbench.startupEditor":"none",
        "update.mode":"none", "telemetry.telemetryLevel":"off", "extensions.autoUpdate":False,
        "extensions.autoCheckUpdates":False, "git.enabled":False, "chat.disableAIFeatures":True}))
    extensions = root / "extensions"
    extensions.mkdir()
    cmd = [str(app / "MacOS/Code"), f"--user-data-dir={profile}", f"--extensions-dir={extensions}",
           f"--extensionDevelopmentPath={ext}", f"--extensionTestsPath={ext/'test.cjs'}",
           "--new-window", "--disable-workspace-trust", "--disable-updates", "--skip-welcome",
           "--skip-release-notes", "--disable-telemetry", "--remote-debugging-port=0", str(files)]
    product = json.loads((resources / "product.json").read_text())
    metadata = dict(version=product["version"], commit=product["commit"], os=platform.platform(),
        cpu=subprocess.check_output(["sysctl","-n","machdep.cpu.brand_string"], text=True).strip(),
        ramBytes=int(subprocess.check_output(["sysctl","-n","hw.memsize"])), mode=args.mode, trial=args.trial,
        fixtures={n:dict(bytes=len(fixtures[n]),sha256=hashlib.sha256(fixtures[n]).hexdigest()) for n in names},
        generatorSha256=hashlib.sha256(bench.read_bytes()).hexdigest(),
        extensionBundleSha256=hashlib.sha256((resources/"extensions/markdown-language-features/dist/extension.js").read_bytes()).hexdigest())
    env = {k:v for k,v in os.environ.items() if not k.startswith(("VSCODE_", "ELECTRON_"))}
    env.update(PREVIEW_PROFILE=str(profile), PREVIEW_FILES=str(files), PREVIEW_PLAYWRIGHT=playwright,
        PREVIEW_OUT=str(args.out.resolve()), PREVIEW_METADATA=json.dumps(metadata))
    subprocess.run(cmd, env=env, check=True, timeout=240)
    result = json.loads(args.out.read_text())
    assert result["complete"], result
