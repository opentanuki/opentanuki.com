"""Census of the 144 groups of order at most 32 with bounds on the rank of F_2[G] and F_3[G].

    python3 census-groups-32.py

Exports every group SmallGroup(n, i) with n <= 32 from GAP's SmallGroups library (GAP must be on the path),
together with its invariants and the simple modules of F_p[G] over F_2 and F_3 from GAP's MeatAxe, and checks:
the number of groups of each order against OEIS A000001; associativity of every table; that each module is a
homomorphism; that dim F_p[G] - dim rad F_p[G] is the sum of d^2/e over the simple modules of dimension d with
endomorphism field of degree e; that the number of simple modules is the number of F_p-conjugacy classes of
p-regular elements (Berman and Witt); and that the blocks, found by Berlekamp's method on the centre, partition
the simple modules.

Lower bounds on the rank R(A) of A = F_p[G]: the Alder-Strassen bound 2 dim A - t with t simple modules, raised
by one when Blaser's characterization of algebras of minimal rank excludes A (a simple block that is not F_p,
M_2(F_p), or a field F_(p^e) with p >= 2e - 2, or a block that is neither simple, local with a field as its
semisimple quotient, nor superbasic), and Blaser's bound dim A + dim J^m + dim J^k - dim J^(m+k-1) over all
m, k >= 1, with J the radical (ICALP 2001, Theorem 1).

Upper bounds: the decompositions in decompositions-f2.json.gz and decompositions-f3.json.gz, found by
census-groups-32-search.py, are checked against the structure tensor of each group algebra, and their lengths are
the upper bounds. Writes census-groups-32-f2.csv.gz and census-groups-32-f3.csv.gz. With --check, only the stored
decompositions are re-verified against the structure tensors, which needs neither GAP nor the tables:

    python3 census-groups-32.py --check
"""
import csv
import gzip
import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OEIS_A000001 = [1, 1, 1, 2, 1, 2, 1, 5, 2, 2, 1, 5, 1, 2, 1, 14, 1, 5, 1, 5, 2, 2, 1, 15, 2, 2, 5, 4, 1, 4, 1, 51]

GAP_PROGRAM = r"""
# Export the groups of order at most 32 from the SmallGroups library, one Python dict per line.
B := function(b) if b then return "True"; else return "False"; fi; end;
L := function(l) return Concatenation("[", JoinStringsWithSeparator(List(l, String), ","), "]"); end;
EndDim := function(x) if Length(x.generators) = 0 then return x.dimension; fi; return Length(MTX.BasisModuleEndomorphisms(x)); end;
SetPrintFormattingStatus("*stdout*", false);
for n in [1..32] do
  for i in [1..NumberSmallGroups(n)] do
    G := SmallGroup(n, i);
    els := AsSSortedList(G);
    idx := g -> Position(els, g) - 1;
    tab := Concatenation(List(els, x -> List(els, y -> idx(x*y))));
    gens := GeneratorsOfGroup(G);
    s := Concatenation("{'n':", String(n), ",'i':", String(i),
      ",'name':\"", StructureDescription(G), "\"",
      ",'abelian':", B(IsAbelian(G)), ",'cyclic':", B(IsCyclic(G)),
      ",'nilpotent':", B(IsNilpotentGroup(G)), ",'supersolvable':", B(IsSupersolvableGroup(G)),
      ",'solvable':", B(IsSolvableGroup(G)),
      ",'exponent':", String(Exponent(G)), ",'center':", String(Size(Centre(G))),
      ",'derived':", String(Size(DerivedSubgroup(G))),
      ",'k':", String(NrConjugacyClasses(G)),
      ",'degrees':", String(CharacterDegrees(G)),
      ",'table':", L(tab),
      ",'gens':", L(List(gens, idx)),
      ",'classes':", String(List(ConjugacyClasses(G), c -> List(AsList(c), idx))),
      ",'normal':", String(List(NormalSubgroups(G), N -> List(AsSSortedList(N), idx))));
    for p in [2, 3] do
      m := IrreducibleModules(G, GF(p), 0);
      mods := List(m[2], x -> Concatenation("[", String(x.dimension), ",",
        String(EndDim(x)), ",",
        String(List(x.generators, M -> List(M, r -> List(r, IntFFE)))), "]"));
      s := Concatenation(s, ",'modgens", String(p), "':", L(List(m[1], idx)),
        ",'mods", String(p), "':[", JoinStringsWithSeparator(mods, ","), "]");
    od;
    s := Concatenation(s, "}");
    Print(s, "\n");
  od;
od;
QUIT;

"""



def rref(M, p):
    """Reduced row echelon form of M over F_p and the pivot columns."""
    A = np.array(M, dtype=np.int64) % p
    rows, cols = A.shape
    pivots = []
    r = 0
    for c in range(cols):
        if r == rows:
            break
        nz = np.nonzero(A[r:, c])[0]
        if len(nz) == 0:
            continue
        k = r + nz[0]
        if k != r:
            A[[r, k]] = A[[k, r]]
        inv = pow(int(A[r, c]), p - 2, p)
        A[r] = (A[r] * inv) % p
        col = A[:, c].copy()
        col[r] = 0
        A = (A - np.outer(col, A[r])) % p
        pivots.append(c)
        r += 1
    return A[:r], pivots


def rank(M, p):
    if len(M) == 0:
        return 0
    return len(rref(M, p)[1])


def rowspace(M, p):
    """A basis of the row space, as the nonzero rows of the reduced form."""
    if len(M) == 0:
        return np.zeros((0, 0), dtype=np.int64)
    return rref(M, p)[0]


def nullspace(M, p):
    """A basis of {x : M x = 0} as the rows of an array."""
    M = np.array(M, dtype=np.int64) % p
    cols = M.shape[1]
    R, piv = rref(M, p)
    free = [c for c in range(cols) if c not in piv]
    basis = []
    for f in free:
        x = np.zeros(cols, dtype=np.int64)
        x[f] = 1
        for i, c in enumerate(piv):
            x[c] = (-R[i, f]) % p
        basis.append(x)
    return np.array(basis, dtype=np.int64).reshape(len(basis), cols)


def solve(M, b, p):
    """One solution x of M x = b over F_p, or None."""
    M = np.array(M, dtype=np.int64) % p
    aug = np.concatenate([M, np.array(b, dtype=np.int64).reshape(-1, 1) % p], axis=1)
    R, piv = rref(aug, p)
    cols = M.shape[1]
    if cols in piv:
        return None
    x = np.zeros(cols, dtype=np.int64)
    for i, c in enumerate(piv):
        x[c] = R[i, cols]
    return x


def inverse(M, p):
    n = len(M)
    aug = np.concatenate([np.array(M, dtype=np.int64) % p, np.eye(n, dtype=np.int64)], axis=1)
    R, piv = rref(aug, p)
    if piv[:n] != list(range(n)):
        raise ValueError("singular")
    return R[:, n:]


class GroupAlgebra:
    def __init__(self, T, p):
        self.T = np.asarray(T)
        self.n = len(T)
        self.p = p
        n = self.n
        self.e = next(a for a in range(n) if all(self.T[a, b] == b for b in range(n)))
        self.inv = [next(b for b in range(n) if self.T[a, b] == self.e) for a in range(n)]

    def left(self, x):
        """Matrix of left multiplication by x: column b is x e_b."""
        n, p = self.n, self.p
        L = np.zeros((n, n), dtype=np.int64)
        for a in np.nonzero(x % p)[0]:
            L[self.T[a], np.arange(n)] += x[a]
        return L % p

    def mul(self, x, y):
        return self.left(x) @ y % self.p

    def unit(self, a):
        v = np.zeros(self.n, dtype=np.int64)
        v[a] = 1
        return v

    def power(self, x, k):
        r = self.unit(self.e)
        for _ in range(k):
            r = self.mul(r, x)
        return r

    def product_space(self, U, V):
        """Basis of the span of all products u v with u in U and v in V."""
        prods = [self.mul(u, v) for u in U for v in V]
        if not prods:
            return np.zeros((0, self.n), dtype=np.int64)
        return rowspace(np.array(prods), self.p)


def representation(G, T, p):
    """Every group element's matrix for each simple module from GAP (row vectors, right action)."""
    n = len(T)
    gens = G['modgens%d' % p]
    reps = []
    for d, e, mats in G['mods%d' % p]:
        mats = [np.array(M, dtype=np.int64) for M in mats]
        ident = next(a for a in range(n) if all(T[a, b] == b for b in range(n)))
        rho = {ident: np.eye(d, dtype=np.int64)}
        frontier = [ident]
        while frontier:
            new = []
            for g in frontier:
                for s, M in zip(gens, mats):
                    h = int(T[g, s])
                    if h not in rho:
                        rho[h] = rho[g] @ M % p
                        new.append(h)
            frontier = new
        assert len(rho) == n
        # homomorphism check on every pair
        for a in range(n):
            for b in range(n):
                assert np.array_equal(rho[a] @ rho[b] % p, rho[int(T[a, b])])
        reps.append({'d': d, 'e': e, 'rho': [rho[a] for a in range(n)]})
    return reps


def apply_rep(rep, x, p):
    d = rep['d']
    M = np.zeros((d, d), dtype=np.int64)
    for a in np.nonzero(x % p)[0]:
        M = M + x[a] * rep['rho'][a]
    return M % p


def radical(A, reps):
    """Basis of the Jacobson radical: the common kernel of all simple modules."""
    n, p = A.n, A.p
    rows = []
    for rep in reps:
        d = rep['d']
        # entry (i, j) of sum_a x_a rho(a) is linear in x
        for i in range(d):
            for j in range(d):
                rows.append([rep['rho'][a][i, j] for a in range(n)])
    return nullspace(np.array(rows), p)


def radical_powers(A, R):
    """dim (rad A)^k for k = 0, 1, 2, ... until zero."""
    dims = [A.n]
    P = R
    while len(P):
        dims.append(len(P))
        P = A.product_space(P, R)
    dims.append(0)
    return dims


def class_sums(A, classes):
    out = []
    for c in classes:
        v = np.zeros(A.n, dtype=np.int64)
        v[c] = 1
        out.append(v)
    return np.array(out)


def blocks(A, classes):
    """Central primitive idempotents of F_p[G] (the blocks), by Berlekamp's method on the centre."""
    p = A.p
    Z = class_sums(A, classes)          # basis of the centre, rows
    k = len(Z)
    # matrix of z -> z^p - z in the class-sum basis
    images = []
    for z in Z:
        w = (A.power(z, p) - z) % p
        coords = solve(Z.T, w, p)
        assert coords is not None
        images.append(coords)
    F = np.array(images).T % p          # column i = image of Z[i]
    K = nullspace(F, p)                  # coordinates of {z : z^p = z}
    Kel = [c @ Z % p for c in K]
    idem = [A.unit(A.e)]
    for z in Kel:
        new = []
        for e in idem:
            ze = A.mul(z, e)
            for c in range(p):
                w = (ze - c * e) % p
                f = (e - A.power(w, p - 1)) % p
                f = A.mul(f, e)
                if f.any():
                    new.append(f)
        idem = new
    assert len(idem) == len(K)
    s = sum(idem) % p
    assert np.array_equal(s, A.unit(A.e))
    for i, e in enumerate(idem):
        assert np.array_equal(A.mul(e, e), e)
        for j, f in enumerate(idem):
            if i != j:
                assert not A.mul(e, f).any()
    return idem


def berman_witt(T, classes, p):
    """Number of F_p-conjugacy classes of p-regular elements."""
    n = len(T)
    ident = next(a for a in range(n) if all(T[a, b] == b for b in range(n)))
    def order(a):
        k, x = 1, a
        while x != ident:
            x = T[x, a]
            k += 1
        return k
    def pw(a, m):
        x = ident
        for _ in range(m):
            x = T[x, a]
        return x
    cls_of = {}
    for i, c in enumerate(classes):
        for a in c:
            cls_of[a] = i
    regular = [i for i, c in enumerate(classes) if order(c[0]) % p]
    seen = set()
    count = 0
    for i in regular:
        if i in seen:
            continue
        count += 1
        a = classes[i][0]
        j = i
        while True:
            seen.add(j)
            a = pw(a, p)
            j = cls_of[a]
            if j in seen:
                break
    return count


def export_groups():
    out = subprocess.run(["gap", "-q"], input=GAP_PROGRAM, capture_output=True, text=True, check=True).stdout
    import ast
    groups = []
    for line in out.splitlines():
        if line.startswith("{"):
            g = ast.literal_eval(line)
            g["T"] = np.array(g["table"], dtype=np.int64).reshape(g["n"], g["n"])
            groups.append(g)
    return groups


def not_minimal(p, simples, binfo):
    """Bläser's characterization of algebras of minimal rank, from the types of the blocks only."""
    for b in binfo:
        mods = [simples[i] for i in b["mods"]]
        if b["simple"]:
            d, e = mods[0]
            k = d // e
            if not ((k == 1 and (e == 1 or p >= 2 * e - 2)) or (k == 2 and e == 1)):
                return True
        elif all(d == 1 and e == 1 for d, e in mods):
            continue
        elif len(mods) == 1 and mods[0][0] == mods[0][1]:
            continue
        else:
            return True
    return False


def read_decompositions(p):
    """The stored decompositions over F_p: for each group n.i its construction and its rank-one terms, each term
    three strings of digits, the coefficients of u, v, and w on the elements of SmallGroup(n, i) in GAP's sorted
    order, for the term (x, y) -> (u . x)(v . y) w of the product."""
    data = json.loads(gzip.decompress((HERE / f"decompositions-f{p}.json.gz").read_bytes()))
    if data["field"] != p:
        raise ValueError("wrong field")
    out = {}
    for key, entry in data["groups"].items():
        terms = [tuple(np.array([int(c) for c in s], dtype=np.int64) for s in term) for term in entry["terms"]]
        out[key] = (terms, entry["method"])
    return out


def check_decomposition(T, terms, p):
    n = len(T)
    X = np.zeros((n, n, n), dtype=np.int64)
    X[np.arange(n)[:, None], np.arange(n)[None, :], T] = 1
    S = np.zeros((n, n, n), dtype=np.int64)
    for u, v, w in terms:
        S = (S + np.einsum("i,j,k->ijk", u, v, w)) % p
    return np.array_equal(S, X)


def check_only():
    """Re-verify every stored decomposition against the structure tensor of its group algebra."""
    for p in (2, 3):
        data = json.loads(gzip.decompress((HERE / f"decompositions-f{p}.json.gz").read_bytes()))
        for key, entry in data["groups"].items():
            T = np.array(entry["table"], dtype=np.int64)
            terms = [tuple(np.array([int(c) for c in s], dtype=np.int64) for s in term) for term in entry["terms"]]
            if not check_decomposition(T, terms, p):
                raise ValueError(f"{key}: the decomposition over F_{p} does not reproduce the structure tensor")
        print(f"F_{p}: {len(data['groups'])} decompositions reproduce their structure tensors")


def degree_text(degrees):
    return " ".join(f"{d}^{m}" for d, m in degrees)


def main():
    groups = export_groups()
    counts = [sum(1 for g in groups if g["n"] == n) for n in range(1, 33)]
    if counts != OEIS_A000001:
        raise ValueError("group counts disagree with OEIS A000001")
    tables = {}
    decs_tables = {p: {k: v["table"] for k, v in json.loads(gzip.decompress(
        (HERE / f"decompositions-f{p}.json.gz").read_bytes()))["groups"].items()} for p in (2, 3)}
    for p in (2, 3):
        decs = read_decompositions(p)
        rows = []
        for G in groups:
            n, T, key = G["n"], G["T"], f"{G['n']}.{G['i']}"
            if not all(T[T[a, b], c] == T[a, T[b, c]] for a in range(n) for b in range(n) for c in range(n)):
                raise ValueError(f"{key} is not associative")
            A = GroupAlgebra(T, p)
            reps = representation(G, T, p)
            t = len(reps)
            R = radical(A, reps)
            dims = radical_powers(A, R)
            if n - len(R) != sum(r["d"] ** 2 // r["e"] for r in reps):
                raise ValueError(f"{key}: radical dimension")
            if berman_witt(T, G["classes"], p) != t:
                raise ValueError(f"{key}: Berman-Witt count")
            binfo = []
            for e in blocks(A, G["classes"]):
                mods = [i for i, r in enumerate(reps) if np.array_equal(apply_rep(r, e, p), np.eye(r["d"], dtype=np.int64))]
                dim = rank(np.array([A.mul(A.unit(a), e) for a in range(n)]), p)
                simple = len(mods) == 1 and dim == reps[mods[0]]["d"] ** 2 // reps[mods[0]]["e"]
                binfo.append({"mods": mods, "dim": dim, "simple": simple})
            if sorted(sum((b["mods"] for b in binfo), [])) != list(range(t)):
                raise ValueError(f"{key}: blocks")
            simples = [(r["d"], r["e"]) for r in reps]
            AS = 2 * n - t
            plus = not_minimal(p, simples, binfo)
            L = len(dims)
            bl = max(n + dims[m] + dims[k] - (dims[m + k - 1] if m + k - 1 < L else 0)
                     for m in range(1, L) for k in range(1, L))
            lower = max(AS + plus, bl)
            method = "radical-powers" if bl > AS + plus else ("alder-strassen-plus-one" if plus else "alder-strassen")
            terms, umethod = decs[key]
            if decs_tables[p][key] != T.tolist():
                raise ValueError(f"{key}: stored table differs from GAP's")
            if not check_decomposition(T, terms, p):
                raise ValueError(f"{key}: decomposition over F_{p} fails")
            upper = len(terms)
            if upper < lower:
                raise ValueError(f"{key}: upper bound below lower bound")
            degs = G["degrees"]
            minimal = max(d for d, m in degs) <= 2
            rows.append([key, n, G["name"], "yes" if G["abelian"] else "no", "yes" if G["cyclic"] else "no",
                         "yes" if G["nilpotent"] else "no", "yes" if G["supersolvable"] else "no", G["exponent"],
                         G["center"], G["k"], degree_text(degs), "yes" if minimal else "no",
                         2 * n - G["k"] if minimal else "", t, " ".join(map(str, dims[1:-1])), lower, method, upper,
                         umethod, lower if lower == upper else ""])
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["group", "order", "gap_structure", "abelian", "cyclic", "nilpotent", "supersolvable", "exponent",
                    "centre", "conjugacy_classes", "character_degrees", "complex_minimal_rank", "complex_rank",
                    "simple_modules", "radical_dimensions", "rank_lower", "lower_method", "rank_upper",
                    "upper_method", "rank"])
        w.writerows(rows)
        (HERE / f"census-groups-32-f{p}.csv.gz").write_bytes(gzip.compress(buf.getvalue().encode(), mtime=0))
        tables[p] = rows
    exact = {p: sum(1 for r in rows if r[-1] != "") for p, rows in tables.items()}
    print(f"144 groups checked; exact ranks over F_2: {exact[2]}, over F_3: {exact[3]}")


if __name__ == "__main__":
    sys.exit(check_only() if "--check" in sys.argv[1:] else main())
