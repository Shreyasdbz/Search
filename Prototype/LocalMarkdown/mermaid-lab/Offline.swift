// Compile with swiftc Offline.swift -o /path/to/scratch/probe, then use measure.py.
import AppKit
import WebKit

final class Probe: NSObject, WKURLSchemeHandler, WKNavigationDelegate, WKScriptMessageHandler {
    let root: URL
    var view: WKWebView!
    var requests: [String] = []

    init(root: URL) { self.root = root }

    func run() {
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .nonPersistent()
        config.setURLSchemeHandler(self, forURLScheme: "lab")
        config.userContentController.add(self, name: "result")
        view = WKWebView(frame: NSRect(x: 0, y: 0, width: 900, height: 650), configuration: config)
        view.navigationDelegate = self
        view.load(URLRequest(url: URL(string: "lab://assets/index.html")!))
    }

    func webView(_ webView: WKWebView, start task: WKURLSchemeTask) {
        let url = task.request.url!
        let name = String(url.path.dropFirst())
        requests.append(name)
        let asset = root.appendingPathComponent(name).standardizedFileURL
        guard url.host == "assets", asset.path.hasPrefix(root.path + "/"),
              let data = try? Data(contentsOf: asset) else {
            task.didFailWithError(URLError(.fileDoesNotExist)); return
        }
        let mime = name == "index.html" ? "text/html" : "application/javascript"
        task.didReceive(HTTPURLResponse(url: url, statusCode: 200, httpVersion: nil,
                                        headerFields: ["Content-Type": mime, "Access-Control-Allow-Origin": "*"])!)
        task.didReceive(data)
        task.didFinish()
    }

    func webView(_ webView: WKWebView, stop task: WKURLSchemeTask) {}

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(action.request.url?.absoluteString == "lab://assets/index.html" ? .allow : .cancel)
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        let result: [String: Any] = ["result": message.body, "resources": requests]
        let data = try! JSONSerialization.data(withJSONObject: result, options: .sortedKeys)
        print(String(decoding: data, as: UTF8.self))
        exit(0)
    }
}

_ = NSApplication.shared
let probe = Probe(root: URL(fileURLWithPath: CommandLine.arguments[1]).standardizedFileURL)
probe.run()
DispatchQueue.main.asyncAfter(deadline: .now() + 45) { exit(2) }
RunLoop.main.run()
