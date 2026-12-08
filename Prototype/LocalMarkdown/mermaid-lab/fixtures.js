// The page contains no source-supplied HTML. Retain original code even on failure.
(async function () {
  const fixtures = [
    ["flow", "flowchart LR\nsubgraph Local\nA[Read] -->|valid| B{Save?}\nend", ["Read", "Save?", "valid", "Local"]],
    ["sequence", "sequenceDiagram\nAlice->>Bob: Hello\nBob-->>Alice: Ready", ["Alice", "Bob", "Hello", "Ready"]],
    ["invalid", "flowchart TD\nA[unfinished", []],
    ["pie", 'pie title Fruit\n"Pear" : 3\n"Apple" : 2', ["Pear", "Apple"]],
    ["mindmap", "mindmap\n  root((Parent))\n    Child", ["Parent", "Child"]],
    ["architecture", "architecture-beta\nservice db(database)[Store]", ["Store"]],
  ];
  const outcomes = {};
  try {
    mermaid.initialize({startOnLoad: false, securityLevel: "strict", suppressErrorRendering: true,
                        htmlLabels: false, theme: "default"});
    for (const [id, source, expected] of fixtures.slice(0, document.body.dataset.compact ? 3 : undefined)) {
      const block = document.body.appendChild(document.createElement("section"));
      const code = block.appendChild(document.createElement("pre"));
      code.textContent = source;
      try {
        const {svg} = await mermaid.render("d" + id, source);
        const target = document.createElement("div");
        target.innerHTML = svg;
        const graphic = target.querySelector("svg");
        if (!graphic || !graphic.getAttribute("viewBox") || !expected.every(label => graphic.textContent.includes(label))) {
          throw new Error("SVG without expected content: " + (graphic?.textContent || "").slice(-180));
        }
        block.replaceChildren(target);
        outcomes[id] = {kind: "svg", viewBox: graphic.getAttribute("viewBox")};
      } catch (err) {
        const diagnostic = document.createElement("p");
        diagnostic.textContent = String(err).slice(0, 300);
        block.replaceChildren(diagnostic, code);
        outcomes[id] = {kind: "fallback", sourceIntact: code.textContent === source, message: diagnostic.textContent};
      }
    }
  } catch (err) {
    outcomes.setupError = String(err);
  }
  window.webkit.messageHandlers.result.postMessage(outcomes);
})();
