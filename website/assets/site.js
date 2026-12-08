// Resolve assets against this script so nested pages and project-site prefixes work offline.
const vendor = new URL("vendor/", document.currentScript.src);
function loadLibrary(path) {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = new URL(path, vendor).href;
    script.onload = resolve;
    script.onerror = reject;
    document.head.appendChild(script);
  });
}

if (document.querySelector(".math")) {
  window.MathJax = {
    loader: {paths: {mathjax: new URL("mathjax-3.2.2", vendor).href}},
    tex: {inlineMath: [["\\(", "\\)"]], displayMath: [["\\[", "\\]"]]},
    options: {skipHtmlTags: ["script", "noscript", "style", "textarea", "pre", "code"]}
  };
  loadLibrary("mathjax-3.2.2/tex-mml-chtml.js").catch(() => {});
}

if (document.querySelector("code.language-mermaid")) {
  loadLibrary("mermaid-11.12.0/mermaid.min.js").then(async () => {
    window.mermaid.initialize({startOnLoad: false, securityLevel: "strict", theme: "neutral"});
    for (const code of document.querySelectorAll("code.language-mermaid")) {
      const drawing = document.createElement("div");
      drawing.className = "mermaid";
      drawing.textContent = code.textContent;
      code.parentElement.insertAdjacentElement("afterend", drawing);
      try {
        await window.mermaid.run({nodes: [drawing]});
        code.parentElement.remove();
      } catch {
        drawing.remove();
      }
    }
  }).catch(() => {});
}
