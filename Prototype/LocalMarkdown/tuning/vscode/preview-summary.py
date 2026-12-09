"""Summarize the two independent benchmark series; print medians and ranges in milliseconds."""
import json
from pathlib import Path
from statistics import median

here = Path(__file__).resolve().parent
groups = {mode: [json.loads((here / f"preview-{mode}-{i}.json").read_text()) for i in range(6)]
          for mode in ["renderer", "desktop"]}
reference = groups["desktop"][0]
for mode, runs in groups.items():
    for run in runs:
        assert run["complete"] and run["mode"] == mode
        assert run["fixtures"] == reference["fixtures"]
        assert run["extensionBundleSha256"] == reference["extensionBundleSha256"]
        assert all([s["stage"] for s in rows] == ["first", "edit", "edit", "edit"] for rows in run["samples"].values())

def metric(mode, name, stage, key):
    values = [s[key] for run in groups[mode] for s in run["samples"][name] if s["stage"] == stage]
    assert len(values) == (6 if stage == "first" else 18)
    return f"{median(values):.2f} ({min(values):.2f}–{max(values):.2f})"

for mode, columns in [("desktop", [("first","textMs"), ("first","readyMs"), ("edit","ackMs"), ("edit","readyMs")]),
                      ("renderer", [("first","ms"), ("edit","ms")])]:
    print(mode)
    for name in ["first-short", *reference["fixtures"]]:
        print("| " + " | ".join([name] + [metric(mode, name, stage, key) for stage, key in columns]) + " |")
