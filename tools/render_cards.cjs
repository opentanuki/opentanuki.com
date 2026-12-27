/* Group the index once. Articles need neither a client-side search index nor JavaScript to show cards. */
"use strict";
const {create} = require("../assets/algorithm-cards.js");
const data = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
const {card, byMap} = create(data);
const groups = new Map();
for (const row of data.rows) {
  if (!groups.has(row.mapId)) groups.set(row.mapId, []);
  groups.get(row.mapId).push(row);
}
const sections = {};
for (const [id, rows] of groups) {
  sections[id] = '<section id="circuits"><h2 id="algorithms">Algorithms and circuits</h2>' +
    rows.sort(byMap).map(row => card(row, "../../../")).join("") +
    '<span class="sr-only" role="status"></span></section>' +
    (rows.some(r => r.python) ? '<script defer src="../../../assets/copy-call.js"></script>' : "");
}
process.stdout.write(JSON.stringify(sections));
