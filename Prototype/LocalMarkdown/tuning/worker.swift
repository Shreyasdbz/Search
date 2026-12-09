import AppKit
import CryptoKit

@main
struct WorkerBench {
    @MainActor static func main() async throws {
        let app = NSApplication.shared
        app.setActivationPolicy(.prohibited)
        let flow = "flowchart LR\nA[Source] --> B[Target]"
        let sequence = "sequenceDiagram\nAlice->>Bob: Draft"
        let pie = "pie title Tasks\n\"Done\" : 2\n\"Open\" : 1"
        let malformed = "flowchart TD\nend"
        let cases = [("one", [flow]), ("eight", (0..<8).map { "flowchart LR\nA[Station \($0)] --> B[Review]" }),
                     ("mixed", [flow, malformed, sequence, pie])]
        let trial = Int(CommandLine.arguments[1])!
        for i in cases.indices {
            let (name, sources) = cases[(i + trial) % cases.count]
            let worker = LocalMermaidWorker()
            let start = DispatchTime.now()
            let results = await worker.render(sources)
            let ms = Double(DispatchTime.now().uptimeNanoseconds - start.uptimeNanoseconds) / 1e6
            for source in sources {
                switch results[source] {
                case .picture(let data, let width, let pixels):
                    precondition(source != malformed && width > 0 && pixels > 0)
                    let digest = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
                    print(name, ms, sources.firstIndex(of: source)!, width, pixels, digest, separator: "\t")
                case .invalid: precondition(source == malformed)
                case nil: fatalError("Missing result")
                }
            }
        }
    }
}
