// Convert formulas to MathML at build time, so that the pages need no scripts.
// Reads a JSON array of {tex, display} from standard input and writes the MathML strings.
"use strict";
const katex = require("katex");

let input = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", chunk => { input += chunk; });
process.stdin.on("end", () => {
  const formulas = JSON.parse(input);
  const output = formulas.map(({tex, display, fallback}) => {
    // A single aligned circuit decomposition can contain hundreds of assignment rows.
    const options = {output: "mathml", displayMode: display, maxExpand: display ? 2048 : 1000};
    try {
      return katex.renderToString(tex, {...options, throwOnError: true, strict: "error"});
    } catch (error) {
      if (fallback) return katex.renderToString(tex, {...options, throwOnError: false, strict: "ignore"});
      process.stderr.write(`Cannot typeset ${JSON.stringify(tex)}: ${error.message}\n`);
      process.exit(1);
    }
  });
  process.stdout.write(JSON.stringify(output));
});
