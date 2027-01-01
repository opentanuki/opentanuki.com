// Render the repository essay at build time. Math is tokenized before Markdown
// can interpret TeX subscripts, stars, and line breaks as formatting.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {Marked} = require("marked");
const katex = require("katex");

function formula(display) {
  const name = display ? "displayMath" : "inlineMath";
  const delim = display ? "$$" : "$";
  const pattern = display ? /^\$\$([\s\S]+?)\$\$/ : /^\$([^$\n]+)\$/;
  return {
    name, level: display ? "block" : "inline",
    start: src => src.indexOf(delim),
    tokenizer(src) {
      const match = pattern.exec(src);
      if (match) return {type: name, raw: match[0], tex: match[1].trim()};
    },
    renderer({tex}) {
      const math = katex.renderToString(tex, {output: "mathml", displayMode: display, strict: "error"});
      return display ? '<div class="display">' + math + '</div>\n' : math;
    }
  };
}

const md = new Marked({extensions: [formula(false), formula(true)]});
const source = fs.readFileSync(path.join(__dirname, "../manifesto.md"), "utf8").replaceAll("\r\n", "\n");
const [note, title, article] = source.trim().split(/\n---\n+# ([^\n]+)\n+/);
if (!article) throw new Error("Expected an author note, separator and manifesto title");

// The sections in the essay are unnumbered. Use the anchors in the source for navigation.
const contents = [
  ["principles", "Five principles"],
  ["open-tanuki", "Open TANUKI"],
  ["problems", "Open problems"],
  ["project2030", "Project 2030"],
  ["works-cited", "Works cited"]
];
const links = contents.map(([id, label]) => '<a href="#' + id + '">' + label + '</a>').join("");
const byline = note.replace("](https://opentanuki.com/manifesto)", "](./)");
const body = md.parse(article)
  .replace(/<p><a id="([\w-]+)"><\/a><\/p>\s*<(p|h2)>/g, '<$2 id="$1">');
process.stdout.write('<article class="article manifesto" id="manifesto">' +
  '<header class="article-head"><h1>' + md.parseInline(title) + '</h1>' +
  '<div class="byline">' + md.parse(byline) + '</div></header>' +
  '<nav aria-label="Table of contents" class="essay-contents">' + links + '</nav>' +
  body + '<a class="essay-top" href="#manifesto">Back to top ↑</a></article>');
