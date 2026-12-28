/* Census lookup on a family page. It finds the least code in the isomorphism class of the law
   entered, exactly as tools/census.py in the database does, and reads that class's row from the
   census data published beside the page. Without JavaScript the page offers the tables for
   download instead. */
"use strict";
(() => {
  const form = document.querySelector("form.census-lookup");
  const output = document.querySelector(".census-result");
  if (!form || !output) return;
  const d = Number(form.dataset.dimension);

  // characteristic, degree, and the low coefficients of the monic modulus, as in tools/census.py
  const FIELDS = {2: [2, 1, []], 3: [3, 1, []], 4: [2, 2, [1, 1]], 5: [5, 1, []], 7: [7, 1, []],
                  8: [2, 3, [1, 1, 0]], 9: [3, 2, [1, 0]]};
  const fields = {}, groups = {}, metas = {}, chunks = {};

  function makeField(q) {
    const [p, m, modulus] = FIELDS[q];
    const digits = a => Array.from({length: m}, (_, i) => Math.floor(a / p ** i) % p);
    const encode = v => v.reduce((total, c, i) => total + c * p ** i, 0);
    const add = [], mul = [];
    for (let a = 0; a < q; a++) {
      add.push([]); mul.push([]);
      for (let b = 0; b < q; b++) {
        add[a].push(encode(digits(a).map((x, i) => (x + digits(b)[i]) % p)));
        const product = new Array(2 * m - 1).fill(0);
        digits(a).forEach((x, i) => digits(b).forEach((y, j) => { product[i + j] = (product[i + j] + x * y) % p; }));
        for (let degree = 2 * m - 2; degree >= m; degree--)
          modulus.forEach((c, j) => { product[degree - m + j] = ((product[degree - m + j] - product[degree] * c) % p + p) % p; });
        mul[a].push(encode(product.slice(0, m)));
      }
    }
    const neg = add.map(row => row.indexOf(0));
    const inv = mul.map((row, a) => a ? row.indexOf(1) : null);
    const dot = (xs, ys) => xs.reduce((total, x, i) => add[total][mul[x][ys[i]]], 0);
    return {q, add, mul, neg, inv, dot};
  }
  const field = q => fields[q] || (fields[q] = makeField(q));

  function determinant(F, g) {
    if (g.length === 1) return g[0][0];
    let total = 0;
    g[0].forEach((entry, column) => {
      const minor = g.slice(1).map(row => row.filter((_, j) => j !== column));
      const term = F.mul[entry][determinant(F, minor)];
      total = F.add[total][column % 2 ? F.neg[term] : term];
    });
    return total;
  }

  function inverse(F, g) {
    const n = g.length, scale = F.inv[determinant(F, g)];
    return Array.from({length: n}, (_, i) => Array.from({length: n}, (_, j) => {
      const minor = g.filter((_, k) => k !== j).map(row => row.filter((_, l) => l !== i));
      let cofactor = minor.length ? determinant(F, minor) : 1;
      if ((i + j) % 2) cofactor = F.neg[cofactor];
      return F.mul[scale][cofactor];
    }));
  }

  function generalLinear(q) {
    const key = `${q}:${d}`;
    if (groups[key]) return groups[key];
    const F = field(q), group = [], entries = new Array(d * d).fill(0);
    for (let n = 0; n < q ** (d * d); n++) {
      for (let s = 0, v = n; s < d * d; s++, v = Math.floor(v / q)) entries[s] = v % q;
      const g = Array.from({length: d}, (_, r) => entries.slice(r * d, r * d + d));
      if (determinant(F, g)) group.push([g, inverse(F, g)]);
    }
    return (groups[key] = group);
  }

  // the new coefficient of e_a in e_b e_c is the sum of g[a][i] h[j][b] h[k][c] t[i,j,k]
  function act(F, law, g, h) {
    const t = (k, i, j) => law[k * d * d + i * d + j], range = [...Array(d).keys()], image = [];
    const right = range.map(k => range.map(i => range.map(c => F.dot(range.map(j => t(k, i, j)), range.map(j => h[j][c])))));
    const left = range.map(k => range.map(b => range.map(c => F.dot(range.map(i => right[k][i][c]), range.map(i => h[i][b])))));
    for (const a of range) for (const b of range) for (const c of range)
      image.push(F.dot(range.map(k => left[k][b][c]), g[a]));
    return image;
  }

  const codeValue = (q, law) => law.reduce((total, v, s) => total + v * q ** s, 0);
  const lawOf = (q, value) => Array.from({length: d ** 3}, (_, s) => Math.floor(value / q ** s) % q);
  const codeText = (q, value) => d === 3 ? value.toString(16).padStart(7, "0") : lawOf(q, value).join("");

  function parse(q, text) {
    text = text.trim();
    let law;
    if (text.includes(",")) law = text.split(",").map(part => Number(part.trim()));
    else if (d === 3 && q === 2 && /^[0-9a-f]{1,7}$/i.test(text)) law = lawOf(q, parseInt(text, 16));
    else if (/^[0-9]+$/.test(text) && text.length === d ** 3) law = [...text].map(Number);
    else throw new Error(`Enter a code of ${d === 3 ? "up to seven hexadecimal" : d ** 3} digits, or ${d ** 3} coefficients separated by commas.`);
    if (law.length !== d ** 3 || law.some(c => !Number.isInteger(c) || c < 0 || c >= q))
      throw new Error(`A law over the field with ${q} elements has ${d ** 3} coefficients from 0 to ${q - 1}.`);
    return law;
  }

  function canonical(q, law) {
    const F = field(q);
    let best = Infinity, fixed = 0;
    for (const [g, h] of generalLinear(q)) {
      const image = act(F, law, g, h), value = codeValue(q, image);
      if (value < best) best = value;
      if (image.every((c, s) => c === law[s])) fixed++;
    }
    return {value: best, fixed};
  }

  async function text(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Could not load ${url}`);
    return response.text();
  }

  async function row(q, value, code) {
    const meta = metas[q] || (metas[q] = JSON.parse(await text(`census/f${q}/meta.json`)));
    let chunk = 0;
    while (chunk + 1 < meta.starts.length && meta.starts[chunk + 1] <= value) chunk++;
    const key = `${q}/${chunk}`;
    const lines = chunks[key] || (chunks[key] = (await text(`census/f${q}/${chunk}.csv`)).split("\n"));
    const position = meta.header.indexOf(meta.key);
    const line = lines.find(l => l.split(",")[position] === code);
    if (!line) throw new Error(`Class ${code} is missing from the census.`);
    return {meta, values: line.split(",")};
  }

  const grid = [...form.querySelectorAll(".law-grid input")];
  const codeInput = form.querySelector('input[name="code"]');
  const fieldInput = form.querySelector('[name="field"]');
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

  function fromGrid(q) {
    const law = new Array(d ** 3).fill(0);
    for (const input of grid) {
      const v = input.value.trim() === "" ? 0 : Number(input.value);
      if (!Number.isInteger(v) || v < 0 || v >= q) throw new Error(`Each coefficient is an integer from 0 to ${q - 1}.`);
      law[Number(input.dataset.position)] = v;
    }
    return law;
  }

  function show(law) {
    for (const input of grid) input.value = law[Number(input.dataset.position)];
  }

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const q = Number(fieldInput.value);
    output.hidden = false;
    try {
      const law = codeInput.value.trim() ? parse(q, codeInput.value) : fromGrid(q);
      show(law);
      const {value, fixed} = canonical(q, law);
      const code = codeText(q, value);
      const {meta, values} = await row(q, value, code);
      const cells = meta.header.map((name, i) =>
        `<tr><th scope="row"><code>${esc(name)}</code></th><td>${esc(values[i])}</td></tr>`).join("");
      const rank = meta.header.findIndex(name => meta.columns[name].quantity === "tensor-rank");
      const order = generalLinear(q).length;
      output.innerHTML =
        `<p class="census-answer">Tensor rank <strong>${esc(values[rank])}</strong> over the field with ${q} elements.</p>` +
        `<p>The law is in the isomorphism class <code>${esc(code)}</code>, which contains ${(order / fixed).toLocaleString("en")} ` +
        `of the ${(q ** (d ** 3)).toLocaleString("en")} laws.</p>` +
        `<table class="data-table census-row"><tbody>${cells}</tbody></table>`;
    } catch (error) {
      output.innerHTML = `<p class="census-error">${esc(error.message)}</p>`;
    }
  });
  // a code typed in replaces the grid, and editing the grid clears the code
  for (const input of grid) input.addEventListener("input", () => { codeInput.value = ""; });
})();
