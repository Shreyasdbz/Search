import Foundation
import Vision

let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
var count = 0
let variants = CommandLine.arguments.dropFirst(2)
for name in variants.isEmpty ? ["base", "stack"] : Array(variants) {
    let manifest = root.appendingPathComponent("\(name)-captures.json")
    let data = try Data(contentsOf: manifest)
    let fields = try JSONSerialization.jsonObject(with: data) as! [String: Any]
    for capture in fields["captures"] as! [[Any]] {
        let file = capture[0] as! String
        let words = capture[1] as! [String]
        let request = VNRecognizeTextRequest()
        try VNImageRequestHandler(url: root.appendingPathComponent(file + ".png")).perform([request])
        let result = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " ")
        let normalized = result.replacingOccurrences(of: "'", with: "’")
        for word in words where !normalized.localizedCaseInsensitiveContains(word) {
            fatalError("\(file) is missing \(word); recognized: \(result)")
        }
        count += 1
        print("ok \(file): \(words.joined(separator: ", "))")
    }
}
print("\(count) screenshots verified")
