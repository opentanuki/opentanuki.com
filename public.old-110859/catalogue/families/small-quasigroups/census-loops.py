#!/usr/bin/env python3
"""Census tables of small loops and quasigroups, with bounds on the tensor rank of their algebras.

The program writes, for each of seven censuses, one gzip-compressed CSV table per field of scalars
(the fields with two and three elements):

  loops            loops of order at most 6 up to isomorphism (120 rows)
  quasigroups      quasigroups of order at most 4 up to isomorphism (42 rows)
  main-classes     main classes of quasigroups (Latin squares) of order at most 7 (166 rows)
  moufang          nonassociative Moufang loops of order less than 64 (158 rows)
  steiner          Steiner loops of order at most 16 (86 rows: the cyclic group of order 2 and
                   the 85 loops of LOOPS)
  code             nonassociative code loops of order at most 64 (101 rows)
  automorphic      nonassociative automorphic loops of order less than 16 (20 rows)

Inputs. The loops of order at most 6 and the quasigroups of order at most 4 are enumerated here.
The main classes of order at most 7 start from the representatives of McKay, Meynert, and
Myrvold (files latin_mc2.txt to latin_mc7.txt of https://users.cecs.anu.edu.au/~bdm/data/latin.html),
and the other censuses from the libraries of LOOPS 3.4.5 by Nagy and Vojtechovsky, read with GAP:

    python3 census-loops.py --gap-root ROOT --mckay DIR --out DIR [--jobs 16]

where ROOT is a GAP root directory containing pkg/loops. Every table is checked here: the axioms of
every row, the counts against the OEIS, the completeness of the main classes by the mass formula
over all Latin squares, and the pairwise non-isomorphism of the library loops.

Tensor of a quasigroup Q of order n over F_q: T = sum over x, y of e_x (x) e_y (x) e_{xy}, the
structure tensor of the algebra F_q[Q]. Isotopic quasigroups have equivalent tensors, and the six
parastrophes permute the three factors, so every bound below is a bound for the main class.

Lower bounds on the tensor rank over F_q:
  * n, since every slice of T is a permutation matrix (T is concise);
  * n + 1 unless the main class contains an abelian group G with F_q[G] isomorphic to F_q^n
    (p does not divide n and the exponent of G divides q - 1): a concise tensor of rank n in a
    unital algebra makes the algebra isomorphic to F_q^n, and a loop isotopic to a group is
    isomorphic to it (Albert);
  * 2n - t when the main class contains a group G (Alder and Strassen), where t, the number of
    maximal two-sided ideals of F_q[G], is the number of classes of p-regular elements of G under
    conjugation and the power map x -> x^q (Berman and Witt);
  * n + ceil(r / 2), where r is the largest rank found of a commutator [X, Y] of matrices X, Y in the
    span of the slices X_k X_1^{-1} of one factor (Strassen); this also bounds the border rank over
    an algebraic closure of F_q.
Upper bounds:
  * n when the lower bound is n (the discrete Fourier transform of a split abelian group);
  * n^2 - n + 1 for a loop: the products x_0 y_0, (x_0 + x_i)(y_0 + y_i), and x_i y_j for i, j >= 1
    give every coefficient, with e_0 the identity;
  * decompositions found by a random walk in the flip graph (Kauers and Moosbauer), each checked
    against T before it is used;
  * for a loop L with a homomorphism onto a cyclic group of prime order p, with kernel N, the sum of
    the bounds of the p^2 blocks x in aN, y in bN, each a quasigroup of order n / p;
  * over F_3, for a central element c of order 2: F_3[L] = F_3[L/<c>] x A with A unital of dimension
    n / 2, which gives the bound of L/<c> plus (n/2)^2 - n/2 + 1.
"""
import argparse
import csv
import gzip
import io
import itertools
import json
import math
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np

LATIN = {1: 1, 2: 2, 3: 12, 4: 576, 5: 161280, 6: 812851200, 7: 61479419904000}   # OEIS A002860
REDUCED = {1: 1, 2: 1, 3: 1, 4: 4, 5: 56, 6: 9408}                                 # OEIS A000315
LOOPS = {1: 1, 2: 1, 3: 1, 4: 2, 5: 6, 6: 109}                                      # OEIS A057771
QUASIGROUPS = {1: 1, 2: 1, 3: 5, 4: 35}                                             # OEIS A057991
MAIN_CLASSES = {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 12, 7: 147}                        # OEIS A003090
MOUFANG = {12: 1, 16: 5, 20: 1, 24: 5, 28: 1, 32: 71, 36: 4, 40: 5, 42: 1, 44: 1, 48: 51,
           52: 1, 54: 2, 56: 4, 60: 5}                                              # OEIS A090750
STEINER = {4: 1, 8: 1, 10: 1, 14: 2, 16: 80}                                        # OEIS A030129, v + 1
CODE = {16: 5, 32: 16, 64: 80}                                                      # O'Brien and Vojtechovsky
AUTOMORPHIC = {6: 1, 8: 7, 10: 3, 12: 2, 14: 5, 15: 2}                              # LOOPS manual
FIELDS = (2, 3)

# ----------------------------------------------------------------------------------------------
# Tables: a table of order n is a numpy array of shape (n, n) with t[x, y] = xy.


def is_latin(t):
    n = len(t)
    full = np.arange(n)
    return all((np.sort(t[i]) == full).all() and (np.sort(t[:, i]) == full).all() for i in range(n))


def identity_of(t):
    n = len(t)
    for e in range(n):
        if (t[e] == np.arange(n)).all() and (t[:, e] == np.arange(n)).all():
            return e
    return None


def associative(t):
    return bool((t[t, :] == t[:, t]).all())  # (xy)z = x(yz): t[t[x,y], z] == t[x, t[y,z]]


def commutative(t):
    return bool((t == t.T).all())


def assoc_triples(t):
    n = len(t)
    x, y, z = np.meshgrid(np.arange(n), np.arange(n), np.arange(n), indexing="ij")
    return x, y, z


def moufang(t):
    x, y, z = assoc_triples(t)
    return bool((t[t[x, y], t[z, x]] == t[x, t[t[y, z], x]]).all())


def left_bol(t):
    x, y, z = assoc_triples(t)
    return bool((t[x, t[y, t[x, z]]] == t[t[x, t[y, x]], z]).all())


def right_bol(t):
    x, y, z = assoc_triples(t)
    return bool((t[t[t[z, x], y], x] == t[z, t[t[x, y], x]]).all())


def flexible(t):
    n = len(t)
    x, y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    return bool((t[t[x, y], x] == t[x, t[y, x]]).all())


def inverse_property(t):
    n, e = len(t), identity_of(t)
    inv = np.array([int(np.where(t[x] == e)[0][0]) for x in range(n)])
    if not all(t[inv[x], x] == e for x in range(n)):
        return False
    x, y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    return bool((t[inv[x], t[x, y]] == y).all() and (t[t[y, x], inv[x]] == y).all())


def divisions(t):
    n = len(t)
    ld = np.zeros_like(t)
    rd = np.zeros_like(t)
    for x in range(n):
        for y in range(n):
            ld[x, t[x, y]] = y   # x \ (xy) = y
            rd[t[x, y], y] = x   # (xy) / y = x
    return ld, rd


def automorphic(t):
    """Every inner mapping is an automorphism: the generators L(x,y), R(x,y), T(x) are checked."""
    n = len(t)
    ld, rd = divisions(t)
    idx = np.arange(n)
    gens = []
    for x in range(n):
        gens.append(ld[x, t[idx, x]])                       # T(x) = L_x^{-1} R_x
        for y in range(n):
            gens.append(ld[t[y, x], t[y, t[x, idx]]])       # L(x,y) = L_{yx}^{-1} L_y L_x
            gens.append(rd[t[t[idx, x], y], t[x, y]])       # R(x,y) = R_{xy}^{-1} R_y R_x
    for g in gens:
        if not (g[t] == t[g[:, None], g[None, :]]).all():
            return False
    return True


def steiner(t):
    e = identity_of(t)
    n = len(t)
    x, y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    return bool(commutative(t) and (np.diag(t) == e).all() and (t[x, t[x, y]] == y).all())


def center(t):
    """Elements that commute and associate with everything."""
    n = len(t)
    out = []
    for c in range(n):
        if not ((t[c] == t[:, c]).all()):
            continue
        y, z = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
        if ((t[t[c, y], z] == t[c, t[y, z]]).all() and (t[t[y, c], z] == t[y, t[c, z]]).all()
                and (t[t[y, z], c] == t[y, t[z, c]]).all()):
            out.append(c)
    return out


def code_loop(t):
    """Moufang, with squares, commutators, and associators in a central subloop of order 2."""
    if not moufang(t):
        return False
    n, e = len(t), identity_of(t)
    ld, _ = divisions(t)
    found = set(int(v) for v in np.diag(t))
    x, y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    found |= set(int(v) for v in np.unique(ld[t[y, x], t[x, y]]))       # [x, y] with xy = (yx)[x,y]
    a, b, c = assoc_triples(t)
    found |= set(int(v) for v in np.unique(ld[t[a, t[b, c]], t[t[a, b], c]]))  # (ab)c = (a(bc))[a,b,c]
    found.discard(e)
    return len(found) == 1 and found <= set(center(t))


# ----------------------------------------------------------------------------------------------
# Isomorphism of loops, by extending a map from generators.


def element_signatures(t):
    n = len(t)
    e = identity_of(t)
    sig = []
    for x in range(n):
        p, k = x, 1
        while p != e and k <= n:
            p, k = t[p, x], k + 1
        cyc_l = tuple(sorted(cycle_type(t[x])))
        cyc_r = tuple(sorted(cycle_type(t[:, x])))
        comm = int((t[x] == t[:, x]).sum())
        sig.append((k, cyc_l, cyc_r, comm, int(t[x, x] == e)))
    return sig


def cycle_type(p):
    seen, out = set(), []
    for s in range(len(p)):
        if s in seen:
            continue
        k, c = 0, s
        while c not in seen:
            seen.add(c)
            c = p[c]
            k += 1
        out.append(k)
    return out


def isomorphic(a, b):
    n = len(a)
    if n != len(b):
        return False
    sa, sb = element_signatures(a), element_signatures(b)
    if sorted(sa) != sorted(sb):
        return False
    ea, eb = identity_of(a), identity_of(b)
    # generators of a, preferring rare signatures
    counts = {}
    for s in sa:
        counts[s] = counts.get(s, 0) + 1
    order = sorted(range(n), key=lambda x: (counts[sa[x]], x))
    gens, span = [], {ea}
    while len(span) < n:
        g = next(x for x in order if x not in span)
        gens.append(g)
        span = closure(a, span | {g})
    cand = [[y for y in range(n) if sb[y] == sa[g]] for g in gens]

    def extend(mapping, inverse):
        changed = True
        while changed:
            changed = False
            keys = list(mapping)
            for x in keys:
                for y in keys:
                    z, w = a[x, y], b[mapping[x], mapping[y]]
                    if z in mapping:
                        if mapping[z] != w:
                            return None
                    else:
                        if w in inverse:
                            return None
                        mapping[z] = w
                        inverse[w] = z
                        changed = True
        return mapping

    def search(i, mapping, inverse):
        if i == len(gens):
            return len(mapping) == n
        for y in cand[i]:
            if y in inverse:
                continue
            m, inv = dict(mapping), dict(inverse)
            m[gens[i]] = y
            inv[y] = gens[i]
            if extend(m, inv) is not None and search(i + 1, m, inv):
                return True
        return False

    return search(0, {ea: eb}, {eb: ea})


def closure(t, s):
    s = set(s)
    while True:
        new = {int(t[x, y]) for x in s for y in s} - s
        if not new:
            return s
        s |= new


def pairwise_nonisomorphic(tables):
    buckets = {}
    for i, t in enumerate(tables):
        buckets.setdefault(tuple(sorted(element_signatures(t))), []).append(i)
    for members in buckets.values():
        for i, j in itertools.combinations(members, 2):
            if isomorphic(tables[i], tables[j]):
                return False
    return True


# ----------------------------------------------------------------------------------------------
# Enumeration of small Latin squares and canonical forms.


def latin_squares(n, reduced=False):
    out, rows, cols = [], [], [set() for _ in range(n)]

    def rec(i):
        if i == n:
            out.append(np.array(rows, dtype=np.int64))
            return
        row, used = [None] * n, set()

        def fill(j):
            if j == n:
                rows.append(list(row))
                for jj, v in enumerate(row):
                    cols[jj].add(v)
                rec(i + 1)
                for jj, v in enumerate(row):
                    cols[jj].discard(v)
                rows.pop()
                return
            if reduced and i == 0:
                choices = [j]
            elif reduced and j == 0:
                choices = [i]
            else:
                choices = range(n)
            for v in choices:
                if v in used or v in cols[j]:
                    continue
                row[j] = v
                used.add(v)
                fill(j + 1)
                used.discard(v)

        fill(0)

    rec(0)
    return out


def lexmin(arr):
    """Index of the lexicographically least row of a 2-dimensional array."""
    idx = np.arange(len(arr))
    for col in range(arr.shape[1]):
        v = arr[idx, col]
        idx = idx[v == v.min()]
        if len(idx) == 1:
            break
    return idx[0]


def iso_canonical(t, fix=None):
    """Least relabelled table (row-major) and the order of the automorphism group."""
    n = len(t)
    rest = [x for x in range(n) if x != fix]
    perms = []
    for q in itertools.permutations(rest):
        p = [0] * n
        if fix is not None:
            p[fix] = 0
            for x, y in zip(rest, q):
                p[x] = y
        else:
            p = list(q)
        perms.append(p)
    P = np.array(perms)
    m = len(P)
    U = np.empty((m, n, n), dtype=np.int64)
    U[np.arange(m)[:, None, None], P[:, :, None], P[:, None, :]] = P[np.arange(m)[:, None, None], t[None, :, :]]
    flat = U.reshape(m, -1)
    k = lexmin(flat)
    aut = int((flat == t.reshape(1, -1)).all(axis=1).sum())
    return tuple(int(v) for v in flat[k]), aut


_GAMMA = {}


def gammas(n):
    if n not in _GAMMA:
        _GAMMA[n] = np.array(list(itertools.permutations(range(1, n))), dtype=np.int64).reshape(-1, n - 1) \
            if n > 1 else np.zeros((1, 0), dtype=np.int64)
    return _GAMMA[n]


def reduced_isotopes(t):
    """All n^2 (n-1)! reduced isotopes of t, as rows of a 2-dimensional array."""
    n = len(t)
    out = []
    G = gammas(n)
    m = len(G)
    for r in range(n):
        for c in range(n):
            pivot = t[r, c]
            others = [s for s in range(n) if s != pivot]
            gamma = np.zeros((m, n), dtype=np.int64)
            gamma[:, others] = G
            alpha = gamma[:, t[:, c]]
            beta = gamma[:, t[r, :]]
            U = np.empty((m, n, n), dtype=np.int64)
            U[np.arange(m)[:, None, None], alpha[:, :, None], beta[:, None, :]] = \
                gamma[np.arange(m)[:, None, None], t[None, :, :]]
            out.append(U.reshape(m, -1))
    return np.concatenate(out)


def conjugates(t):
    n = len(t)
    tri = np.array([(i, j, t[i, j]) for i in range(n) for j in range(n)])
    out = []
    for perm in itertools.permutations(range(3)):
        u = np.zeros((n, n), dtype=np.int64)
        u[tri[:, perm[0]], tri[:, perm[1]]] = tri[:, perm[2]]
        out.append(u)
    return out


def void_rows(arr):
    a = np.ascontiguousarray(arr.astype(np.uint8))
    return a.view(np.dtype((np.void, a.shape[1]))).ravel()


def main_class(t):
    """Least reduced square of the main class, the order of the autoparatopism group, and the
    number of Latin squares in the main class."""
    n = len(t)
    iso0 = np.unique(void_rows(reduced_isotopes(t)))
    atp = n * n * math.factorial(n - 1) // len(iso0)
    rows0 = {v.tobytes() for v in iso0}
    best, same = None, 0
    for u in conjugates(t):
        iso = void_rows(reduced_isotopes(u))
        least = np.sort(iso)[0]
        same += least.tobytes() in rows0
        cand = tuple(np.frombuffer(least.tobytes(), dtype=np.uint8).tolist())
        if best is None or cand < best:
            best = cand
    par = atp * same
    return best, par, 6 * math.factorial(n) ** 3 // par


def code_text(table):
    return "".join(str(v) for v in table)


# ----------------------------------------------------------------------------------------------
# Groups: Alder-Strassen and splitting.


def group_data(t, q):
    """For a group table: (split, t) where split says F_q[G] = F_q^n and t is the number of maximal
    two-sided ideals of F_q[G]."""
    n, e = len(t), identity_of(t)
    p = {2: 2, 3: 3}[q]
    inv = [int(np.where(t[x] == e)[0][0]) for x in range(n)]
    order = []
    for x in range(n):
        y, k = x, 1
        while y != e:
            y, k = t[y, x], k + 1
        order.append(k)
    expo = math.lcm(*order)
    split = commutative(t) and n % p and (q - 1) % expo == 0
    cls = list(range(n))

    def find(x):
        while cls[x] != x:
            cls[x] = cls[cls[x]]
            x = cls[x]
        return x

    def union(x, y):
        cls[find(x)] = find(y)

    for x in range(n):
        for g in range(n):
            union(x, t[t[g, x], inv[g]])
        y = e
        for _ in range(q):
            y = t[y, x]
        union(x, y)
    regular = {find(x) for x in range(n) if order[x] % p}
    return bool(split), len(regular)


def loop_isotope_group(t):
    """For a reduced square (a loop with identity 0), whether it is a group."""
    return associative(t)


# ----------------------------------------------------------------------------------------------
# Strassen's commutator bound.


def rank_mod(m, p):
    m = m.copy() % p
    rows, cols = m.shape
    r = 0
    for c in range(cols):
        piv = None
        for i in range(r, rows):
            if m[i, c]:
                piv = i
                break
        if piv is None:
            continue
        m[[r, piv]] = m[[piv, r]]
        inv = pow(int(m[r, c]), p - 2, p)
        m[r] = (m[r] * inv) % p
        nz = np.nonzero(m[:, c])[0]
        for i in nz:
            if i != r:
                m[i] = (m[i] - m[i, c] * m[r]) % p
        r += 1
        if r == rows:
            break
    return r


def slices(t, signs=None):
    """The slices of the tensor in each of the three factors, as integer matrices."""
    n = len(t)
    s = np.ones((n, n), dtype=np.int64) if signs is None else signs
    T = np.zeros((n, n, n), dtype=np.int64)
    x, y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    T[x, y, t] = s
    return [T, T.transpose(1, 0, 2), T.transpose(2, 0, 1)]


def inverse_mod(m, p):
    n = len(m)
    a = np.concatenate([m % p, np.eye(n, dtype=np.int64)], axis=1)
    r = 0
    for c in range(n):
        piv = next(i for i in range(r, n) if a[i, c])
        a[[r, piv]] = a[[piv, r]]
        a[r] = (a[r] * pow(int(a[r, c]), p - 2, p)) % p
        for i in range(n):
            if i != r and a[i, c]:
                a[i] = (a[i] - a[i, c] * a[r]) % p
        r += 1
    return a[:, n:]


def strassen(t, p, rng, trials=None):
    """Largest rank found of [X_2 X_1^{-1}, X_3 X_1^{-1}] for slices X_1 (invertible), X_2, X_3 in the
    span of the slices of one factor, over F_p: basis slices and random combinations."""
    n = len(t)
    if n < 3:
        return 0
    if trials is None:
        trials = 200 if n <= 7 else (60 if n <= 16 else 12)
    best = 0
    for T in slices(t):
        firsts = [T[k] for k in range(n)][:4]
        for _ in range(trials):
            X = sum(rng.randrange(p) * M for M in T) % p
            if rank_mod(X, p) == n:
                firsts.append(X)
        for X1 in firsts:
            inv = inverse_mod(X1, p)
            A = [(T[k] @ inv) % p for k in range(n)]
            for _ in range(max(2, trials // len(firsts) + 1)):
                X = sum(rng.randrange(p) * M for M in A) % p
                Y = sum(rng.randrange(p) * M for M in A) % p
                best = max(best, rank_mod((X @ Y - Y @ X) % p, p))
            for _ in range(2):
                i, j = rng.randrange(n), rng.randrange(n)
                best = max(best, rank_mod((A[i] @ A[j] - A[j] @ A[i]) % p, p))
    return best


# ----------------------------------------------------------------------------------------------
# Flip-graph search, in C.

FLIP_C = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { uint64_t p, m; } vec;
typedef struct { vec f[3]; } term;
static int Q, N, R, LIMIT;
static uint64_t st;
static term *S;
static uint64_t rnd(void) { st ^= st << 13; st ^= st >> 7; st ^= st << 17; return st; }
static int is_zero(vec a) { return a.p == 0 && a.m == 0; }
static int eq(vec a, vec b) { return a.p == b.p && a.m == b.m; }
static vec neg(vec a) { vec r; if (Q == 2) return a; r.p = a.m; r.m = a.p; return r; }
static vec add(vec a, vec b) {
  vec r;
  if (Q == 2) { r.p = a.p ^ b.p; r.m = 0; return r; }
  uint64_t two_p = a.p & b.p, two_m = a.m & b.m, zero = (a.p & b.m) | (a.m & b.p);
  uint64_t only_p = (a.p ^ b.p) & ~(a.m | b.m), only_m = (a.m ^ b.m) & ~(a.p | b.p);
  r.p = (only_p | two_m) & ~zero; r.m = (only_m | two_p) & ~zero; return r;
}
static vec sub(vec a, vec b) { return add(a, neg(b)); }
static int ratio(vec a, vec b) { if (eq(a, b)) return 1; if (Q == 3 && eq(a, neg(b))) return 2; return 0; }
static vec scale(vec a, int s) { return s == 2 ? neg(a) : a; }
static void remove_term(int i) { S[i] = S[--R]; }
static int reduce_at(int i) {
  for (int k = 0; k < 3; k++) if (is_zero(S[i].f[k])) { remove_term(i); return 1; }
  for (int j = 0; j < R; j++) {
    if (j == i) continue;
    for (int k = 0; k < 3; k++) {
      int k1 = (k + 1) % 3, k2 = (k + 2) % 3;
      int s1 = ratio(S[i].f[k1], S[j].f[k1]); if (!s1) continue;
      int s2 = ratio(S[i].f[k2], S[j].f[k2]); if (!s2) continue;
      int s = (s1 * s2) % 3; if (Q == 2) s = 1;
      S[j].f[k] = add(S[j].f[k], scale(S[i].f[k], s));
      remove_term(i);
      int jj = (j == R) ? i : j;
      if (is_zero(S[jj].f[k])) remove_term(jj);
      return 1;
    }
  }
  return 0;
}
static int try_flip(void) {
  int i = rnd() % R, k = rnd() % 3, start = rnd() % R;
  for (int t = 0; t < R; t++) {
    int j = (start + t) % R;
    if (j == i) continue;
    int s = ratio(S[i].f[k], S[j].f[k]); if (!s) continue;
    int k1 = (k + 1) % 3, k2 = (k + 2) % 3;
    if (rnd() & 1) { int tmp = k1; k1 = k2; k2 = tmp; }
    vec Bi = scale(S[i].f[k1], s), Ci = S[i].f[k2], Bj = S[j].f[k1], Cj = S[j].f[k2];
    int mu = (Q == 3 && (rnd() & 1)) ? 2 : 1;
    S[i].f[k] = S[j].f[k]; S[i].f[k1] = Bi; S[i].f[k2] = add(Ci, scale(Cj, mu));
    S[j].f[k1] = sub(Bj, scale(Bi, mu));
    int hi = i > j ? i : j, lo = i > j ? j : i, r0 = R;
    reduce_at(hi);
    if (R == r0) reduce_at(lo); else if (lo < R) reduce_at(lo);
    return 1;
  }
  return 0;
}
static void plus_transition(void) {
  if (R < 2 || R >= LIMIT) return;
  int i = rnd() % R, j = rnd() % R; if (i == j) return;
  int k = rnd() % 3;
  term extra = S[j]; extra.f[k] = S[i].f[k];
  S[j].f[k] = sub(S[j].f[k], S[i].f[k]); S[R++] = extra;
  if (is_zero(S[j].f[k])) remove_term(j);
}
int main(void) {
  long long flips, plateau; unsigned long long seed; int E;
  if (scanf("%d %d %llu %lld %lld %d", &Q, &N, &seed, &flips, &plateau, &E) != 6) return 1;
  st = seed * 2654435761ULL + 88172645463325252ULL;
  LIMIT = E + 32;
  S = malloc(sizeof(term) * (E + 64)); term *best = malloc(sizeof(term) * (E + 64));
  R = 0;
  for (int e = 0; e < E; e++) {
    int i, j, k, c; if (scanf("%d %d %d %d", &i, &j, &k, &c) != 4) return 1;
    term t; memset(&t, 0, sizeof t);
    t.f[0].p = 1ULL << i; t.f[1].p = 1ULL << j;
    if (c == 1) t.f[2].p = 1ULL << k; else t.f[2].m = 1ULL << k;
    S[R++] = t;
  }
  int bestR = R; memcpy(best, S, sizeof(term) * R);
  long long since = 0;
  for (long long it = 0; it < flips; it++) {
    if (!try_flip()) continue;
    if (R < bestR) { bestR = R; memcpy(best, S, sizeof(term) * R); since = 0; }
    else if (++since > plateau) {
      if (R > bestR + 2) { R = bestR; memcpy(S, best, sizeof(term) * R); }
      plus_transition(); since = 0;
    }
  }
  printf("%d\n", bestR);
  for (int t = 0; t < bestR; t++) for (int k = 0; k < 3; k++) {
    for (int x = 0; x < N; x++) printf("%d", (best[t].f[k].p >> x) & 1 ? 1 : ((best[t].f[k].m >> x) & 1 ? 2 : 0));
    printf(k < 2 ? " " : "\n");
  }
  return 0;
}
"""

FLIP = None


def build_flip(workdir):
    global FLIP
    src = os.path.join(workdir, "flip.c")
    with open(src, "w") as f:
        f.write(FLIP_C)
    FLIP = os.path.join(workdir, "flip")
    subprocess.run(["gcc", "-O2", "-o", FLIP, src], check=True)


def flip_search(args):
    """Least decomposition found for the tensor of the table t over F_q: (number of terms, terms)."""
    t, q, seeds, flips, plateau, flip_path = args
    n = len(t)
    entries = [(x, y, int(t[x, y]), 1) for x in range(n) for y in range(n)]
    return flip_entries((entries, n, q, seeds, flips, plateau, flip_path))


def flip_entries(args):
    """Least decomposition found for the tensor with the nonzero entries (i, j, k, c), each checked:
    (number of terms, terms), or (None, None) when no run improves on the entries themselves."""
    entries, n, q, seeds, flips, plateau, flip_path = args
    best, best_terms = None, None
    for seed in seeds:
        inp = f"{q} {n} {seed} {flips} {plateau} {len(entries)}\n" + \
            "\n".join(f"{a} {b} {c} {d}" for a, b, c, d in entries)
        out = subprocess.run([flip_path], input=inp, capture_output=True, text=True, check=True).stdout.split("\n")
        r = int(out[0])
        if best is not None and r >= best:
            continue
        terms = [tuple(tuple(int(ch) for ch in part) for part in line.split()) for line in out[1:1 + r]]
        if verify_entries(entries, n, q, terms):
            best, best_terms = r, terms
    return best, best_terms


def tensor_of_entries(entries, n, q):
    T = np.zeros((n, n, n), dtype=np.int64)
    for a, b, c, d in entries:
        T[a, b, c] = d % q
    return T


def verify_entries(entries, n, q, terms):
    """Whether the terms sum to the tensor with the given entries over F_q."""
    if not terms:
        return not any(d % q for *_, d in entries)
    A, B, C = (np.array([term[k] for term in terms], dtype=np.int64) for k in range(3))
    return bool(((np.einsum("ri,rj,rk->ijk", A, B, C, optimize=True) - tensor_of_entries(entries, n, q)) % q
                 == 0).all())


def table_entries(t):
    n = len(t)
    return [(x, y, int(t[x, y]), 1) for x in range(n) for y in range(n)]


def vec(n, q, coeffs):
    v = [0] * n
    for i, c in coeffs:
        v[i] = (v[i] + c) % q
    return tuple(v)


def unital_terms(entries, n, e, q):
    """The n^2 - n + 1 products x_e y_e, (x_e + x_i)(y_e + y_i), and x_i y_j (i, j != e) of a bilinear
    map with the identity basis element e, given by its entries."""
    prod = {(a, b): (c, d) for a, b, c, d in entries}
    others = [i for i in range(n) if i != e]
    terms = [(vec(n, q, [(e, 1), (i, 1)]), vec(n, q, [(e, 1), (i, 1)]), vec(n, q, [(i, 1)])) for i in others]
    terms.append((vec(n, q, [(e, 1)]), vec(n, q, [(e, 1)]), vec(n, q, [(e, 1)] + [(i, -1) for i in others])))
    for i in others:
        for j in others:
            k, d = prod[i, j]
            w = vec(n, q, [(k, d)] + ([(i, -1)] if i == j else []))
            if any(w):
                terms.append((vec(n, q, [(i, 1)]), vec(n, q, [(j, 1)]), w))
    return terms


def homomorphism_space(t, p):
    """A basis of the homomorphisms onto Z/p, as value vectors over F_p."""
    n = len(t)
    M = np.zeros((n * n, n), dtype=np.int64)
    idx = np.arange(n * n)
    xs, ys = np.divmod(idx, n)
    np.add.at(M, (idx, xs), 1)
    np.add.at(M, (idx, ys), 1)
    np.add.at(M, (idx, t.ravel()), -1)
    m = M % p
    piv_cols, r = [], 0
    for c in range(n):
        nz = np.nonzero(m[r:, c])[0]
        if len(nz) == 0:
            continue
        piv = r + nz[0]
        m[[r, piv]] = m[[piv, r]]
        m[r] = (m[r] * pow(int(m[r, c]), p - 2, p)) % p
        col = m[:, c].copy()
        col[r] = 0
        m = (m - np.outer(col, m[r])) % p
        piv_cols.append(c)
        r += 1
        if r == len(m):
            break
    basis = []
    for f in [c for c in range(n) if c not in piv_cols]:
        v = np.zeros(n, dtype=np.int64)
        v[f] = 1
        for i, c in enumerate(piv_cols):
            v[c] = (-m[i, f]) % p
        basis.append(v)
    return basis


def dft_terms(t, q):
    """The n products of the discrete Fourier transform of a split abelian group over F_q (here the
    trivial group, or an elementary abelian 2-group over F_3, whose characters take the values +-1)."""
    n = len(t)
    if n == 1:
        return [((1,), (1,), (1,))]
    assert q == 3
    basis = homomorphism_space(t, 2)
    inv_n = pow(n, -1, 3)
    terms = []
    for coeffs in itertools.product(range(2), repeat=len(basis)):
        v = sum(c * b for c, b in zip(coeffs, basis)) % 2
        chi = tuple(1 if x == 0 else 2 for x in v)
        terms.append((chi, chi, tuple((inv_n * x) % 3 for x in chi)))
    assert len(terms) == n
    return terms


def main_class_map(t):
    """The code of the main class and the map to it: (code, (p, alpha, beta, gamma)) with
    R[alpha[x], beta[y]] = gamma[u[x, y]] for the least reduced square R and the conjugate u of t whose
    (row, column, symbol) triples are those of t in the order p."""
    n = len(t)
    G = gammas(n)
    m = len(G)
    best = None
    for p, u in zip(itertools.permutations(range(3)), conjugates(t)):
        iso = void_rows(reduced_isotopes(u))
        i = int(np.argsort(iso, kind="stable")[0])
        cand = tuple(np.frombuffer(iso[i].tobytes(), dtype=np.uint8).tolist())
        if best is None or cand < best[0]:
            rc, gi = divmod(i, m)
            r, c = divmod(rc, n)
            pivot = u[r, c]
            gamma = np.zeros(n, dtype=np.int64)
            gamma[[s for s in range(n) if s != pivot]] = G[gi]
            best = (cand, (p, gamma[u[:, c]], gamma[u[r, :]], gamma))
    code, (p, alpha, beta, gamma) = best
    R = np.array(code).reshape(n, n)
    u = conjugates(t)[list(itertools.permutations(range(3))).index(p)]
    assert (R[alpha[:, None], beta[None, :]] == gamma[u]).all()
    return code, (p, alpha, beta, gamma)


def from_class(terms, mp):
    """Terms of the tensor of the representative R, carried to the tensor of t."""
    p, alpha, beta, gamma = mp
    out = []
    for term in terms:
        new = [tuple(term[0][a] for a in alpha), tuple(term[1][b] for b in beta), tuple(term[2][g] for g in gamma)]
        old = [None] * 3
        for k in range(3):
            old[p[k]] = new[k]
        out.append(tuple(old))
    return out


def to_class(terms, mp):
    """Terms of the tensor of t, carried to the tensor of the representative R."""
    p, alpha, beta, gamma = mp
    n = len(alpha)
    out = []
    for term in terms:
        new = [term[p[k]] for k in range(3)]
        res = []
        for vecs, perm in zip(new, (alpha, beta, gamma)):
            w = [0] * n
            for x, c in enumerate(vecs):
                w[perm[x]] = c
            res.append(tuple(w))
        out.append(tuple(res))
    return out


def embed(terms, n, rows, cols, syms):
    """Terms of a block, carried to the coordinates rows, cols, syms of a tensor of dimension n."""
    out = []
    for a, b, c in terms:
        A, B, C = [0] * n, [0] * n, [0] * n
        for i, x in enumerate(rows):
            A[x] = a[i]
        for j, y in enumerate(cols):
            B[y] = b[j]
        for k, z in enumerate(syms):
            C[z] = c[k]
        out.append((tuple(A), tuple(B), tuple(C)))
    return out


def central_split(L):
    """For a loop with a central element c of order 2: the coset representatives (the identity first),
    c, the table of the quotient by {1, c} on the representatives, and the entries of the tensor of the
    factor (1 - c)/2 F[L] on the images of the representatives."""
    e = identity_of(L)
    for c in center(L):
        if c != e and L[c, c] == e:
            break
    else:
        return None
    n = len(L)
    reps, seen = [], set()
    for x in [e] + [x for x in range(n) if x != e]:
        if x not in seen:
            reps.append(x)
            seen |= {x, int(L[x, c])}
    pos = {x: i for i, x in enumerate(reps)}
    m = len(reps)
    quotient = np.zeros((m, m), dtype=np.int64)
    entries = []
    for i, x in enumerate(reps):
        for j, y in enumerate(reps):
            z = int(L[x, y])
            k, d = (pos[z], 1) if z in pos else (pos[int(L[z, c])], 2)
            quotient[i, j] = k
            entries.append((i, j, k, d))
    return reps, c, quotient, entries


def compose_split(L, reps, c, plus_terms, minus_terms, q):
    """Terms of F_3[L] from terms of the quotient (on the representatives) and of the factor
    (1 - c)/2 F_3[L]: x maps to (x_s + x_sc) and (x_s - x_sc), and z_k to z_k (s_k +- s_k c)/2."""
    n = len(L)
    half = pow(2, -1, q)
    out = []
    for terms, sign in ((plus_terms, 1), (minus_terms, -1)):
        for a, b, w in terms:
            A, B, C = [0] * n, [0] * n, [0] * n
            for k, s in enumerate(reps):
                sc = int(L[s, c])
                A[s], A[sc] = a[k] % q, (sign * a[k]) % q
                B[s], B[sc] = b[k] % q, (sign * b[k]) % q
                C[s], C[sc] = (half * w[k]) % q, (sign * half * w[k]) % q
            out.append((tuple(A), tuple(B), tuple(C)))
    return out


def check_decomposition(t, q, terms):
    n = len(t)
    T = np.zeros((n, n, n), dtype=np.int64)
    for a, b, c in terms:
        va = np.array([int(ch) for ch in a])
        vb = np.array([int(ch) for ch in b])
        vc = np.array([int(ch) for ch in c])
        T += np.einsum("i,j,k->ijk", va, vb, vc)
    target = np.zeros((n, n, n), dtype=np.int64)
    x, y = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    target[x, y, t] = 1
    return bool(((T - target) % q == 0).all())


# ----------------------------------------------------------------------------------------------
# Recursive upper bounds for larger loops.


def homomorphisms_to_cyclic(t, p):
    """A homomorphism onto Z/p, as a list of values, or None: solved as a linear system over F_p."""
    n = len(t)
    M = np.zeros((n * n, n), dtype=np.int64)
    idx = np.arange(n * n)
    xs, ys = np.divmod(idx, n)
    np.add.at(M, (idx, xs), 1)
    np.add.at(M, (idx, ys), 1)
    np.add.at(M, (idx, t.ravel()), -1)
    m = M % p
    piv_cols, r = [], 0
    for c in range(n):
        nz = np.nonzero(m[r:, c])[0]
        if len(nz) == 0:
            continue
        piv = r + nz[0]
        m[[r, piv]] = m[[piv, r]]
        m[r] = (m[r] * pow(int(m[r, c]), p - 2, p)) % p
        col = m[:, c].copy()
        col[r] = 0
        m = (m - np.outer(col, m[r])) % p
        piv_cols.append(c)
        r += 1
        if r == len(m):
            break
    free = [c for c in range(n) if c not in piv_cols]
    for f in free:
        v = np.zeros(n, dtype=np.int64)
        v[f] = 1
        for i, c in enumerate(piv_cols):
            v[c] = (-m[i, f]) % p
        if v.any():
            return v
    return None


def loop_isotope(t):
    """A principal loop isotope of a Latin square: x o y = (x / b)(a \\ y) with a = b = 0."""
    n = len(t)
    ld, rd = divisions(t)
    u = np.zeros_like(t)
    for x in range(n):
        for y in range(n):
            u[x, y] = t[rd[x, 0], ld[0, y]]
    return u


class Bounds:
    """Upper bounds with their decompositions: upper(t) is (number of terms, terms) for the tensor of the
    table t, in the coordinates of t."""

    def __init__(self, small_terms, q, flip_path=None):
        self.small_terms = small_terms    # main class code -> terms of its representative, orders <= 7
        self.q = q
        self.flip_path = flip_path
        self.cache = {}

    def upper(self, t, flip_budget=None):
        n = len(t)
        key = t.tobytes()
        if key in self.cache:
            return self.cache[key]
        if n <= 7:
            code, mp = main_class_map(t)
            terms = from_class(self.small_terms[code], mp)
            res = (len(terms), terms)
        else:
            res = self.structural(t)
            if flip_budget:
                L, back = self.loop_of(t)
                r, terms = flip_search((L, self.q) + flip_budget)
                if r is not None and r < res[0]:
                    res = (r, back(terms))
        self.cache[key] = res
        return res

    def loop_of(self, t):
        """A loop isotope L of t, with the map carrying terms of L to terms of t."""
        if identity_of(t) is not None:
            return t, lambda terms: terms
        L = loop_isotope(t)
        ld, rd = divisions(t)
        rho, lam = rd[:, 0], ld[0, :]
        n = len(t)
        return L, lambda terms: embed(terms, n, list(rho), list(lam), list(range(n)))

    def structural(self, t):
        """The least of n^2 - n + 1, the Fourier transform of a split abelian group, block sums over
        homomorphisms onto Z/p, and over F_3 the splitting by a central element of order 2."""
        n = len(t)
        q = self.q
        L, back = self.loop_of(t)
        if associative(L) and group_data(L, q)[0]:
            terms = dft_terms(L, q)
            return len(terms), back(terms)
        best = unital_terms(table_entries(L), n, identity_of(L), q)
        for p in (2, 3, 5, 7):
            if n % p or n == p:
                continue
            basis = homomorphism_space(L, p)
            if not basis:
                continue
            h = basis[0]
            cosets = [[x for x in range(n) if h[x] == a] for a in range(p)]
            terms = []
            for a in range(p):
                for b in range(p):
                    target = cosets[(a + b) % p]
                    pos = {z: i for i, z in enumerate(target)}
                    block = np.array([[pos[int(L[x, y])] for y in cosets[b]] for x in cosets[a]])
                    terms += embed(self.upper(block)[1], n, cosets[a], cosets[b], target)
            if len(terms) < len(best):
                best = terms
        if q == 3 and n % 2 == 0:
            split = central_split(L)
            if split is not None:
                reps, c, quotient, entries = split
                m = len(reps)
                minus = unital_terms(entries, m, 0, q)
                if m <= 16 and self.flip_path:
                    r, terms = flip_entries((entries, m, 3, list(range(1, 13)), 2000000, 2000, self.flip_path))
                    if r is not None and r < len(minus):
                        minus = terms
                plus = self.upper(quotient)[1]
                if len(plus) + len(minus) < len(best):
                    best = compose_split(L, reps, c, plus, minus, q)
        return len(best), back(best)


def quotient_by(t, normal):
    n = len(t)
    cosets, label = [], {}
    for x in range(n):
        if x in label:
            continue
        cs = sorted({int(t[x, s]) for s in normal})
        for y in cs:
            label[y] = len(cosets)
        cosets.append(cs)
    m = len(cosets)
    u = np.zeros((m, m), dtype=np.int64)
    for i in range(m):
        for j in range(m):
            u[i, j] = label[int(t[cosets[i][0], cosets[j][0]])]
    return u


# ----------------------------------------------------------------------------------------------
# The libraries of LOOPS, read with GAP.

GAP_DUMP = r"""
LoadPackage("loops");
OUT := OutputTextFile(OUTFILE, false); SetPrintFormattingStatus(OUT, false);
dump := function(name, f, n, m)
  AppendTo(OUT, name, " ", n, " ", m, " ", List(CayleyTable(f(n, m)), r -> List(r, x -> x - 1)), "\n");
end;
run := function(libname, name, f, maxorder)
  local lib, i, n, m;
  lib := LOOPS_LibraryByName(libname);
  for i in [1..Length(lib[1])] do
    n := lib[1][i];
    if n <= maxorder then for m in [1..lib[2][i]] do dump(name, f, n, m); od; fi;
  od;
end;
run("small", "small", SmallLoop, 6);
run("Steiner", "steiner", SteinerLoop, 16);
run("automorphic", "automorphic", AutomorphicLoop, 15);
run("code", "code", CodeLoop, 64);
run("Moufang", "moufang", MoufangLoop, 63);
lib := LOOPS_LibraryByName("code");
for i in [1..Length(lib[1])] do
  for m in [1..lib[2][i]] do AppendTo(OUT, "codeptr ", lib[1][i], " ", m, " ", lib[3][i][m], "\n"); od;
od;
CloseStream(OUT);
QUIT;
"""


def read_library(gap_root, workdir):
    path = os.path.join(workdir, "library.txt")
    script = os.path.join(workdir, "dump.g")
    with open(script, "w") as f:
        f.write(f'OUTFILE := "{path}";\n' + GAP_DUMP)
    subprocess.run(["gap", "-q", "-l", f";{gap_root}", script], stdin=subprocess.DEVNULL, check=True,
                   capture_output=True)
    lib = {}
    for line in open(path):
        name, n, m, rest = line.split(" ", 3)
        if name == "codeptr":
            lib.setdefault(name, {})[int(n), int(m)] = int(rest)
        else:
            lib.setdefault(name, []).append((int(n), int(m), np.array(json.loads(rest), dtype=np.int64)))
    return lib


def smallgroup_ids(tables, workdir):
    """SmallGroup identifiers of group tables, from GAP's IdGroup."""
    path = os.path.join(workdir, "groups.g")
    out = os.path.join(workdir, "groups.txt")
    with open(path, "w") as f:
        f.write(f'OUT := OutputTextFile("{out}", false); SetPrintFormattingStatus(OUT, false);\n')
        for t in tables:
            rows = [[int(v) + 1 for v in r] for r in t]
            f.write(f"AppendTo(OUT, IdGroup(GroupByMultiplicationTable({rows})), \"\\n\");\n")
        f.write("CloseStream(OUT);\nQUIT;\n")
    subprocess.run(["gap", "-q", path], stdin=subprocess.DEVNULL, check=True, capture_output=True)
    return [tuple(json.loads(line)) for line in open(out)]


# ----------------------------------------------------------------------------------------------
# Writing tables.


def write_table(path, header, rows):
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, filename="") as gz:
        text = io.TextIOWrapper(gz, encoding="utf-8", newline="")
        w = csv.writer(text, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow(["" if v is None else ("yes" if v is True else "no" if v is False else v) for v in r])
        text.flush()
        text.detach()
    with open(path, "wb") as f:
        f.write(buf.getvalue())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gap-root", required=True)
    ap.add_argument("--mckay", help="directory of McKay's files latin_mc2.txt to latin_mc7.txt")
    ap.add_argument("--out", required=True)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--state", help="JSON file to cache intermediate results")
    ap.add_argument("--quick", action="store_true", help="small search budgets, for testing")
    ap.add_argument("--check", action="store_true",
                    help="verify the stored decompositions in --out against the tensors of the rows")
    args = ap.parse_args()
    work = tempfile.mkdtemp(prefix="census-loops-")
    if args.check:
        sys.exit(check_dir(args, work))
    build_flip(work)
    rng = random.Random(20261224)
    state = json.load(open(args.state)) if args.state and os.path.exists(args.state) else {}

    def save():
        if args.state:
            json.dump(state, open(args.state, "w"))

    # 1. Main classes of order at most 7, complete by the mass formula.
    main_rows = []
    for n in range(1, 8):
        reps = [np.zeros((1, 1), dtype=np.int64)] if n == 1 else [
            np.array([int(ch) for ch in line.strip()], dtype=np.int64).reshape(n, n)
            for line in open(os.path.join(args.mckay, f"latin_mc{n}.txt")) if line.strip()]
        seen, total = {}, 0
        for t in reps:
            assert is_latin(t)
            code, par, size = main_class(t)
            assert code not in seen
            seen[code] = (par, size)
            total += size
        assert total == LATIN[n] and len(seen) == MAIN_CLASSES[n]
        for code, (par, size) in sorted(seen.items()):
            main_rows.append({"order": n, "code": code, "autoparatopisms": par, "squares": size})
    print("main classes", len(main_rows), flush=True)

    # 2. Bounds for every main class: the reduced square is a loop with identity 0.
    small = {2: {}, 3: {}}
    small_terms = {2: {}, 3: {}}
    jobs = []
    for r in main_rows:
        n = r["order"]
        t = np.array(r["code"], dtype=np.int64).reshape(n, n)
        r["table"] = t
        r["group"] = associative(t)
        for q in FIELDS:
            low = n
            split = False
            if r["group"]:
                split, tq = group_data(t, q)
                low = max(low, 2 * n - tq)
            if not split:
                low = max(low, n + 1) if n > 1 else low
            st = strassen(t, q, rng)
            r[("br_lower", q)] = max(n, n + (st + 1) // 2)
            low = max(low, n + (st + 1) // 2)
            r[("lower", q)] = low
            terms = dft_terms(t, q) if split else unital_terms(table_entries(t), n, 0, q)
            small_terms[q][r["code"]] = terms
            r[("upper", q)] = len(terms)
            if not split and n > 1:
                jobs.append((len(jobs), r, q, t))
    key = "main-flips-terms"
    if key not in state:
        with ProcessPoolExecutor(args.jobs) as ex:
            seeds, flips = (list(range(1, 3)), 200000) if args.quick else (list(range(1, 41)), 4000000)
            res = list(ex.map(flip_search, [(t, q, seeds, flips, 2000, FLIP) for _, r, q, t in jobs]))
        state[key] = [encode_terms(terms) if terms else None for _, terms in res]
        save()
    for (i, r, q, t), enc in zip(jobs, state[key]):
        if enc and len(enc) < r[("upper", q)]:
            r[("upper", q)] = len(enc)
            small_terms[q][r["code"]] = decode_terms(enc)
    for r in main_rows:
        for q in FIELDS:
            small[q][r["code"]] = (r[("lower", q)], r[("br_lower", q)], r[("upper", q)])
    # structural bounds of every loop of order at most 6, each an upper bound for its main class
    by_code = {r["code"]: r for r in main_rows}
    for n in range(4, 7):
        for t in latin_squares(n, reduced=True):
            if iso_canonical(t, fix=0)[0] != tuple(int(v) for v in t.ravel()):
                continue   # one loop per isomorphism class
            code, mp = main_class_map(t)
            for q in FIELDS:
                u, terms = Bounds(small_terms[q], q, FLIP).structural(t)
                r = by_code[code]
                if u < r[("upper", q)]:
                    r[("upper", q)] = u
                    small_terms[q][code] = to_class(terms, mp)
                    small[q][code] = (r[("lower", q)], r[("br_lower", q)], u)
    for r in main_rows:
        for q in FIELDS:
            assert r[("lower", q)] <= r[("upper", q)], r
            assert len(small_terms[q][r["code"]]) == r[("upper", q)]
            assert verify_entries(table_entries(r["table"]), r["order"], q, small_terms[q][r["code"]]), r["code"]
    print("main class bounds done", flush=True)

    # (the remaining censuses are assembled in build(), kept separate for clarity)
    build(args, work, main_rows, small, small_terms, rng, state, save)


def bounds_for(t, q, small, rng, upper):
    """Lower bound, border-rank lower bound, and upper bound for the tensor of a loop t; for order at
    most 7 these are the bounds of its main class."""
    n = len(t)
    if n <= 7:
        code, _, _ = main_class(t)
        return small[q][code]
    low = n + 1
    if associative(t):
        split, tq = group_data(t, q)
        if split:
            return n, n, n
        low = max(low, 2 * n - tq)
    st = strassen(t, q, rng)
    low = max(low, n + (st + 1) // 2)
    return low, max(n, n + (st + 1) // 2), upper


def encode_terms(terms):
    return [" ".join("".join(str(int(c)) for c in v) for v in term) for term in terms]


def decode_terms(encoded):
    return [tuple(tuple(int(ch) for ch in part) for part in line.split()) for line in encoded]


def write_decompositions(path, decompositions):
    """The decompositions of a census, {row key: [terms]}, each term three coefficient strings."""
    data = json.dumps({k: encode_terms(v) for k, v in decompositions.items()}, separators=(",", ":"))
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, filename="") as gz:
        gz.write(data.encode("utf-8"))
    with open(path, "wb") as f:
        f.write(buf.getvalue())


def build(args, work, main_rows, small, small_terms, rng, state, save):
    out = args.out
    main_by_code = {r["code"]: r for r in main_rows}
    fields = FIELDS

    def rank_columns(low, up, q):
        return [low if low == up else None, low, up]

    # Main classes.
    header = ["code", "order", "group_isotope", "autoparatopisms", "squares"]
    for q in fields:
        rows = []
        for r in main_rows:
            low, up = r[("lower", q)], r[("upper", q)]
            rows.append([code_text(r["code"]), r["order"], r["group"], r["autoparatopisms"], r["squares"]]
                        + rank_columns(low, up, q) + [r[("br_lower", q)]])
        write_table(os.path.join(out, f"census-main-classes-f{q}.csv.gz"),
                    header + ["tr", "tr_lower", "tr_upper", "br_lower"], rows)
        write_decompositions(os.path.join(out, f"decompositions-main-classes-f{q}.json.gz"),
                             {code_text(r["code"]): small_terms[q][r["code"]] for r in main_rows})

    # Loops of order at most 6.
    loops = []
    for n in range(1, 7):
        squares = latin_squares(n, reduced=True)
        assert len(squares) == REDUCED[n]
        classes = {}
        for t in squares:
            c, aut = iso_canonical(t, fix=0)
            classes.setdefault(c, aut)
        assert len(classes) == LOOPS[n]
        assert sum(math.factorial(n - 1) // a for a in classes.values()) == REDUCED[n]
        for c in sorted(classes):
            loops.append(np.array(c, dtype=np.int64).reshape(n, n))
    lib = read_library(args.gap_root, work)
    smallloops = {}
    for n, m, t in lib["small"]:
        assert is_latin(t) and identity_of(t) == 0 and not associative(t)
        smallloops[iso_canonical(t, fix=0)[0]] = f"SmallLoop({n},{m})"
    groups = [t for t in loops if associative(t)]
    ids = dict(zip([t.tobytes() for t in groups], smallgroup_ids(groups, work)))
    rows = []
    for t in loops:
        n = len(t)
        code = iso_canonical(t, fix=0)[0]
        name = f"SmallGroup({n},{ids[t.tobytes()][1]})" if associative(t) else smallloops[code]
        mc, _, _ = main_class(t)
        rows.append((name, n, code_text(code), associative(t), commutative(t), flexible(t),
                     inverse_property(t), automorphic(t), code_text(mc), t))
    assert len({r[0] for r in rows}) == 120 and sum(1 for r in rows if r[0].startswith("SmallLoop")) == 112
    for q in fields:
        out_rows, decs = [], {}
        for r in rows:
            low, br, up = bounds_for(r[-1], q, small, rng, None)
            out_rows.append(list(r[:-1]) + rank_columns(low, up, q) + [br])
            code, mp = main_class_map(r[-1])
            decs[r[0]] = from_class(small_terms[q][code], mp)
            assert len(decs[r[0]]) == up and verify_entries(table_entries(r[-1]), len(r[-1]), q, decs[r[0]])
        write_decompositions(os.path.join(out, f"decompositions-loops-f{q}.json.gz"), decs)
        write_table(os.path.join(out, f"census-loops-f{q}.csv.gz"),
                    ["loop", "order", "table", "associative", "commutative", "flexible", "inverse_property",
                     "automorphic", "main_class", "tr", "tr_lower", "tr_upper", "br_lower"], out_rows)
    print("loops done", flush=True)

    # Quasigroups of order at most 4.
    rows = []
    for n in range(1, 5):
        squares = latin_squares(n)
        assert len(squares) == LATIN[n]
        classes = {}
        for t in squares:
            c, aut = iso_canonical(t)
            classes.setdefault(c, aut)
        assert len(classes) == QUASIGROUPS[n]
        assert sum(math.factorial(n) // a for a in classes.values()) == LATIN[n]
        for c in sorted(classes):
            t = np.array(c, dtype=np.int64).reshape(n, n)
            mc, _, _ = main_class(t)
            rows.append((code_text(c), n, associative(t), commutative(t), identity_of(t) is not None,
                         bool((np.diag(t) == np.arange(n)).all()), code_text(mc), mc, t))
    for q in fields:
        out_rows, decs = [], {}
        for r in rows:
            m = main_by_code[r[-2]]
            low, up = m[("lower", q)], m[("upper", q)]
            out_rows.append(list(r[:-2]) + rank_columns(low, up, q) + [m[("br_lower", q)]])
            code, mp = main_class_map(r[-1])
            decs[r[0]] = from_class(small_terms[q][code], mp)
            assert len(decs[r[0]]) == up and verify_entries(table_entries(r[-1]), len(r[-1]), q, decs[r[0]])
        write_decompositions(os.path.join(out, f"decompositions-quasigroups-f{q}.json.gz"), decs)
        write_table(os.path.join(out, f"census-quasigroups-f{q}.csv.gz"),
                    ["code", "order", "associative", "commutative", "loop", "idempotent", "main_class",
                     "tr", "tr_lower", "tr_upper", "br_lower"], out_rows)
    print("quasigroups done", flush=True)

    # Library censuses.
    censuses = {
        "moufang": ("MoufangLoop", MOUFANG, lambda t: moufang(t) and not associative(t),
                    [("commutative", commutative), ("code_loop", code_loop),
                     ("center_order", lambda t: len(center(t)))]),
        "steiner": ("SteinerLoop", STEINER, steiner, [("associative", associative)]),
        "code": ("CodeLoop", CODE, lambda t: code_loop(t) and not associative(t),
                 [("commutative", commutative), ("center_order", lambda t: len(center(t)))]),
        "automorphic": ("AutomorphicLoop", AUTOMORPHIC, lambda t: automorphic(t) and not associative(t),
                        [("commutative", commutative), ("inverse_property", inverse_property),
                         ("moufang", moufang)]),
    }
    lib["automorphic"] = [e for e in lib["automorphic"] if e[0] in AUTOMORPHIC]
    for name, (label, counts, check, columns) in censuses.items():
        by_order = {}
        for n, m, t in lib[name]:
            assert is_latin(t) and identity_of(t) == 0, (name, n, m)
            assert check(t), (name, n, m)
            by_order.setdefault(n, []).append(t)
        assert {n: len(v) for n, v in by_order.items()} == counts, name
        for n, ts in by_order.items():
            assert pairwise_nonisomorphic(ts), (name, n)
    # code loops of order at most 32 against the Moufang loops that the library names
    moufang_tables = {(n, m): t for n, m, t in lib["moufang"]}
    for n, m, t in lib["code"]:
        k = lib["codeptr"][n, m]
        if n < 64:
            assert isomorphic(t, moufang_tables[n, k]), (n, m, k)
    print("library checks done", flush=True)

    tasks = []
    for name in censuses:
        for n, m, t in lib[name]:
            for q in fields:
                key = f"terms-{name}-{n}-{m}-{q}"
                if key not in state:
                    budget = ((list(range(1, 2)), 200000, 2000, FLIP) if args.quick else
                              (list(range(1, 9)), 4000000, 2000, FLIP)) if n <= 16 else None
                    tasks.append((key, t, q, small_terms[q], budget, FLIP))
    if tasks:
        with ProcessPoolExecutor(args.jobs) as ex:
            for key, terms in zip([k for k, *_ in tasks], ex.map(library_upper, [x[1:] for x in tasks])):
                state[key] = encode_terms(terms)
        save()
    for name, (label, counts, check, columns) in censuses.items():
        header = ["loop", "order"] + [c for c, _ in columns]
        if name == "code":
            header.append("moufang_loop")
        header += ["tr", "tr_lower", "tr_upper", "br_lower"]
        extra = []
        if name == "steiner":
            # the Steiner triple system on one point gives the cyclic group of order two
            c2 = np.array([[0, 1], [1, 0]], dtype=np.int64)
            extra = [(2, 1, c2)]
        for q in fields:
            out_rows, decs = [], {}
            for n, m, t in extra + lib[name]:
                vals = [f(t) for _, f in columns]
                if name == "code":
                    vals.append(f"MoufangLoop({n},{lib['codeptr'][n, m]})")
                key = f"terms-{name}-{n}-{m}-{q}"
                terms = decode_terms(state[key]) if key in state else Bounds(small_terms[q], q, FLIP).upper(t)[1]
                low, br, up = bounds_for(t, q, small, rng, len(terms))
                assert up == len(terms) and verify_entries(table_entries(t), n, q, terms), key
                ident = "SmallGroup(2,1)" if n == 2 else f"{label}({n},{m})"
                decs[ident] = terms
                out_rows.append([ident, n] + vals + rank_columns(low, up, q) + [br])
            write_table(os.path.join(out, f"census-{name}-f{q}.csv.gz"), header, out_rows)
            write_decompositions(os.path.join(out, f"decompositions-{name}-f{q}.json.gz"), decs)
        print(name, "done", flush=True)


def check_dir(args, work):
    """Check every stored decomposition: it has as many terms as the upper bound of its row, and its
    terms sum to the structure tensor of the row's table over the field of the table."""
    lib = read_library(args.gap_root, work)
    labels = {"moufang": "MoufangLoop", "steiner": "SteinerLoop", "code": "CodeLoop", "automorphic": "AutomorphicLoop"}
    library = {f"{labels[name]}({n},{m})": t for name in labels for n, m, t in lib[name]}
    library["SmallGroup(2,1)"] = np.array([[0, 1], [1, 0]], dtype=np.int64)
    failures, checked = 0, 0
    for name in ("main-classes", "loops", "quasigroups", "moufang", "steiner", "code", "automorphic"):
        for q in FIELDS:
            with gzip.open(os.path.join(args.out, f"census-{name}-f{q}.csv.gz"), "rt", encoding="utf-8") as h:
                rows = list(csv.DictReader(h))
            with gzip.open(os.path.join(args.out, f"decompositions-{name}-f{q}.json.gz"), "rt", encoding="utf-8") as h:
                decs = json.load(h)
            for r in rows:
                key = r["code"] if name in ("main-classes", "quasigroups") else r["loop"]
                n = int(r["order"])
                code = r.get("table") or (key if name in ("main-classes", "quasigroups") else None)
                t = (np.array([int(ch) for ch in code], dtype=np.int64).reshape(n, n) if code
                     else library[key])
                terms = decode_terms(decs[key])
                ok = len(terms) == int(r["tr_upper"]) and verify_entries(table_entries(t), n, q, terms)
                failures += not ok
                checked += 1
                if not ok:
                    print("failed:", name, q, key)
    print(f"{checked} decompositions checked, {failures} failures")
    return 1 if failures else 0


def library_upper(args):
    t, q, small_terms_q, budget, flip_path = args
    return Bounds(small_terms_q, q, flip_path).upper(t, budget)[1]


if __name__ == "__main__":
    main()
