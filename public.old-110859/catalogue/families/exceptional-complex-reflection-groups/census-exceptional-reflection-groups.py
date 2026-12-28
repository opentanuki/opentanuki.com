"""Census of the 34 exceptional complex reflection groups G4, ..., G37 of Shephard and Todd.

Runs census-exceptional-reflection-groups.g with GAP (with the CTblLib package), checks every group against the
orders and degrees of Shephard and Todd's table, and writes one table for each field of scalars, F_2 and F_3:

    python3 census-exceptional-reflection-groups.py [GAP-OUTPUT]

With an argument, the output of an earlier GAP run of the same program is read instead of running GAP again.

The degrees come from the fixed-space polynomial: by the theorem of Shephard and Todd, the sum over g in G of
t^dim(V^g) equals the product of t + d_i - 1 over the degrees d_i. The product of the degrees must equal the order
and the sum of d_i - 1 the number of reflections. The rank bounds of the group algebra F_p[G] are the Alder-Strassen
lower bound 2|G| - t, with t the number of simple F_p[G]-modules (counted by Berman and Witt's theorem as the
F_p-conjugacy classes of p-regular elements), and the upper bound (|G|/|Z|)^2 R(F_p[Z]) from the cosets of the
centre Z, a cyclic group whose group algebra rank bound is read from the census of groups of order at most 32.
"""
import csv
import gzip
import io
import subprocess
import sys
from pathlib import Path

import sympy

HERE = Path(__file__).resolve().parent
GROUPS = HERE.parent / "groups-of-order-at-most-32"

# Shephard and Todd, Table VII: order and degrees of each exceptional group, with the field of definition
# (Benard's theorem: the character field of the reflection representation).
EXPECTED = {
    4: (24, [4, 6]), 5: (72, [6, 12]), 6: (48, [4, 12]), 7: (144, [12, 12]), 8: (96, [8, 12]),
    9: (192, [8, 24]), 10: (288, [12, 24]), 11: (576, [24, 24]), 12: (48, [6, 8]), 13: (96, [8, 12]),
    14: (144, [6, 24]), 15: (288, [12, 24]), 16: (600, [20, 30]), 17: (1200, [20, 60]), 18: (1800, [30, 60]),
    19: (3600, [60, 60]), 20: (360, [12, 30]), 21: (720, [12, 60]), 22: (240, [12, 20]), 23: (120, [2, 6, 10]),
    24: (336, [4, 6, 14]), 25: (648, [6, 9, 12]), 26: (1296, [6, 12, 18]), 27: (2160, [6, 12, 30]),
    28: (1152, [2, 6, 8, 12]), 29: (7680, [4, 8, 12, 20]), 30: (14400, [2, 12, 20, 30]),
    31: (46080, [8, 12, 20, 24]), 32: (155520, [12, 18, 24, 30]), 33: (51840, [4, 6, 10, 12, 18]),
    34: (39191040, [6, 12, 18, 24, 30, 42]), 35: (51840, [2, 5, 6, 8, 9, 12]),
    36: (2903040, [2, 6, 8, 10, 12, 14, 18]), 37: (696729600, [2, 8, 12, 14, 18, 20, 24, 30]),
}
COXETER = {23: "H_3", 28: "F_4", 30: "H_4", 35: "E_6", 36: "E_7", 37: "E_8"}


def run_gap():
    out = subprocess.run(["gap", "-q", str(HERE / "census-exceptional-reflection-groups.g")],
                         cwd=HERE, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line.startswith("G")]


def parse(line):
    f = line.split("|")
    ints = lambda s: [int(x) for x in s.strip("[] ").split(",") if x.strip()]
    return {"label": f[0], "ambient": int(f[1]), "order": int(f[2]), "fix": ints(f[3]), "reflections": int(f[4]),
            "hyperplanes": int(f[5]), "reflorders": ints(f[6]), "field": f[7], "conductor": int(f[8]),
            "fielddegree": int(f[9]), "centre": int(f[10]), "classes": int(f[11]), "t2": int(f[12]), "t3": int(f[13])}


def degrees(fix):
    t = sympy.symbols("t")
    roots = sympy.roots(sympy.Poly(sum(c * t**i for i, c in enumerate(fix)), t))
    out = []
    for r, m in roots.items():
        if not (r.is_integer and r <= 0):
            raise ValueError(f"fixed-space polynomial has a root {r}")
        out += [int(-r) + 1] * m
    if sum(roots.values()) != len(fix) - 1:
        raise ValueError("fixed-space polynomial does not split over the integers")
    return sorted(out)


def cyclic_ranks(p):
    """Upper bounds on the rank of F_p[C_m] for m <= 32 from the census of small groups."""
    out = {}
    with gzip.open(GROUPS / f"census-groups-32-f{p}.csv.gz", "rt", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["cyclic"] == "yes":
                out[int(row["order"])] = int(row["rank_upper"])
    return out


def main():
    rows = {}
    lines = run_gap() if len(sys.argv) < 2 else [l for l in open(sys.argv[1]).read().splitlines() if l.startswith("G")]
    for line in lines:
        g = parse(line)
        k = int(g["label"][1:])
        fix, rank = g["fix"], g["ambient"]
        if k == 33:
            # G33 acts on the orthogonal complement of a root of G34, with a fixed line in the ambient space
            if fix[0] != 0:
                raise ValueError("G33 should fix a line")
            fix, rank = fix[1:], rank - 1
        ds = degrees(fix)
        order, expected = EXPECTED[k]
        prod = 1
        for d in ds:
            prod *= d
        checks = [g["order"] == order, ds == expected, prod == order, sum(d - 1 for d in ds) == g["reflections"],
                  len(ds) == rank, g["field"] != "unknown",
                  (k in COXETER) == (g["field"] in ("\\mathbb{Q}", "\\mathbb{Q}(\\sqrt{5})"))]
        if not all(checks):
            raise ValueError(f"G{k} fails a check: {checks}")
        rows[k] = dict(g, rank=rank, degrees=ds)
    if sorted(rows) != list(range(4, 38)):
        raise ValueError("missing groups")
    for p in (2, 3):
        cyc = cyclic_ranks(p)
        def rank_cyclic(m):
            if m in cyc:
                return cyc[m]
            # m = 60 = 4 * 15: F_p[C_60] is the tensor product of F_p[C_4] and F_p[C_15]
            return cyc[4] * cyc[15]
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["group", "rank", "order", "degrees", "reflections", "hyperplanes", "reflection_orders",
                    "field", "real", "coxeter_type", "centre", "conjugacy_classes", "simple_modules",
                    "rank_lower", "rank_upper"])
        for k in range(4, 38):
            g = rows[k]
            n, z, t = g["order"], g["centre"], g["t%d" % p]
            w.writerow([f"G{k}", g["rank"], n, " ".join(map(str, g["degrees"])), g["reflections"], g["hyperplanes"],
                        " ".join(map(str, g["reflorders"])), g["field"], "yes" if k in COXETER else "no",
                        COXETER.get(k, ""), z, g["classes"], t, 2 * n - t, (n // z) ** 2 * rank_cyclic(z)])
        data = gzip.compress(buf.getvalue().encode(), mtime=0)
        (HERE / f"census-exceptional-reflection-groups-f{p}.csv.gz").write_bytes(data)
    print("34 groups checked against the table of Shephard and Todd")


if __name__ == "__main__":
    sys.exit(main())
