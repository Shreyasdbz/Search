"""Exercise rapid native edits, tab switches and preview remounts in Search.app."""
import argparse
import json
import os
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path.cwd() / "Tests"))
import local_markdown as md
from local_mermaid import fence


def settled(file, pictures, tail):
    def matches(state):
        dom = state.get("dom", {})
        return state["file"] == file.name and dom.get("images") == pictures and dom.get("tail", "").endswith(tail)

    state = md.mounted("sample", matches, interval=.02)
    assert matches(state), state
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    md.sv.use(f"markdown-ui-switches-{os.getpid()}")
    md.sv.APP = str(args.app.resolve())
    md.sv.setup()  # Do not write a value for markdown.local.
    fixtures = Path(md.sv.SUPPORT, "markdown-fixtures")
    fixtures.mkdir(parents=True)
    first = fixtures / "diagram.md"
    second = fixtures / "other.md"
    original = "# Draft\n\n```mermaid\nflowchart LR\nA[First] --> B"
    first.write_text(original)
    second.write_text("# Other note\n\n" + fence('pie title Progress\n"Ready" : 8\n"Open" : 2') + "\n\nOther tail.")
    samples = {}
    try:
        md.sv.launch()
        assert md.bench("resize", width=1180, height=760, steps=1)["size"] == [1180, 760]
        raw = md.opened(first)
        samples["defaultOff"] = settled(first, 0, "A[First] --> B")
        assert not samples["defaultOff"]["document"] and samples["defaultOff"]["dom"]["scheme"] == "file:"
        md.bench("split", action="close", id=raw)
        assert md.probe("setting", enabled=True)["enabled"]
        first_tab = md.opened(first)
        assert settled(first, 1, "A[First] --> B")["document"]
        md.edit_mode(True)
        settled(first, 1, "A[First] --> B")
        assert md.probe("focus")["focused"]
        start = perf_counter()
        for addition in ("\nB -->", " C[Latest]", "\nC --> D[Done]"):
            md.probe("append", text=addition)
        samples["burstInputMs"] = round(1000 * (perf_counter() - start), 2)
        other_tab = md.opened(second)
        samples["otherTab"] = settled(second, 1, "Other tail.")
        assert samples["otherTab"]["dom"]["heading"] == "Other note"
        md.bench("select", id=first_tab)
        samples["returnToDraft"] = settled(first, 1, "C --> D[Done]")
        assert md.probe("focus")["focused"]
        # The native undo manager groups this synthetic burst before the tab switches.
        md.probe("undo")
        samples["undo"] = settled(first, 1, "A[First] --> B")
        md.probe("redo")
        samples["redo"] = settled(first, 1, "C --> D[Done]")
        md.edit_mode(False)
        samples["previewAgain"] = settled(first, 1, "C --> D[Done]")
        assert not samples["previewAgain"]["focused"]
        md.edit_mode(True)
        samples["editAgain"] = settled(first, 1, "C --> D[Done]")
        assert md.mounted("state", lambda s: s.get("focusedEditor"))["focusedEditor"]
        assert first.read_bytes() == original.encode()
        assert md.probe("save")["handled"]
        assert first.read_bytes() == (original + "\nB --> C[Latest]\nC --> D[Done]").encode()
        md.bench("split", action="close", id=first_tab)
        md.bench("split", action="close", id=other_tab)
        assert all(check["pass"] for check in md.checks)
        samples["binarySHA256"] = md.binary_sha256()
        args.output.write_text(json.dumps(samples, indent=2) + "\n")
    except BaseException:
        md.checks.append({"pass": False})
        raise
    finally:
        md.cleanup()


if __name__ == "__main__":
    main()
