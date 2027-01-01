// Convert formulas to MathML at build time, so that the pages need no scripts.
// Reads a JSON array of {tex, display} from standard input and writes the MathML strings.
"use strict";
const katex = require("katex");
// The aligned displays of the largest circuits need more than the default 1000 macro expansions. The limit
// stays finite, so that a looping macro still fails.
const maxExpand = 100000;

let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", chunk => { input += chunk; });
process.stdin.on("end", () => {
  const formulas = JSON.parse(input);
  const output = formulas.map(({tex, display, fallback}) => {
    try {
      return katex.renderToString(tex, {output: "mathml", displayMode: display, throwOnError: true, strict: "error", maxExpand});
    } catch (error) {
      if (fallback) return katex.renderToString(tex, {output: "mathml", throwOnError: false, strict: "ignore", maxExpand});
      process.stderr.write(`Cannot typeset ${JSON.stringify(tex)}: ${error.message}\n`);
      process.exit(1);
    }
  });
  process.stdout.write(JSON.stringify(output));
});
