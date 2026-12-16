"""Run from a Search checkout; print and retain the actual XCTest counts."""
from pathlib import Path
import subprocess as sp, re, sys

logs = Path(__file__).resolve().parent / "results"
logs.mkdir(exist_ok=True)
tests = "TabGroupDragOutTests"
heading = tests + "/test(MovingAGroupFromItsHeading|OptionCopyingAFoldedGroupFromItsHeading|Heading.*|FoldedHeadingInTheIconColumnWithReducedMotion)"
required_headings = ["testHeadingEscapeThenOptionReleasedBeforeMouseUp","testMovingAGroupFromItsHeading",
                     "testOptionCopyingAFoldedGroupFromItsHeading","testHeadingReleasedOutsideTheWindow",
                     "testHeadingBelowTheNavigationButtonsInANarrowColumn","testFoldedHeadingInTheIconColumnWithReducedMotion",
                     "testHeadingInAScrollingColumn"]
matrix = "TabGroupDragOutTests|TabGroupDropTests|PinFolderColumnTests|PinFoldersTests|SidebarMergeTests|SidebarSplitDragTests|OptionClickTests|PinDragTests|RowCarryTests|PinStuckTests|FoldedColumnDragTests|GroupPeekTests|PairSeparateTests|IconColumnTests|MovePickedTests|TabSelectionTests|PinSplitTests|PrivateWindowTests|NewTabsPrivateTests|SplitManyTests|DuplicateTabHistoryTests|TabGroupWindowShimTests|GroupCrossClosesTests|ColumnDragPaceTests|ColumnCarryTests|ColumnDragTests|NarrowColumnTests"

def check(name, command, required=()):
    log = logs / (name + ".log")
    with log.open("w") as f:
        r = sp.run(command, stdout=f, stderr=sp.STDOUT)
    output = log.read_text()
    cases = re.findall(r"Test Case '-\[SearchTests\.(\w+) (\w+)\]' (passed|failed|skipped)",output)
    classes = {c for c,t,status in cases}
    names = {t for c,t,status in cases}
    failures = [t for c,t,status in cases if status!="passed"]
    missing = set(required) - classes - names
    print(name, "exit", r.returncode, "tests", len(cases), "classes", len(classes), "missing", sorted(missing), "failed/skipped",failures,flush=True)
    if r.returncode or missing or not cases or failures or len(cases)!=len(set(cases)) or len(re.findall(r"Test Case .* started\.",output))!=len(cases):
        print('\n'.join(l for l in output.splitlines() if 'error:' in l or 'failed:' in l)[-1800:])
        sys.exit(1)
    return sorted(names)

if __name__ == "__main__":
    for action in sys.argv[1:] or ["suite","repeat","matrix"]:
        if action=="suite":
            check("fix-suite",["swift","test","--filter",tests],required_headings)
        elif action=="matrix":
            check("fix-matrix",["swift","test","--skip-build","--filter",matrix],matrix.split("|")+["testPrivateTabCannotBeCopiedIntoAPinFolder","testMixedSelectionCannotPartlyCopyIntoAFolder"])
        elif action=="repeat":
            names = check("fix-headings",["swift","test","--skip-build","--filter",heading],required_headings)
            for name in names:
                check("fix-"+name,["swift","test","--skip-build","--filter",tests+"/"+name],[name])
            for n in range(2,4):
                check(f"fix-headings-{n}",["swift","test","--skip-build","--filter",heading],names)
            selected = ",".join("SearchTests."+tests+"/"+t for t in names)
            check("fix-fr",["xcrun","xctest","-AppleLanguages","(fr)","-AppleLocale","fr_FR","-XCTest",selected,str(Path.cwd()/".build/debug/SearchTests.xctest")],names)
        else:
            raise ValueError(action)
