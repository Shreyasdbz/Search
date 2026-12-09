import Foundation
import CryptoKit

// Foundation codecs already present on the deployment target. No new library.
let packed = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
let source = try (packed as NSData).decompressed(using: .lzfse)
let fingerprint = SHA256.hash(data: source as Data)
let codecs: [(String, NSData.CompressionAlgorithm)] = [
    ("lzfse", .lzfse), ("lz4", .lz4), ("zlib", .zlib), ("lzma", .lzma)
]
for (name, codec) in codecs {
    let data = name == "lzfse" ? packed as NSData : try source.compressed(using: codec)
    for round in 0..<20 {
        try autoreleasepool {
            let start = DispatchTime.now()
            let inflated = try data.decompressed(using: codec)
            let script = String(data: inflated as Data, encoding: .utf8)!
            let ms = Double(DispatchTime.now().uptimeNanoseconds - start.uptimeNanoseconds) / 1e6
            precondition(script.utf8.count == source.length && SHA256.hash(data: inflated as Data) == fingerprint)
            print(name, data.length, round, ms, separator: "\t")
        }
    }
}
