// Load the same compressed graph for the diagram and the statement catalogue.
// Until it is ready the ordinary fragment links and static panels work.
(async () => {
  const script = document.currentScript;
  const src = new URL("../graphs/viewer/app.js", script.src);
  try {
    const response = await fetch("graph.bin");
    if (!response.ok) throw new Error("Graph data unavailable");
    const stream = response.body.pipeThrough(new DecompressionStream("gzip"));
    window.PROOF_GRAPH = await new Response(stream).json();
    // Preserve old statement-index links, including navigation within the same graph.
    function normalizeDefinition() {
      if (location.hash.startsWith("#definition-")) {
        history.replaceState(null, "", location.hash.replace("#definition-", "#node-"));
      }
    }
    normalizeDefinition();
    window.addEventListener("hashchange", normalizeDefinition);
    await import(src.href);
    document.body.classList.add("viewer-ready");
    // The static fragment may have scrolled directly to the detail panel below the diagram.
    if (document.body.dataset.page === "graph" && location.hash.startsWith("#node-")) {
      window.scrollTo(0, 0);
    }
  } catch (error) {
    console.error(error);
    const message = document.createElement("p");
    message.textContent = "Interactive controls could not load. Select a statement to read its details.";
    document.querySelector("main").prepend(message);
  }
})();
