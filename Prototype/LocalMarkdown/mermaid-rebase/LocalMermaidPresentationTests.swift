import WebKit
import XCTest
@testable import Search

final class LocalMermaidPresentationTests: XCTestCase {
    @MainActor
    func testCharacterizeScrollSelectionAndDisclosureDuringPromotion() async throws {
        let coordinator = LocalMarkdownPreview.Coordinator()
        let view = coordinator.makeWebView()
        view.frame.size = CGSize(width: 740, height: 520)
        defer { LocalMarkdownPreview.dismantleNSView(view, coordinator: coordinator) }
        let edges = (1...12).map { "N\($0 - 1)[Step \($0 - 1)] --> N\($0)[Step \($0)]" }.joined(separator: "\n")
        let fences = (1...8).map { "```mermaid\nflowchart TD\nStart[Diagram \($0)] --> N0\n\(edges)\n```" }
        let paragraphs = (1...350).map { "Observation \($0) on the banks." }
        let note = "# Presentation\n\n" + (fences + paragraphs).joined(separator: "\n\n")
        coordinator.update(.init(draft: .init(note), url: URL(fileURLWithPath: "/Presentation.md"),
                                 fullWidth: false) { _ in XCTFail("Unexpected navigation") }, view: view)
        try await wait {
            view.url?.lastPathComponent == "document" && view.url == coordinator.document?.url && !view.isLoading
        }
        let before = try await run("""
            const paragraph = [...document.querySelectorAll("main p")].find(p => p.textContent.startsWith("Observation 25 "));
            paragraph.scrollIntoView();
            const selection = document.getSelection();
            selection.selectAllChildren(paragraph);
            return { offset: window.scrollY, top: paragraph.getBoundingClientRect().top, selection: selection.toString() }
            """, in: view)
        try await wait {
            view.url?.lastPathComponent == "rendered" && view.url == coordinator.document?.url && !view.isLoading
        }
        let after = try await run("""
            await Promise.all([...document.images].map(i => i.decode()));
            const paragraph = [...document.querySelectorAll("main p")].find(p => p.textContent.startsWith("Observation 25 "));
            const details = document.querySelector("figure details");
            const wasClosed = !details.open;
            const line = "Start[Diagram 1] --> N0";
            const hiddenBefore = !document.body.innerText.includes(line);
            const offset = window.scrollY;
            const top = paragraph.getBoundingClientRect().top;
            const selection = document.getSelection().toString();
            details.querySelector("summary").click();
            return { offset, top, selection, wasClosed, hiddenBefore, open: details.open,
                     visibleAfter: document.body.innerText.includes(line),
                     source: details.querySelector("pre").innerText, pictures: document.images.length }
            """, in: view)
        let start = try XCTUnwrap(before["offset"] as? Double)
        let end = try XCTUnwrap(after["offset"] as? Double)
        let oldTop = try XCTUnwrap(before["top"] as? Double)
        let newTop = try XCTUnwrap(after["top"] as? Double)
        XCTAssertGreaterThan(start, 0)
        XCTAssertEqual(start, end, accuracy: 2)
        XCTAssertGreaterThan(abs(newTop - oldTop), 100)
        XCTAssertEqual(before["selection"] as? String, "Observation 25 on the banks.")
        XCTAssertEqual(after["selection"] as? String, "")
        XCTAssertEqual(after["pictures"] as? Int, 8)
        for key in ["wasClosed", "hiddenBefore", "open", "visibleAfter"] {
            XCTAssertEqual(after[key] as? Bool, true, key)
        }
        XCTAssertTrue((after["source"] as? String)?.contains("Start[Diagram 1] --> N0") == true)
        print("Presentation sample: offset \(start) → \(end); paragraph top \(oldTop) → \(newTop); selection lost; disclosure opened")
    }

    @MainActor
    private func run(_ script: String, in view: WKWebView) async throws -> [String: Any] {
        let result = try await view.callAsyncJavaScript(script, arguments: [:], in: nil, contentWorld: .defaultClient)
        return try XCTUnwrap(result as? [String: Any])
    }

    @MainActor
    private func wait(for condition: () -> Bool) async throws {
        let deadline = ContinuousClock.now.advanced(by: .seconds(7))
        while !condition() {
            guard .now < deadline else { throw URLError(.timedOut) }
            try await Task.sleep(for: .milliseconds(10))
        }
    }
}
