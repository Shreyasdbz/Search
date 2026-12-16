"""Run python3 trace-2487.py from a Search checkout containing 572cc29f.
Use --suite to run all 22 cases before the pair. Only builds and instruments
a disposable archive. Prints no paths or page data.
"""
import os, re, subprocess as sp, sys, tempfile
from pathlib import Path

REV = '572cc29f0a04b8da78ae79f99b9f0f64229a4dbe'
SUITE = "TabGroupDragOutTests"
PAIR = SUITE + "/test(MovingAndOptionCopyingAGroupFromItsHeading|HeadingEscapeThenOptionReleasedBeforeMouseUp)"
def out(*args):
    return sp.check_output(args, text=True, stderr=sp.DEVNULL).strip()

def trace(root):
    def add(name, anchor, extra, before=False):
        path = root/name
        data = path.read_text()
        assert data.count(anchor) == 1, (name, anchor)
        path.write_text(data.replace(anchor, extra+anchor if before else anchor+extra))

    test = 'Tests/SearchTests/TabGroupDragOutTests.swift'
    add(test,'        if keys != nil { NSApp.sendEvent(event) } else { window.sendEvent(event) }',r'''
        if type == .leftMouseDown, let browser = browsers.last {
            let hit = window.contentView?.hitTest(point)
            let kind = hit.map { String(describing: Swift.type(of: $0)).split(separator: "<")[0] } ?? "none"
            let row = browser.columnRows ?? .zero
            let height = window.frame.height
            print("2487 DOWN x=\(point.x) topY=\(height-point.y) rowsTop=\(row.minY) width=\(row.width) groups=\(browser.tabGroups.count) editing=\(browser.editingGroupID != nil) hit=\(kind) windowBound=\(browser.window === window) scale=\(window.backingScaleFactor) screens=\(NSScreen.screens.count) active=\(NSApp.isActive) visible=\(window.isVisible) fits=\(SideBar.measured["fits"] ?? -1)")
        }
        if type == .leftMouseUp { print("2487 UP open=\(CarryGuard.count)") }
''',True)
    add(test,'        if keys != nil { NSApp.sendEvent(event) } else { window.sendEvent(event) }',r'''
        if type == .leftMouseDown { print("2487 LATCH option=\(TabClick.dragCopies)") }
''')
    add(test,'            NSApp.sendEvent(event)',r'''
            print("2487 ESC open=\(CarryGuard.count)")
''',True)
    add('Sources/Search/Side.swift','                .modifier(RowDropMark(line: insertion?.line, id: group.id, compact: icons))',r'''
                .onGeometryChange(for: CGRect.self, of: { $0.frame(in: .global) }) { rect in
                    if !arrangingRows {
                        print("2487 FRAME index=\(browser.tabGroups.firstIndex { $0.id == group.id } ?? -1) rect=\(rect)")
                    }
                }
''')
    add('Sources/Search/TabBar.swift','                            copying = placement != nil && TabClick.dragCopies',r'''
                            print("2487 PICK heading=\(heading != nil) copy=\(copying) start=\(value.startLocation) first=\(value.location)")
''')
    add('Sources/Search/TabBar.swift','                        guard CarryGuard.close(ticket) else { return }',r'''
                        print("2487 END open=\(CarryGuard.count) held=\(held) copy=\(copying) point=\(value.location)")
''',True)
    add('Sources/Search/TabBar.swift','    private func callOff() {',r'''
        if held { print("2487 OFF heading=\(heading != nil) open=\(CarryGuard.count)") }
''')
    add('Sources/Search/RowPlacement.swift','            if next != shown.wrappedValue { shown.wrappedValue = next }',r'''
            if case .group(let id) = source, next != shown.wrappedValue || outside {
                var target = "none"
                if case .group(let anchor) = next?.destination {
                    target = anchor.map { aid in "before \(browser.tabGroups.firstIndex { $0.id == aid } ?? -1)" } ?? "end"
                }
                print("2487 GUIDE index=\(browser.tabGroups.firstIndex { $0.id == id } ?? -1) y=\(point?.y ?? -1) outside=\(outside) target=\(target)")
            }
''',True)
    add('Sources/Search/RowPlacement.swift','        commit = { copy in',r'''
            print("2487 COMMIT hasGuide=\(shown.wrappedValue != nil) outside=\(browser.isPastEdge(TabDrag.shared.pointer(in: browser))) copy=\(copy)")
''')
    add('Sources/Search/Browser.swift','    func placeGroup(_ id: UUID, before anchor: UUID?, copying: Bool) {',r'''
        print("2487 GROUP source=\(tabGroups.firstIndex { $0.id == id } ?? -1) count=\(tabGroups.count) copy=\(copying)")
        defer { print("2487 RESULT source=\(tabGroups.firstIndex { $0.id == id } ?? -1) count=\(tabGroups.count)") }
''')

def run(root,filter,build):
    cmd=['swift','test','--jobs','4','--filter',filter]
    if not build: cmd+=['--skip-build']
    p=sp.Popen(cmd,cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
    active=False
    count=0
    for line in p.stdout:
        if line.startswith('Test Case '):
            active=bool(re.search(r'test(MovingAndOptionCopyingAGroupFromItsHeading|HeadingEscapeThenOptionReleasedBeforeMouseUp)',line))
            if active:
                print(line.strip(),flush=True)
                if 'started.' in line: count+=1
        # swift test may buffer Swift stdout until after XCTest's results.
        if line.startswith('2487 '): print(line.strip(),flush=True)
        if active and 'error: -[SearchTests' in line:
            print("2487 ASSERT", re.search(r'\.swift:(\d+):',line)[1],flush=True)
    result=p.wait()
    print('2487 exit:',result,'target cases started:',count,flush=True)
    if count!=2: raise SystemExit('Probe did not run both cases. Check that the revision builds on this Mac.')
    return result

if __name__=='__main__':
    os.chdir(out("git","rev-parse","--show-toplevel"))
    print('2487', REV[:8], 'macOS',out('sw_vers','-productVersion'),out('swift','--version').splitlines()[0],flush=True)
    with tempfile.TemporaryDirectory(prefix='trace2487-') as tmp:
        root=Path(tmp)
        with sp.Popen(['git','archive',REV],stdout=sp.PIPE) as p:
            sp.run(['tar','-xf','-','-C',tmp],stdin=p.stdout,check=True)
            if p.wait(): raise SystemExit('Fetch PR head 572cc29f first.')
        trace(root)
        suite='--suite' in sys.argv
        result=run(root,SUITE if suite else PAIR,True)
        if suite: result=max(result,run(root,PAIR,False))
        sys.exit(result)
