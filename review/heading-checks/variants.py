"""Run in a clean scratch checkout of the candidate. Compiles one instrumented test fixture."""
import os, re, subprocess as sp
from pathlib import Path

test = Path("Tests/SearchTests/TabGroupDragOutTests.swift")
assert Path.cwd().name=="Search-2487-control"
original = test.read_text()
def replace(code, anchor, change):
    assert code.count(anchor) == 1,anchor
    return code.replace(anchor, change)

code=replace(original,'        let prefs = Shared.prefs','''        let prefs = Shared.prefs
        let mode = ProcessInfo.processInfo.environment["VARIANT"]
        if mode == "reduced" { Motion.testReduceMotion = true }
        if mode == "narrow" { prefs.sideWidth = 140 }
        if mode == "space" { prefs.usesSpaces = true; prefs.spaceHeading = true }
        if mode == "right" { prefs.sidePosition = .right }''')
code=replace(code,'        TabDrag.testPointer = window.convertPoint(toScreen: point)', '''        let variant = ProcessInfo.processInfo.environment["VARIANT"]
        var point = point
        if variant == "miss", type == .leftMouseDown { point.x = 5 }
        if variant == "cancel", type == .leftMouseDragged, CarryGuard.count == 1 {
            try escape(in: window, flags: keys)
        }
        if variant == "no-guide", type == .leftMouseDragged { point.x = 5 }
        TabDrag.testPointer = window.convertPoint(toScreen: point)
        if variant == "rejected", type == .leftMouseUp { TabDrag.testPointer = .zero }''')
code=replace(code,'        try await Task.sleep(for: .milliseconds(30))','''        try await Task.sleep(for: .milliseconds(variant == "fast" ? 2 : 30))''')
code=replace(code,'width: browser.prefs.columnWidth, height: height)','width: browser.prefs.columnWidth, height: ProcessInfo.processInfo.environment["VARIANT"] == "short" ? 275 : height)')
cases="TabGroupDragOutTests/test(MovingAGroupFromItsHeading|OptionCopyingAFoldedGroupFromItsHeading|HeadingEscapeThenOptionReleasedBeforeMouseUp)"
errors=[]
try:
    test.write_text(code)
    for mode in ["normal","space","short","fast","narrow","right","reduced","miss","cancel","no-guide","rejected"]:
        cmd=["swift","test","--jobs","4","--filter",cases]
        if mode!="normal": cmd+=["--skip-build"]
        log=Path(__file__).resolve().parent/"results"/f"candidate-{mode}.log"
        with log.open("w") as f:
            run=sp.run(cmd,env={**os.environ,"VARIANT":mode},stdout=f,stderr=sp.STDOUT)
        text=log.read_text()
        print(mode,"exit",run.returncode,"passed",len(re.findall(r"Test Case .* passed ",text)),"failed",len(re.findall(r"Test Case .* failed ",text)),flush=True)
        if "Executed 3 tests" not in text:
            print(text[-1400:])
            raise SystemExit(1)
        expected={"miss":("pickup of ","carries=0"), "cancel":("guide before ","carries=0"),
                  "no-guide":("guide before ","carries=1","guide=nil")}
        failures=[l for l in text.splitlines() if 'error: -[SearchTests' in l]
        if mode in expected:
            if not (run.returncode==1 and len(failures)==3 and len(re.findall(r"Test Case .* failed ",text))==3
                    and all(all(field in line for field in expected[mode]) for line in failures)):
                errors.append(mode)
        elif mode=="rejected":
            if not (run.returncode==1 and len(failures)==3 and len(re.findall(r"Test Case .* failed ",text))==3
                    and sum("no new group after release" in line for line in failures)==2
                    and sum("XCTAssertEqual failed" in line for line in failures)==1):
                errors.append(mode)
        elif run.returncode!=0:
            errors.append(mode)
finally:
    test.write_text(original)
if errors: raise SystemExit(str(errors))
