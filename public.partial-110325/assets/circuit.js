/* Panning, zooming, and linked selection for circuit pages, after the proof graph viewer. Without this script the
   drawing scrolls natively and nodes and program lines link to each other through anchors. */
"use strict";
(() => {
  const viewport = document.getElementById("cg-viewport");
  const svg = viewport && viewport.querySelector("svg");
  const pane = document.querySelector(".cg-program .cg-code");
  const constants = document.getElementById("cg-constants");
  if (!svg || !pane || !svg.getAttribute("viewBox")) return;
  const [, , width, height] = svg.getAttribute("viewBox").split(/\s+/).map(Number);
  document.body.classList.add("cg-live");

  let view = {x: 0, y: 0, s: 1}, drag = null, moved = false, pinch = 0, frame = 0, marked = [];
  const pointers = new Map();
  const size = () => [viewport.clientWidth || 1, viewport.clientHeight || 1];
  const clamp = s => Math.min(4, Math.max(0.1, s));
  const apply = () => {
    const [w, h] = size();
    svg.setAttribute("viewBox", `${view.x} ${view.y} ${w / view.s} ${h / view.s}`);
  };
  // zoom by a factor about a point given in pixels from the top left of the box
  function zoomAt(factor, px, py) {
    const s = clamp(view.s * factor);
    view = {x: view.x + px / view.s - px / s, y: view.y + py / view.s - py / s, s};
    apply();
  }
  const zoomCenter = factor => { const [w, h] = size(); zoomAt(factor, w / 2, h / 2); };
  function fit() {
    const [w, h] = size();
    const s = clamp(Math.min(w / width, h / height) * 0.96);
    view = {x: (width - w / s) / 2, y: (height - h / s) / 2, s};
    apply();
  }
  // the first view fits the width at a readable scale and shows the inputs at the top
  function start() {
    const [w] = size();
    const s = clamp(Math.max(0.7, Math.min(1.3, w / width)));
    view = {x: (width - w / s) / 2, y: 0, s};
    apply();
  }
  function panTo(cx, cy) {
    const [w, h] = size(), from = {...view}, t0 = performance.now();
    const to = {x: cx - w / view.s / 2, y: cy - h / view.s / 2};
    cancelAnimationFrame(frame);
    const step = now => {
      const t = Math.min(1, (now - t0) / 260), e = t * (2 - t);
      view = {x: from.x + (to.x - from.x) * e, y: from.y + (to.y - from.y) * e, s: from.s};
      apply();
      if (t < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
  }

  const inDrawing = id => { const el = id && document.getElementById(id); return el && svg.contains(el) ? el : null; };
  const target = a => decodeURIComponent((a.getAttribute("href") || "").slice(1));
  function scrollPane(line) {
    const top = line.getBoundingClientRect().top - pane.getBoundingClientRect().top + pane.scrollTop;
    pane.scrollTo({top: Math.max(0, top - pane.clientHeight / 3), behavior: "smooth"});
  }
  // mark a node with its incoming and outgoing edges, its program line, and the entry of a constant in the list of
  // constants, and bring them into view
  function select(nodeId, lineId, {pan = false, scroll = true} = {}) {
    for (const el of marked) el.classList.remove("is-selected", "is-linked");
    marked = [];
    const node = inDrawing(nodeId), line = lineId && document.getElementById(lineId);
    if (node) {
      node.classList.add("is-selected");
      marked.push(node);
      for (const edge of svg.querySelectorAll(".e-" + CSS.escape(nodeId))) {
        edge.classList.add("is-linked");
        marked.push(edge);
      }
      if (pan) { const b = node.getBBox(); panTo(b.x + b.width / 2, b.y + b.height / 2); }
      const entry = nodeId.startsWith("n-") && document.getElementById("cg-const-" + nodeId.slice(2));
      if (entry) {
        entry.classList.add("is-selected");
        marked.push(entry);
      }
    }
    if (line) {
      line.classList.add("is-selected");
      marked.push(line);
      if (scroll) scrollPane(line);
    }
    try { history.replaceState(null, "", "#" + (lineId || nodeId)); } catch (error) {}
  }
  function selectLine(line, link, options) {
    const gutter = line.querySelector("a.ln");
    const id = link ? target(link) : gutter && target(gutter);
    select(inDrawing(id) ? id : null, line.id, options);
  }

  svg.addEventListener("click", e => {
    const a = e.target.closest("a.cg-node");
    if (!a) return;
    e.preventDefault();
    if (!moved) select(a.id, target(a));
  });
  // a key press selects as a click does, even right after a drag
  svg.addEventListener("keydown", () => { moved = false; });
  // a click anywhere on a line selects it, unless the reader has just selected text in it
  pane.addEventListener("click", e => {
    const a = e.target.closest("a[href^='#']"), line = e.target.closest(".code-line");
    if (!line) return;
    if (a) e.preventDefault();
    else if (!window.getSelection().isCollapsed) return;
    selectLine(line, a, {pan: true, scroll: false});
  });

  // a constant in the list of constants selects its node and its line in place
  constants?.addEventListener("click", e => {
    const a = e.target.closest("a[href^='#']"), node = a && inDrawing(target(a));
    if (!node) return;
    e.preventDefault();
    select(node.id, target(node), {pan: true});
  });

  viewport.addEventListener("dragstart", e => e.preventDefault());
  viewport.addEventListener("wheel", e => {
    e.preventDefault();
    const r = viewport.getBoundingClientRect();
    zoomAt(Math.exp(-e.deltaY * (e.deltaMode ? 0.05 : 0.002)), e.clientX - r.left, e.clientY - r.top);
  }, {passive: false});
  viewport.addEventListener("pointerdown", e => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    pointers.set(e.pointerId, {x: e.clientX, y: e.clientY});
    if (pointers.size === 1) moved = false;
    drag = {x: e.clientX, y: e.clientY, view: {...view}};
    pinch = 0;
    viewport.classList.add("dragging");
  });
  window.addEventListener("pointermove", e => {
    if (!pointers.has(e.pointerId)) return;
    pointers.set(e.pointerId, {x: e.clientX, y: e.clientY});
    if (pointers.size > 1) {
      const [p, q] = pointers.values(), d = Math.hypot(p.x - q.x, p.y - q.y), r = viewport.getBoundingClientRect();
      if (pinch) zoomAt(d / pinch, (p.x + q.x) / 2 - r.left, (p.y + q.y) / 2 - r.top);
      pinch = d;
      moved = true;
      return;
    }
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 4) moved = true;
    view = {x: drag.view.x - dx / view.s, y: drag.view.y - dy / view.s, s: view.s};
    apply();
  });
  const release = e => {
    if (!pointers.delete(e.pointerId)) return;
    pinch = 0;
    const rest = [...pointers.values()];
    if (rest.length) drag = {x: rest[0].x, y: rest[0].y, view: {...view}};
    else { drag = null; viewport.classList.remove("dragging"); }
  };
  window.addEventListener("pointerup", release);
  window.addEventListener("pointercancel", release);
  document.getElementById("cg-zoom-in")?.addEventListener("click", () => zoomCenter(1.3));
  document.getElementById("cg-zoom-out")?.addEventListener("click", () => zoomCenter(1 / 1.3));
  document.getElementById("cg-fit")?.addEventListener("click", fit);
  new ResizeObserver(apply).observe(viewport);

  // a link from elsewhere to a node or a line selects it in place
  function fromHash() {
    const id = decodeURIComponent(location.hash.slice(1)), el = id && document.getElementById(id);
    if (!el) return;
    if (svg.contains(el)) select(id, el.matches("a") ? target(el) : null, {pan: true});
    else if (el.classList.contains("code-line")) selectLine(el, null, {pan: true});
  }
  start();
  fromHash();
  window.addEventListener("hashchange", fromHash);
})();
