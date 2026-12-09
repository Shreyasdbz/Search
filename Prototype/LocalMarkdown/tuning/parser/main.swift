import Foundation
import CryptoKit

// Isolate the block/inline renderer. No image I/O, syntax coloring, or WebKit.
// Keep the full output fingerprint as an equivalence check between candidates.
let local = Markdown.LocalRendering(image: { _ in nil }, code: { _, source in
    "<pre><code>\(Markdown.escape(source))</code></pre>"
})
for path in CommandLine.arguments.dropFirst() {
    let source = try String(contentsOfFile: path, encoding: .utf8)
    for i in 0..<7 {
        let start = DispatchTime.now()
        let page = Markdown.page(source, base: nil, local: local)
        let elapsed = Double(DispatchTime.now().uptimeNanoseconds - start.uptimeNanoseconds) / 1e6
        let hash = SHA256.hash(data: Data(page.html.utf8)).map { String(format: "%02x", $0) }.joined()
        print(URL(fileURLWithPath: path).lastPathComponent, i, elapsed, hash, separator: "\t")
    }
}
