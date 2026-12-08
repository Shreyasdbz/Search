import AppKit
import ImageIO
import WebKit

let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath, isDirectory: true)
let fixtures = root.appendingPathComponent("fixtures")
let bars = fixtures.appendingPathComponent("bars.png")
let renderBase = URL(string: "https://fixture.invalid/")!
func now() -> Double { ProcessInfo.processInfo.systemUptime * 1000 }

let gallery = (1...32).map { String(format: "gallery/tile-%02d.png", $0) }
let allowed = Set(["bars.png"] + gallery)
func localImage(_ url: URL) -> URL? {
    let path = String(url.path.dropFirst())
    guard allowed.contains(path), url.absoluteString == renderBase.absoluteString + path else { return nil }
    return fixtures.appendingPathComponent(path)
}
// Exact known fixture paths only; the web process is never given a directory or file URL.
final class Asset: NSObject, WKURLSchemeHandler {
    let png = try! Data(contentsOf: bars)
    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        guard let url = task.request.url else {
            task.didFailWithError(URLError(.resourceUnavailable)); return
        }
        let path = String(url.path.dropFirst())
        let bytes: Data
        if url.absoluteString == "lab-asset://image/bars" { bytes = png }
        else if allowed.contains(path), url.absoluteString == "lab-asset://image/" + path,
                let file = try? Data(contentsOf: fixtures.appendingPathComponent(path)) { bytes = file }
        else { task.didFailWithError(URLError(.resourceUnavailable)); return }
        task.didReceive(URLResponse(url: url, mimeType: "image/png", expectedContentLength: bytes.count, textEncodingName: nil))
        task.didReceive(bytes)
        task.didFinish()
    }
    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}
}

@MainActor final class Web: NSObject, WKNavigationDelegate {
    let view: WKWebView
    let world = WKContentWorld.world(name: "LocalMarkdownLab")
    var ready: CheckedContinuation<Void, Never>?
    var diagramLoaded = false
    let dark: Bool
    init(_ rect: CGRect, dark: Bool) {
        self.dark = dark
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.defaultWebpagePreferences.allowsContentJavaScript = false
        config.setURLSchemeHandler(Asset(), forURLScheme: "lab-asset")
        view = WKWebView(frame: rect, configuration: config)
        super.init()
        view.navigationDelegate = self
    }
    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        ready?.resume()
        ready = nil
    }
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        let isShell = ready != nil && action.navigationType == .other
            && action.targetFrame?.isMainFrame == true && action.request.url?.absoluteString == "about:blank"
        decisionHandler(isShell ? .allow : .cancel)
    }
    func shell() async {
        let html = """
        <!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy"
        content="default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; img-src lab-asset:; base-uri 'none'; form-action 'none'">
        <style>
        :root{color-scheme:\(dark ? "dark" : "light");font:16px/1.45 system-ui;background:Canvas;color:CanvasText}
        body{padding:16px clamp(16px,4vw,44px);max-width:760px;margin:auto;overflow-wrap:anywhere}
        h1,h2{line-height:1.15}img,svg{max-width:100%;height:auto}
        blockquote{border-inline-start:3px solid GrayText;padding-inline:12px;margin-inline:0}
        pre,.office-wide{overflow:auto}pre{padding:10px;background:color-mix(in srgb, CanvasText 8%,Canvas)}
        table{border-collapse:collapse}th,td{text-align:left;border:1px solid GrayText;padding:4px 8px}
        svg{display:block}
        </style><main></main>
        """
        await withCheckedContinuation { ready = $0; view.loadHTMLString(html, baseURL: nil) }
    }
    func render(_ source: String) async throws -> [String: Any] {
        let begin = now()
        let page = Markdown.page(source, base: renderBase)
        // Only the exact known fixture URL becomes a registered capability. Other images remain CSP-blocked.
        let title = page.title.map { "<h1>\(Markdown.escape($0))</h1>" } ?? ""
        var html = title + page.html.replacingOccurrences(of: "src=\"https://fixture.invalid/bars.png\"",
                                                            with: "src=\"lab-asset://image/bars\"")
        if html.contains("src=\"https://fixture.invalid/gallery/") {
            for path in gallery {
                html = html.replacingOccurrences(of: "src=\"https://fixture.invalid/\(path)\"",
                                                  with: "src=\"lab-asset://image/\(path)\"")
            }
        }
        let parsed = now() - begin
        if html.contains("class=\"language-mermaid\""), !diagramLoaded {
            let js = try String(contentsOf: root.appendingPathComponent("prototype/mermaid-11.12.2.min.js"), encoding: .utf8)
            _ = try await view.evaluateJavaScript(js + "\n;void 0", in: nil, contentWorld: world)
            diagramLoaded = true
        }
        let script = """
        const main = document.querySelector('main');
        main.innerHTML = html;
        const diagrams = main.querySelectorAll('pre > code.language-mermaid');
        let errors = [];
        if (diagrams.length) {
          mermaid.initialize({startOnLoad:false,securityLevel:'strict', flowchart:{htmlLabels:false},theme:dark?'dark':'default'});
          for (const [i, code] of Array.from(diagrams).entries()) {
            try {
              const {svg} = await mermaid.render('diagram'+i, code.textContent);
              const figure = document.createElement('figure');
              figure.style.margin='0'; figure.innerHTML=svg; code.parentElement.replaceWith(figure);
            } catch(e) { errors.push(String(e)); }
          }
        }
        const imgs = [...main.querySelectorAll('img')];
        for (const im of imgs) im.loading='eager';
        const loaded = await Promise.allSettled(imgs.map(im=>im.decode()));
        const drawn = [...main.querySelectorAll('figure > svg')];
        return {svg: drawn.length, visibleSizeSVG:drawn.filter(s=>s.getBoundingClientRect().height>0 && s.getBoundingClientRect().width>0).length,
          diagramFences:diagrams.length, uniqueSVG:new Set(drawn.map(s=>s.id)).size,
          decoded:loaded.filter((p,i)=>p.status==='fulfilled' && imgs[i].naturalWidth>0).length,
          distinctSources:new Set(imgs.map(i=>i.currentSrc)).size, pixels:imgs.reduce((s,i)=>s+i.naturalWidth*i.naturalHeight,0),
          images:imgs.length, tables:main.querySelectorAll('table').length,errors:errors,
          width:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth,
          height:main.offsetHeight, background:getComputedStyle(document.documentElement).backgroundColor};
        """
        var result = try await view.callAsyncJavaScript(script, arguments: ["html": html, "dark": dark],
                                                       in: nil, contentWorld: world) as! [String: Any]
        result["parseMS"] = parsed
        return result
    }
}

@MainActor final class Native {
    let scroll = NSScrollView()
    let view: NSTextView
    let width: CGFloat
    init(_ rect: CGRect) {
        width = rect.width
        scroll.frame = rect
        view = NSTextView(frame: rect)
        view.isEditable = false
        view.isVerticallyResizable = true
        view.autoresizingMask = .width
        view.textContainerInset = CGSize(width: max(16, (width-760)/2), height: 16)
        scroll.hasVerticalScroller = true
        scroll.documentView = view
    }
    func render(_ text: String) throws -> [String: Any] {
        let begin = now()
        let parsed = try AttributedString(markdown: text, options: .init(interpretedSyntax: .full), baseURL: renderBase)
        let parseTime = now() - begin
        let result = NSMutableAttributedString()
        var previous: Int?
        var pictures = 0
        var pixels = 0
        var sources = Set<URL>()
        var missing = 0
        var tables = Set<Int>()
        var diagrams = Set<Int>()
        for run in parsed.runs {
            let components = run.presentationIntent?.components ?? []
            let block = components.first?.identity
            let fresh = block != previous
            var attributes: [NSAttributedString.Key: Any] = [.foregroundColor: NSColor.labelColor]
            let paragraph = NSMutableParagraphStyle()
            paragraph.paragraphSpacing = 6
            var prefix = "", separator = "\n"
            var size = CGFloat(16), bold = false, italic = false, mono = false
            for component in components {
                switch component.kind {
                case let .header(level): size = level == 1 ? 31 : 23; bold = true
                case let .codeBlock(languageHint): mono = true; if languageHint == "mermaid" { diagrams.insert(component.identity) }
                case .blockQuote: paragraph.headIndent = 14; prefix = "│ "
                case let .listItem(ordinal) where prefix.isEmpty:
                    prefix = components.contains(where: { $0.kind == .orderedList }) ? "\(ordinal). " : "• "
                case .orderedList, .unorderedList: paragraph.headIndent += 14
                case .table: tables.insert(component.identity)
                case let .tableCell(columnIndex) where columnIndex > 0: separator = "\t"
                case .tableHeaderRow: bold = true
                default: break
                }
            }
            paragraph.firstLineHeadIndent = paragraph.headIndent
            if let intent = run.inlinePresentationIntent {
                mono = mono || intent.contains(.code)
                bold = bold || intent.contains(.stronglyEmphasized)
                italic = intent.contains(.emphasized)
                if intent.contains(.strikethrough) { attributes[.strikethroughStyle] = 1 }
            }
            let base = mono ? NSFont.monospacedSystemFont(ofSize: size-2, weight: .regular)
                            : NSFont.systemFont(ofSize: size, weight: bold ? .bold : .regular)
            attributes[.font] = italic ? NSFontManager.shared.convert(base, toHaveTrait: .italicFontMask) : base
            attributes[.paragraphStyle] = paragraph
            if let url = run.link { attributes[.link] = url }
            if fresh, result.length > 0 {
                result.append(NSAttributedString(string: separator, attributes: attributes))
            }
            previous = block
            var content = String(parsed[run.range].characters)
            if let url = run.imageURL {
                if let file = localImage(url), let image = loadImage(file) {
                    sources.insert(file)
                    pixels += Int(image.size.width * image.size.height)
                    let attachment = NSTextAttachment()
                    let displayed = min(image.size.width, width-2*view.textContainerInset.width-24)
                    image.size = CGSize(width: displayed, height: displayed*image.size.height/image.size.width)
                    attachment.attachmentCell = NSTextAttachmentCell(imageCell: image)
                    result.append(NSAttributedString(attachment: attachment))
                    pictures += 1
                    continue
                }
                missing += 1
                content = "[\(content)]"
            }
            result.append(NSAttributedString(string: (fresh ? prefix : "") + content, attributes: attributes))
        }
        view.textStorage?.setAttributedString(result)
        // Match WebKit's viewport snapshot; do not force offscreen glyphs to lay out.
        view.displayIfNeeded()
        return ["parseMS": parseTime, "tables": tables.count, "diagramFences": diagrams.count,
                "images":pictures+missing, "decoded":pictures, "distinctSources":sources.count,
                "pixels": pixels, "width":scroll.bounds.width]
    }
    // For heavy runs force decode offscreen pixels too, matching WebKit's explicit decode().
    func loadImage(_ file: URL) -> NSImage? {
        if file == bars { return NSImage(contentsOf: file) }
        guard let source = CGImageSourceCreateWithURL(file as CFURL, nil),
              let image = CGImageSourceCreateImageAtIndex(source, 0, [kCGImageSourceShouldCacheImmediately:true] as CFDictionary)
        else { return nil }
        return NSImage(cgImage: image, size: NSSize(width: image.width, height: image.height))
    }
}

@MainActor final class Tab {
    let window: NSWindow
    let editor: NSTextView
    let web: Web?
    let native: Native?
    init(kind: String, width: Double, dark: Bool, source: String) {
        let rect = CGRect(x: 0, y: 0, width: width, height: 720)
        window = NSWindow(contentRect: rect, styleMask: [.borderless], backing: .buffered, defer: false)
        window.appearance = NSAppearance(named: dark ? .darkAqua : .aqua)
        editor = NSTextView(frame: rect)
        editor.isRichText = false
        editor.isAutomaticSpellingCorrectionEnabled = false
        editor.string = source
        editor.setSelectedRange(NSRange(location: (source as NSString).length, length: 0))
        web = kind == "web" ? Web(rect, dark: dark) : nil
        native = kind == "native" ? Native(rect) : nil
        window.contentView = web?.view ?? native!.scroll
        window.orderBack(nil)
    }
    func render() async throws -> [String: Any] {
        if let web { return try await web.render(editor.string) }
        return try native!.render(editor.string)
    }
    func snapshot() async throws -> NSImage {
        if let web { return try await web.view.takeSnapshot(configuration: nil) }
        let v = native!.scroll
        let rep = v.bitmapImageRepForCachingDisplay(in: v.bounds)!
        v.cacheDisplay(in: v.bounds, to: rep)
        let image = NSImage(size: v.bounds.size)
        image.addRepresentation(rep)
        return image
    }
}

func rss(_ pid: Int) -> Int {
    let p = Process(), stdout = Pipe()
    p.executableURL = URL(fileURLWithPath: "/bin/ps")
    p.arguments = ["-o", "rss=", "-p", "\(pid)"]
    p.standardOutput = stdout
    try! p.run()
    let data = stdout.fileHandleForReading.readDataToEndOfFile()
    p.waitUntilExit()
    return Int(String(decoding: data, as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)) ?? 0
}

@main struct Lab {
    @MainActor static func main() async throws {
        _ = NSApplication.shared
        NSApp.setActivationPolicy(.accessory)
        NSApp.finishLaunching()
        let args = Array(CommandLine.arguments.dropFirst())
        let kind = args[0], file = args[1], width = Double(args[2])!, dark = args[3] == "dark"
        let source = try String(contentsOf: fixtures.appendingPathComponent("\(file).md"), encoding: .utf8)
        let count = Int(args[4])!, rounds = Int(args[5])!
        let directory = root.appendingPathComponent("prototype/output")
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let name = args.prefix(5).joined(separator: "-")
        var records = [[String: Any]](), tabs = [Tab]()
        records.append(["event":"baseline", "hostKiB":rss(Int(getpid()))])
        for index in 1...count {
            let t = now()
            let tab = Tab(kind: kind, width: width, dark: dark, source: source)
            tabs.append(tab)
            if let web = tab.web { await web.shell() }
            var metrics = try await tab.render()
            let image = try await tab.snapshot()
            metrics["openMS"] = now()-t
            try await Task.sleep(nanoseconds: 200_000_000)
            metrics["event"] = "open"; metrics["tabs"] = index
            let pids = Set(tabs.compactMap { $0.web?.view }.compactMap {
                $0.responds(to: NSSelectorFromString("_webProcessIdentifier")) ? $0.value(forKey: "_webProcessIdentifier") as? Int : nil
            }.filter { $0 > 0 })
            metrics["hostKiB"] = rss(Int(getpid()))
            metrics["webKiB"] = Dictionary(uniqueKeysWithValues: pids.map { (String($0), rss($0)) })
            records.append(metrics)
            if index == 1, count == 1 {
                let png = NSBitmapImageRep(data: image.tiffRepresentation!)!.representation(using: .png, properties: [:])!
                try png.write(to: directory.appendingPathComponent("\(name).png"))
            }
            if index < count { tab.window.orderOut(nil) }
        }
        let tab = tabs.last!
        for _ in 0..<rounds {
            let t = now()
            tab.editor.insertText("x", replacementRange: tab.editor.selectedRange())
            let typed = now()
            var metrics = try await tab.render()
            _ = try await tab.snapshot()
            metrics["editMS"] = typed-t; metrics["editToSnapshotMS"] = now()-t
            metrics["event"] = "edit"
            records.append(metrics)
        }
        // Independent typing baseline: actual attached, focused plain-text editor.
        // Separate from the preview matrix so the capture geometry is identical.
        if rounds > 0 {
            let scroller = NSScrollView(frame: tab.window.contentView!.bounds)
            scroller.hasVerticalScroller = true
            tab.editor.isVerticallyResizable = true
            tab.editor.autoresizingMask = .width
            scroller.documentView = tab.editor
            tab.window.contentView = scroller
            tab.window.makeFirstResponder(tab.editor)
            tab.editor.scrollRangeToVisible(tab.editor.selectedRange())
            scroller.displayIfNeeded()
            for _ in 0..<10 {
                let t = now()
                tab.editor.insertText("y", replacementRange: tab.editor.selectedRange())
                let committed = now()
                scroller.displayIfNeeded()
                records.append(["event":"typingOnly","insertMS":committed-t,"throughDisplayMS":now()-t])
            }
        }
        let bytes = try JSONSerialization.data(withJSONObject: records, options: [.prettyPrinted, .sortedKeys])
        try bytes.write(to: directory.appendingPathComponent("\(name).json"))
        print(name, records.count)
    }
}
