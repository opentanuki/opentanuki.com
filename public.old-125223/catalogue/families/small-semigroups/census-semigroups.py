#!/usr/bin/env python3
"""Census tables of small magmas, semigroups, monoids, and inverse semigroups, with the tensor rank
of their algebras over the fields with two and three elements, exact or bounded.

The program writes, for each of four censuses, one gzip-compressed CSV table per field of scalars
(the fields with two and three elements):

  magmas             magmas of order at most 3 up to isomorphism (3341 rows)
  semigroups         semigroups of order at most 5 up to isomorphism and anti-isomorphism (1309 rows)
  monoids            monoids of order at most 6 up to isomorphism and anti-isomorphism (1565 rows)
  inverse            inverse semigroups of order at most 7 up to isomorphism (1195 rows)

Inputs. The magmas are enumerated here. The semigroups, monoids, and inverse semigroups are the
tables of Smallsemi 0.7.4 by Distler, Horn, James, Mitchell, Ragavan, and Wilson, read with GAP,
the computer algebra system for computational group theory:

    python3 census-semigroups.py --smallsemi-root ROOT [--gap gap] [--jobs 8] [--out DIR]

where ROOT is a GAP root directory containing pkg/smallsemi, and DIR (by default the families folder
of the database) receives the tables in the folders small-magmas, small-semigroups, small-monoids,
and small-inverse-semigroups. The program runs from any folder of the database, whose module
tools/census.py it uses to look up the algebras of dimension 2 and 3 in the censuses F000002 and
F000003.

Certificates. Next to each table the program writes decompositions-<census>-f<q>.json.gz, which
maps the key of every row to a decomposition of the tensor of its algebra with as many terms as the
row's tensor rank (magmas) or upper bound (the other censuses), each term three strings of digits,
the coefficients of a, b, and c in the basis of the elements. They are re-checked against the tables
without recomputing anything by

    python3 census-semigroups.py --check [--out DIR]

Checks. Every row is checked here: the axioms of its kind; the number of classes of each order
against the OEIS (A001329, A001423, A058133, A001428); the sum of the orbit sizes against the
numbers of labelled structures (n^(n^2) magmas, A023814 semigroups, A058153 monoids); the number of
self-dual semigroups against A029851; and the pairwise inequivalence of the rows by an invariant
under isomorphism and, for the three semigroup censuses, anti-isomorphism, which takes distinct
values on all rows.

Tensor of a table S of order n over F_p: T = sum over x, y of e_x (x) e_y (x) e_{xy}, the structure
tensor of the algebra F_p[S] with basis the elements of S. Anti-isomorphic semigroups have
algebras with equivalent tensors (the two input factors swap), so the bounds belong to the class.

Exact rank. The rank of T is the least r such that the span S of the slices of T along one factor
lies in the span of r matrices of rank one; with W = S + <M_1, ..., M_k>, k = r - dim S, for
rank-one M_i independent modulo S, the rank-one elements of W span W exactly when their projections
to S along <M_i> span S. This is tested by exhausting the rank-one M_i, one per coset of S up to
scalars, for r = dim S, dim S + 1, ..., after compressing T to its concise format; every r that
fails is a lower bound, and the first r that succeeds is the rank. For tables of order at most 3
this gives the rank in every row, and it agrees with the censuses F000002 and F000003.

Border rank of a tensor of format at most 3 x 3 x 3 over an algebraic closure of F_p. Lower bounds:
the flattening ranks and ceil(k / 2) for the largest rank k of a degree-one Koszul flattening, valid
in every characteristic. Values: the largest flattening rank when a mode has dimension at most two
(a regular 2 x 3 x 3 pencil diagonalizes over the closure); 3 when the Koszul ranks are at most 6,
for then some slice combination is invertible and the normalized slices commute, and commuting
pairs of 3 x 3 matrices are limits of simultaneously diagonalizable ones; 5 when a Koszul rank is 9
and the tensor rank is 5; and 4 when the largest Koszul rank is 7 or 8 only with a certificate, an
explicit border decomposition with four terms a(eps) (x) b(eps) (x) c(eps) whose sum is
eps T + O(eps^2), over F_p or F_{p^2}, found by searching the tensors that lie in the tangent space
at a rank-one point plus two rank-one tensors, or in the sum of the tangent spaces at two points.
Every magma row with border rank 4 below a tensor rank of at least 5 has such a certificate, stored
in border-decompositions-magmas-f<q>.json.gz; elsewhere the value 4 below a larger rank is reported
as the bounds 4 and min(rank, 5).

Lower bounds on the tensor rank over F_p, for larger tables:
  * the flattening ranks;
  * the substitution bound d + m - 1, with d the dimension of the slice space of a factor and m the
    least rank of a nonzero slice combination;
  * the degree-one Koszul flattenings of restrictions of a factor to three dimensions (Landsberg
    and Ottaviani), ceil(rank / 2), which also bound the border rank;
  * 2 dim A - t(A) for a unital algebra A (Alder and Strassen), with t(A) the number of maximal
    two-sided ideals, the number of simple factors of A / rad A, found from the radical (the x with
    (a + c)x nilpotent for all a in A and scalars c) and the central idempotents of the quotient;
  * the exhaustive tests above where they are small enough;
  * R(B x F_p) = R(B) + 1: for a one-dimensional block e with ee = e, a substitution that kills the
    rank-one term meeting e shows that a decomposition of B x F_p has at least one term more than
    one of B, so the bounds of the other blocks increase by one for each such block.
Upper bounds:
  * the sum, over one factor, of the ranks of the slices;
  * decompositions found by random walks in the flip graph of Kauers and Moosbauer, in the given
    basis and in random bases, each checked against the tensor;
  * the sum of the bounds of the blocks of A, its decomposition by primitive central idempotents
    (and the part these leave when A is not unital).
"""
import argparse
import csv
import gzip
import itertools
import json
import math
import os
import random
import subprocess
import sys
import tempfile
from collections import Counter
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np

DATABASE = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------- linear algebra over F_2 and F_3

def rank_fp(m, p):
    """Rank of an integer matrix over F_p."""
    a = np.array(m, dtype=np.int64) % p
    if a.size == 0:
        return 0
    rows, cols = a.shape
    r = 0
    for c in range(cols):
        piv = None
        for i in range(r, rows):
            if a[i, c]:
                piv = i
                break
        if piv is None:
            continue
        a[[r, piv]] = a[[piv, r]]
        inv = 1 if a[r, c] == 1 else 2  # p in {2, 3}: inverse of 2 mod 3 is 2
        a[r] = (a[r] * inv) % p
        nz = np.nonzero(a[:, c])[0]
        for i in nz:
            if i != r:
                a[i] = (a[i] - a[i, c] * a[r]) % p
        r += 1
        if r == rows:
            break
    return r


def rref_fp(m, p):
    """Reduced row echelon form and pivot columns over F_p."""
    a = np.array(m, dtype=np.int64) % p
    rows, cols = a.shape
    r, pivots = 0, []
    for c in range(cols):
        piv = None
        for i in range(r, rows):
            if a[i, c]:
                piv = i
                break
        if piv is None:
            continue
        a[[r, piv]] = a[[piv, r]]
        inv = 1 if a[r, c] == 1 else 2
        a[r] = (a[r] * inv) % p
        for i in range(rows):
            if i != r and a[i, c]:
                a[i] = (a[i] - a[i, c] * a[r]) % p
        pivots.append(c)
        r += 1
        if r == rows:
            break
    return a[:r], pivots


def nullspace_fp(m, p):
    """Basis (rows) of {x : m x = 0} over F_p."""
    m = np.array(m, dtype=np.int64) % p
    cols = m.shape[1]
    red, piv = rref_fp(m, p)
    free = [c for c in range(cols) if c not in piv]
    basis = []
    for f in free:
        v = np.zeros(cols, dtype=np.int64)
        v[f] = 1
        for i, c in enumerate(piv):
            v[c] = (-red[i, f]) % p
        basis.append(v)
    return np.array(basis, dtype=np.int64).reshape(len(basis), cols)


def row_space_fp(m, p):
    red, _ = rref_fp(m, p)
    return red


def all_vectors(d, p):
    """All vectors of F_p^d as rows, in lexicographic order with the last coordinate fastest."""
    if d == 0:
        return np.zeros((1, 0), dtype=np.int64)
    return np.array(list(itertools.product(range(p), repeat=d)), dtype=np.int64).reshape(-1, d)


def projective_points(d, p):
    """One representative (first nonzero coordinate 1) of every line of F_p^d."""
    vs = all_vectors(d, p)
    keep = []
    for v in vs:
        nz = np.nonzero(v)[0]
        if len(nz) and v[nz[0]] == 1:
            keep.append(v)
    return np.array(keep, dtype=np.int64).reshape(-1, d)


def batch_rank(mats, p):
    """Ranks over F_p of a batch of matrices, shape (N, r, c)."""
    a = np.array(mats, dtype=np.int64) % p
    N, rows, cols = a.shape
    rk = np.zeros(N, dtype=np.int64)
    active_row = np.zeros(N, dtype=np.int64)
    idx = np.arange(N)
    for c in range(cols):
        # find pivot row >= active_row with a nonzero in column c
        col = a[:, :, c]
        mask = (col != 0) & (np.arange(rows)[None, :] >= active_row[:, None])
        has = mask.any(axis=1)
        piv = np.argmax(mask, axis=1)
        sel = idx[has & (active_row < rows)]
        if len(sel) == 0:
            continue
        pr = piv[sel]
        ar = active_row[sel]
        # swap rows pr and ar
        tmp = a[sel, pr].copy()
        a[sel, pr] = a[sel, ar]
        a[sel, ar] = tmp
        # normalize pivot row
        pv = a[sel, ar, c]
        inv = np.where(pv == 1, 1, 2) if p == 3 else np.ones_like(pv)
        a[sel, ar] = (a[sel, ar] * inv[:, None]) % p
        # eliminate below
        factors = a[sel, :, c].copy()
        factors[np.arange(len(sel)), ar] = 0
        a[sel] = (a[sel] - factors[:, :, None] * a[sel, ar][:, None, :]) % p
        active_row[sel] += 1
        rk[sel] += 1
    return rk


class VecOps:
    def __init__(self, p, n):
        self.p, self.n = p, n
        self.low = (1 << n) - 1

    def add(self, u, v):
        if self.p == 2:
            return u ^ v
        n, low = self.n, self.low
        ap, an, bp, bn = u & low, u >> n, v & low, v >> n
        az, bz = ~(ap | an), ~(bp | bn)
        rp = (ap & bz) | (bp & az) | (an & bn)
        rn = (an & bz) | (bn & az) | (ap & bp)
        return (rp & low) | ((rn & low) << n)

    def neg(self, v):
        if self.p == 2:
            return v
        n, low = self.n, self.low
        return (v >> n) | ((v & low) << n)

    def scale(self, s, v):
        return v if s == 1 else self.neg(v)

    def normalize(self, v):
        """(s, w) with v = s w and w normalized; v must be nonzero."""
        if self.p == 2:
            return 1, v
        n, low = self.n, self.low
        sup = (v & low) | (v >> n)
        lowbit = sup & -sup
        if v & lowbit:
            return 1, v
        return 2, self.neg(v)

    def to_list(self, v):
        if self.p == 2:
            return [(v >> i) & 1 for i in range(self.n)]
        return [((v >> i) & 1) + 2 * ((v >> (self.n + i)) & 1) for i in range(self.n)]

    def from_list(self, xs):
        v = 0
        for i, x in enumerate(xs):
            x %= self.p
            if x == 1:
                v |= 1 << i
            elif x == 2:
                v |= 1 << (self.n + i)
        return v


class Decomposition:
    """A list of terms with indexes by single factors and by pairs of factors."""

    def __init__(self, ops, terms):
        self.ops = ops
        self.terms = []
        self.single = [dict(), dict(), dict()]
        self.pair = [dict(), dict(), dict()]  # pair m: modes other than m
        for t in terms:
            self.insert(t)

    def _keys(self, t):
        s, a, b, c = t
        f = (a, b, c)
        return f, ((b, c), (a, c), (a, b))

    def _index(self, idx, t, add):
        f, pr = self._keys(t)
        for m in range(3):
            for d, key in ((self.single[m], f[m]), (self.pair[m], pr[m])):
                bucket = d.get(key)
                if add:
                    if bucket is None:
                        d[key] = {idx}
                    else:
                        bucket.add(idx)
                else:
                    bucket.discard(idx)
                    if not bucket:
                        del d[key]

    def insert(self, t):
        """Add a term, merging with a term that shares two factors."""
        s, a, b, c = t
        f = (a, b, c)
        pr = ((b, c), (a, c), (a, b))
        for m in range(3):
            bucket = self.pair[m].get(pr[m])
            if bucket:
                k = next(iter(bucket))
                old = self.terms[k]
                self.remove(k)
                # merge along mode m
                ops = self.ops
                u = ops.add(ops.scale(old[0], (old[1], old[2], old[3])[m]), ops.scale(s, f[m]))
                if u == 0:
                    return
                su, un = ops.normalize(u)
                g = list(f)
                g[m] = un
                self.insert((su, g[0], g[1], g[2]))
                return
        idx = len(self.terms)
        self.terms.append(t)
        self._index(idx, t, True)

    def remove(self, k):
        last = len(self.terms) - 1
        self._index(k, self.terms[k], False)
        if k != last:
            t = self.terms[last]
            self._index(last, t, False)
            self.terms[k] = t
            self._index(k, t, True)
        self.terms.pop()

    def __len__(self):
        return len(self.terms)


def flip_once(dec, rng):
    """Try one random flip; return True if performed."""
    terms = dec.terms
    nt = len(terms)
    if nt < 2:
        return False
    ops = dec.ops
    p = ops.p
    for _ in range(8):
        i = rng.randrange(nt)
        m = rng.randrange(3)
        ti = terms[i]
        u = ti[1 + m]
        bucket = dec.single[m].get(u)
        if bucket is None or len(bucket) < 2:
            continue
        j = rng.choice(tuple(bucket))
        if j == i:
            continue
        tj = terms[j]
        o1, o2 = [x for x in range(3) if x != m]
        if rng.random() < 0.5:
            o1, o2 = o2, o1
        mu = 1 if p == 2 else rng.choice((1, 2))
        # s_i u x_i y_i + s_j u x_j y_j = u (X_i + mu X_j) y_i + u X_j (y_j - mu y_i),
        # with X_i = s_i x_i along mode o1 and y along mode o2.
        Xi = ops.scale(ti[0], ti[1 + o1])
        Xj = ops.scale(tj[0], tj[1 + o1])
        yi, yj = ti[1 + o2], tj[1 + o2]
        newX = ops.add(Xi, ops.scale(mu, Xj))
        newY = ops.add(yj, ops.neg(ops.scale(mu, yi)))
        # remove both, insert updated ones (insert merges)
        hi, lo = max(i, j), min(i, j)
        dec.remove(hi)
        dec.remove(lo)
        if newX:
            s, w = ops.normalize(newX)
            f = [None, None, None]
            f[m], f[o1], f[o2] = u, w, yi
            dec.insert((s, f[0], f[1], f[2]))
        # term j: u (x) X_j (x) newY with X_j = s_j x_j
        if newY:
            s, w = ops.normalize(newY)
            f = [None, None, None]
            f[m], f[o1], f[o2] = u, tj[1 + o1], w
            dec.insert(((s * tj[0]) % p if p == 3 else 1, f[0], f[1], f[2]))
        return True
    return False


def plus_once(dec, rng):
    """a b c + a' b' c' -> (a - a') b c + a' b c + a' b' c' along a random mode."""
    terms = dec.terms
    nt = len(terms)
    if nt < 2:
        return
    ops = dec.ops
    p = ops.p
    for _ in range(20):
        i, j = rng.sample(range(nt), 2)
        ti, tj = terms[i], terms[j]
        if any(ti[1 + m] == tj[1 + m] for m in range(3)):
            continue
        m = rng.randrange(3)
        # write term i with its scalar on mode m: s_i a_i = A_i; term j likewise.
        Ai = ops.scale(ti[0], ti[1 + m])
        Aj = ops.scale(tj[0], tj[1 + m])
        diff = ops.add(Ai, ops.neg(Aj))
        others_i = [ti[1 + x] for x in range(3) if x != m]
        hi, lo = max(i, j), min(i, j)
        dec.remove(hi)
        dec.remove(lo)
        out = []
        if diff:
            s, w = ops.normalize(diff)
            out.append((s, w, others_i))
        s, w = ops.normalize(Aj)
        out.append((s, w, others_i))
        out.append((tj[0], tj[1 + m], [tj[1 + x] for x in range(3) if x != m]))
        for s, w, oth in out:
            f = [None, None, None]
            f[m] = w
            o = [x for x in range(3) if x != m]
            f[o[0]], f[o[1]] = oth
            dec.insert((s, f[0], f[1], f[2]))
        return


def flip_search(ops, terms, budget=200000, plateau=20000, rng=None, target=0):
    """Random walk in the flip graph from terms; returns the shortest decomposition found."""
    rng = rng or random.Random(1)
    dec = Decomposition(ops, terms)
    best = list(dec.terms)
    since = 0
    for step in range(budget):
        if len(dec) <= target:
            break
        flip_once(dec, rng)
        since += 1
        if len(dec) < len(best):
            best = list(dec.terms)
            since = 0
        elif since > plateau:
            if len(dec) <= len(best) + 1 and rng.random() < 0.7:
                plus_once(dec, rng)
            else:
                dec = Decomposition(ops, best)
            since = 0
    return best


def tensor_of_terms(ops, terms, n1, n2, n3):
    p = ops.p
    T = [[[0] * n3 for _ in range(n2)] for _ in range(n1)]
    for s, a, b, c in terms:
        A, B, C = ops.to_list(a), ops.to_list(b), ops.to_list(c)
        for i in range(n1):
            if A[i]:
                for j in range(n2):
                    if B[j]:
                        x = s * A[i] * B[j]
                        for k in range(n3):
                            if C[k]:
                                T[i][j][k] = (T[i][j][k] + x * C[k]) % p
    return T


def terms_of_tensor(ops, T):
    """The trivial decomposition: one term per nonzero entry, grouped by output slices of mode 3."""
    n1, n2, n3 = len(T), len(T[0]), len(T[0][0])
    terms = []
    for i in range(n1):
        for j in range(n2):
            col = [T[i][j][k] for k in range(n3)]
            if any(col):
                v = ops.from_list(col)
                s, w = ops.normalize(v)
                terms.append((s, 1 << i, 1 << j, w))
    return terms


def magma_tensor(table):
    n = len(table)
    T = np.zeros((n, n, n), dtype=np.int64)
    for i in range(n):
        for j in range(n):
            T[i, j, table[i][j]] = 1
    return T


def mode_slices(T, mode):
    """The slices of T along a mode, as matrices of the other two modes in their order."""
    return np.moveaxis(T, mode, 0)


def flattening_ranks(T, p):
    return [rank_fp(mode_slices(T, m).reshape(T.shape[m], -1), p) for m in range(3)]


# ---------------------------------------------------------------- exact rank of small tensors

_rank_one_cache = {}


def rank_one_matrices(n1, n2, p):
    key = (n1, n2, p)
    if key not in _rank_one_cache:
        us = projective_points(n1, p)
        vs = all_vectors(n2, p)[1:]
        mats = []
        for u in us:
            for v in vs:
                mats.append(np.outer(u, v).reshape(-1) % p)
        # dedupe projectively: u normalized, v any nonzero gives each matrix up to scalar p-1 times
        uniq = {}
        for m in mats:
            nz = np.nonzero(m)[0][0]
            mm = m if m[nz] == 1 else (2 * m) % p
            uniq[mm.tobytes()] = mm
        _rank_one_cache[key] = np.array(list(uniq.values()), dtype=np.int64)
    return _rank_one_cache[key]


def _functionals(r, p):
    return projective_points(r, p)


def _spans_test(S, extras_list, p, n1, n2):
    """For each candidate set of extra rank-one matrices, test whether W = S + span(extras) is
    spanned by its rank-one elements, so that S lies in the span of dim W rank-one matrices; return
    the first set that passes, or None."""
    d = S.shape[0]
    k = extras_list.shape[1] if len(extras_list) else 0
    r = d + k
    coords = all_vectors(r, p)  # (p^r, r)
    phis = _functionals(r, p)  # (F, r)
    nonzero_phi = ((coords @ phis.T) % p != 0).astype(np.float32)  # (p^r, F)
    chunk = max(1, 2000000 // max(1, coords.shape[0] * n1 * n2))
    for start in range(0, len(extras_list), chunk):
        ex = extras_list[start:start + chunk]  # (c, k, n1*n2)
        c = ex.shape[0]
        basis = np.concatenate([np.broadcast_to(S, (c, d, S.shape[1])), ex], axis=1)  # (c, r, n1n2)
        elems = np.einsum('er,crm->cem', coords, basis) % p  # (c, p^r, n1n2)
        rk = batch_rank(elems.reshape(-1, n1, n2), p).reshape(c, -1)
        mask = (rk == 1).astype(np.float32)  # rank-one elements
        cover = mask @ nonzero_phi  # (c, F)
        ok = (cover > 0).all(axis=1)
        if ok.any():
            return ex[int(np.argmax(ok))]
    return None


# ---------------------------------------------------------------- certificates

YES, NO, BIG = 'yes', 'no', 'big'


def inverse_fp(G, p):
    """The inverse of an invertible square matrix over F_p."""
    n = G.shape[0]
    aug = np.concatenate([np.array(G, dtype=np.int64) % p, np.eye(n, dtype=np.int64)], axis=1)
    red, piv = rref_fp(aug, p)
    assert list(piv[:n]) == list(range(n)), "matrix not invertible"
    return red[:, n:] % p


def tensor_of(terms, shape, p):
    S = np.zeros(shape, dtype=np.int64)
    for a, b, c in terms:
        S += np.einsum('i,j,k->ijk', a, b, c)
    return S % p


def check_terms(T, terms, p):
    """Whether the rank-one terms (a, b, c) sum to the tensor T over F_p."""
    T = np.array(T, dtype=np.int64) % p
    return bool((tensor_of(terms, T.shape, p) == T).all())


def compression(T, p):
    """The concise tensor C of T and bases Q (rows) of the spans of the fibres of T, with
    T = sum over a, b, c of C[a, b, c] Q[0][a] (x) Q[1][b] (x) Q[2][c]."""
    T = np.array(T, dtype=np.int64) % p
    Q, out = [], T
    for m in range(3):
        sl = np.moveaxis(T, m, 0)
        red, piv = rref_fp(sl.reshape(sl.shape[0], -1).T, p)
        Q.append(red)
        out = np.moveaxis(np.moveaxis(out, m, -1)[..., piv], -1, m)
    return out % p, Q


def compress(T, p):
    """The concise tensor: T in bases of the images of its three flattenings."""
    return compression(T, p)[0]


def decompress(terms, Q, p):
    return [((Q[0].T @ a) % p, (Q[1].T @ b) % p, (Q[2].T @ c) % p) for a, b, c in terms]


def unframe(terms, m):
    """Terms given with the factor of mode m first and the other two in order, put in mode order."""
    others = [x for x in range(3) if x != m]
    out = []
    for f in terms:
        g = [None, None, None]
        g[m], g[others[0]], g[others[1]] = f
        out.append(tuple(g))
    return out


def best_mode(C):
    """The mode with the largest dimension and, among those, the smallest slices."""
    return min(range(3), key=lambda m: (-C.shape[m], np.prod([C.shape[x] for x in range(3) if x != m])))


def rank_one_factors(M, p):
    """u, v with M = u v^T for a matrix of rank one."""
    a0 = next(a for a in range(M.shape[0]) if M[a].any())
    v = M[a0] % p
    b0 = next(b for b in range(len(v)) if v[b])
    inv = 1 if v[b0] == 1 else 2
    u = (M[:, b0] * inv) % p
    assert ((np.outer(u, v) - M) % p == 0).all()
    return u, v


def witness_terms(sl, extras, p):
    """A decomposition of the tensor with slices sl (d x na x nb) from rank-one matrices extras such
    that the span W of the slices and the extras is spanned by its rank-one elements: a basis of W of
    rank-one matrices M_j = u_j v_j^T, and each slice written in it."""
    d, na, nb = sl.shape
    gens = [s.reshape(-1) for s in sl] + [np.array(e).reshape(-1) for e in extras]
    G = row_space_fp(np.array(gens, dtype=np.int64), p)
    w = G.shape[0]
    elems = (all_vectors(w, p)[1:] @ G) % p
    ones = elems[batch_rank(elems.reshape(-1, na, nb), p) == 1]
    chosen = []
    for e in ones:
        if rank_fp(np.array(chosen + [e], dtype=np.int64), p) > len(chosen):
            chosen.append(e)
            if len(chosen) == w:
                break
    assert len(chosen) == w, "witness does not span"
    Mmat = np.array(chosen, dtype=np.int64).T
    red, piv = rref_fp(np.concatenate([Mmat, sl.reshape(d, -1).T], axis=1), p)
    assert list(piv[:w]) == list(range(w)) and all(c < w for c in piv)
    X = red[:w, w:] % p
    terms = []
    for j in range(w):
        if X[j].any():
            u, v = rank_one_factors(chosen[j].reshape(na, nb), p)
            terms.append((X[j].copy(), u, v))
    return terms


def slice_terms(T, p):
    """The decomposition from rank factorizations of the slices of the mode where their ranks sum
    to the least value."""
    T = np.array(T, dtype=np.int64) % p
    m = min(range(3), key=lambda m: sum(rank_fp(s, p) for s in mode_slices(T, m)))
    terms = []
    for x, M in enumerate(mode_slices(T, m)):
        red, piv = rref_fp(M, p)
        e = np.zeros(T.shape[m], dtype=np.int64)
        e[x] = 1
        for t in range(red.shape[0]):
            terms.append((e, M[:, piv[t]] % p, red[t] % p))
    return unframe(terms, m)


def small_decomposition(T, p, max_extra=3):
    """A decomposition of least length of a small tensor, by the slice criterion on its concise
    format: the rank is the least dimension of a space spanned by rank-one matrices that contains the
    slice space of one mode. Returns None if more than max_extra extra matrices are needed."""
    T = np.array(T, dtype=np.int64) % p
    if not T.any():
        return []
    C, Q = compression(T, p)
    m = best_mode(C)
    sl = mode_slices(C, m)
    d, n1, n2 = sl.shape
    S = row_space_fp(sl.reshape(d, -1), p)
    R1 = rank_one_matrices(n1, n2, p)
    for k in range(0, max_extra + 1):
        if k == 0:
            extras = np.zeros((1, 0, n1 * n2), dtype=np.int64)
        else:
            combos = np.array(list(itertools.combinations(range(len(R1)), k)), dtype=np.int64)
            extras = R1[combos]
        found = _spans_test(S, extras, p, n1, n2)
        if found is not None:
            terms = decompress(unframe(witness_terms(sl, list(found.reshape(k, n1, n2)), p), m), Q, p)
            assert check_terms(T, terms, p) and len(terms) == d + k
            return terms
    return None


def exact_rank_small(T, p, max_extra=3):
    """Exact tensor rank over F_p of a small tensor (see small_decomposition)."""
    terms = small_decomposition(T, p, max_extra)
    return None if terms is None else len(terms)


def rank_le(T, p, r, limit_table, limit_bp):
    """Whether the rank of T over F_p is at most r: (YES, terms) with a decomposition of at most r
    terms, (NO, None), or (BIG, None) when the exhaustive test is too large."""
    T = np.array(T, dtype=np.int64) % p
    if not T.any():
        return YES, []
    C, Q = compression(T, p)
    m = best_mode(C)
    sl = mode_slices(C, m)
    if r < sl.shape[0]:
        return NO, None
    status, extras = (rank_le_f2 if p == 2 else rank_le_f3)(sl, r, limit_table)
    if status == BIG:
        status, extras = rank_le_bp(sl, p, r, limit_bp)
    if status != YES:
        return status, None
    terms = decompress(unframe(witness_terms(sl, extras, p), m), Q, p)
    assert check_terms(T, terms, p) and len(terms) <= r
    return YES, terms


# ---------------------------------------------------------------- border rank of 3x3x3 and smaller

def koszul_rank_3(T, p, mode):
    """Rank of the degree-one Koszul flattening of a tensor with three slices along mode."""
    sl = mode_slices(T, mode)  # (3, n2, n3)
    a, n2, n3 = sl.shape
    assert a == 3
    # map A (x) B* -> Lambda^2 A (x) C ; basis of Lambda^2 A: (0,1),(0,2),(1,2)
    pairs = {(0, 1): 0, (0, 2): 1, (1, 2): 2}
    M = np.zeros((3 * n3, 3 * n2), dtype=np.int64)
    for x in range(3):          # input a_x (x) b_j*
        for j in range(n2):
            col = x * n2 + j
            for i in range(3):  # slice i: T_i = sum_jk T[i,j,k] b_j* ... term a_x ^ a_i
                if i == x:
                    continue
                sign = 1 if x < i else -1
                w = pairs[(min(x, i), max(x, i))]
                for k in range(n3):
                    if sl[i, j, k]:
                        M[w * n3 + k, col] += sign * sl[i, j, k]
    return rank_fp(M % p, p)


def has_invertible_slice(T, p, mode):
    sl = mode_slices(T, mode)
    for coeffs in all_vectors(sl.shape[0], p)[1:]:
        m = np.tensordot(coeffs, sl, axes=1) % p
        if m.shape[0] == m.shape[1] and rank_fp(m, p) == m.shape[0]:
            return True
    return False


def border_rank_small(T, p, rank):
    """Geometric border rank (over an algebraic closure of F_p) of a tensor of format at most
    3 x 3 x 3, by the method of the three-dimensional census."""
    T = np.array(T, dtype=np.int64) % p
    fl = flattening_ranks(T, p)
    if max(fl) == 0:
        return 0
    if min(fl) < 3 or T.shape != (3, 3, 3):
        # compressed format has a mode of dimension at most two
        return max(fl)
    kz = max(koszul_rank_3(T, p, m) for m in range(3))
    if kz <= 6:
        if rank == 3:
            return 3
        assert any(has_invertible_slice(T, p, m) for m in range(3)), "no invertible slice over F_p"
        return 3
    return (kz + 1) // 2


# ---------------------------------------------------------------- algebra structure

class Algebra:
    def __init__(self, T, p):
        self.T = np.array(T, dtype=np.int64) % p
        self.p = p
        self.n = self.T.shape[0]
        self._elems = None

    def mul(self, x, y):
        return np.einsum('i,j,ijk->k', x, y, self.T) % self.p

    def left(self, x):
        """Matrix of y -> x y acting on column vectors."""
        return (np.einsum('i,ijk->kj', x, self.T)) % self.p

    def right(self, x):
        return (np.einsum('j,ijk->ki', x, self.T)) % self.p

    def unit(self):
        n, p, T = self.n, self.p, self.T
        # sum_i u_i T[i,j,k] = delta_jk and sum_i u_i T[j,i,k] = delta_jk
        rows, rhs = [], []
        for j in range(n):
            for k in range(n):
                rows.append(T[:, j, k]); rhs.append(1 if j == k else 0)
                rows.append(T[j, :, k]); rhs.append(1 if j == k else 0)
        A = np.array(rows, dtype=np.int64)
        b = np.array(rhs, dtype=np.int64)
        aug = np.concatenate([A, b[:, None]], axis=1)
        red, piv = rref_fp(aug, p)
        if n in piv:
            return None
        u = np.zeros(n, dtype=np.int64)
        for i, c in enumerate(piv):
            u[c] = red[i, n]
        assert all((self.mul(u, e) == e).all() and (self.mul(e, u) == e).all() for e in np.eye(n, dtype=np.int64))
        return u

    def elements(self):
        if self._elems is None:
            self._elems = all_vectors(self.n, self.p)
        return self._elems

    def center(self):
        n, p, T = self.n, self.p, self.T
        rows = []
        for j in range(n):
            for k in range(n):
                rows.append((T[:, j, k] - T[j, :, k]) % p)
        return nullspace_fp(np.array(rows), p)

    def central_idempotents(self):
        Z = self.center()
        c = Z.shape[0]
        out = []
        for coeffs in all_vectors(c, self.p)[1:]:
            z = (coeffs @ Z) % self.p
            if (self.mul(z, z) == z).all():
                out.append(z)
        return out

    def primitive_central_idempotents(self):
        ids = self.central_idempotents()
        prim = []
        for e in ids:
            minimal = True
            for f in ids:
                if (f == e).all():
                    continue
                if (self.mul(f, e) == f).all():
                    minimal = False
                    break
            if minimal:
                prim.append(e)
        return prim

    def blocks(self):
        """Pairs (basis, projection) of the blocks e A for the primitive central idempotents e, and
        of the part {x - sum e x} that they leave, which is nonzero only when the sum is not an
        identity; the projection is the matrix of x -> e x on column vectors."""
        n, p = self.n, self.p
        prim = self.primitive_central_idempotents()
        blocks = []
        total = np.zeros((n, n), dtype=np.int64)
        for e in prim:
            L = self.left(e)
            total = (total + L) % p
            blocks.append((row_space_fp(L.T, p), L))
        rest = (np.eye(n, dtype=np.int64) - total) % p
        Bc = row_space_fp(rest.T, p)
        if Bc.shape[0]:
            blocks.append((Bc, rest))
        assert sum(b.shape[0] for b, _ in blocks) == n
        return blocks

    def restrict(self, B):
        """Structure tensor of the subalgebra (or ideal) with basis the rows of B, assumed closed."""
        p = self.p
        red, piv = rref_fp(B, p)
        d = red.shape[0]
        T2 = np.zeros((d, d, d), dtype=np.int64)
        for i in range(d):
            for j in range(d):
                prod = self.mul(red[i], red[j])
                coords = prod[piv]
                assert ((coords @ red) % p == prod).all(), "block not closed"
                T2[i, j] = coords
        return T2, red

    def nilpotent_mask(self, elems):
        """For each element (row), whether it is nilpotent, using the unitization."""
        n, p = self.n, self.p
        # left multiplication on the unitization A + k: (a)(b + mu) = ab + mu a
        Ls = np.einsum('ei,ijk->ekj', elems, self.T) % p  # (N, n, n)
        N = elems.shape[0]
        M = np.zeros((N, n + 1, n + 1), dtype=np.int64)
        M[:, :n, :n] = Ls
        M[:, :n, n] = elems
        P = M.copy()
        steps = int(math.ceil(math.log2(n + 1))) + 1
        for _ in range(steps):
            P = np.einsum('eab,ebc->eac', P, P) % p
        return ~P.reshape(N, -1).any(axis=1)

    def radical(self):
        """Basis of the Jacobson radical: x with (a + mu) x nilpotent for all a, mu (unitization)."""
        n, p = self.n, self.p
        E = self.elements()
        N = E.shape[0]
        powers = p ** np.arange(n, dtype=np.int64)
        nil = self.nilpotent_mask(E)
        nil_code = np.zeros(p ** n, dtype=bool)
        nil_code[E @ powers] = nil
        # products a x for all a, x: (N, N, n)
        AT = np.einsum('ai,ijk->ajk', E, self.T) % p  # (N, n, n): row a, j, k
        J = []
        for xi in range(N):
            x = E[xi]
            if not nil[xi]:
                continue
            prods = np.einsum('ajk,j->ak', AT, x) % p  # (N, n)
            ok = True
            for mu in range(p):
                vals = (prods + mu * x) % p
                if not nil_code[vals @ powers].all():
                    ok = False
                    break
            if ok:
                J.append(x)
        J = np.array(J, dtype=np.int64).reshape(-1, n)
        basis = row_space_fp(J, p) if len(J) else np.zeros((0, n), dtype=np.int64)
        assert p ** basis.shape[0] == len(J), "radical is not a subspace"
        return basis

    def maximal_ideal_count(self, J):
        """t(A) for a unital algebra: the number of simple factors of A/J, from the number 2^t of
        central idempotents of A/J."""
        n, p = self.n, self.p
        d = J.shape[0]
        if d == 0:
            Q = self.T
        else:
            redJ, pivJ = rref_fp(J, p)
            comp = [c for c in range(n) if c not in pivJ]
            # quotient coordinates: reduce a vector modulo J, then read the non-pivot coordinates
            def reduce(v):
                v = v.copy() % p
                for i, c in enumerate(pivJ):
                    if v[c]:
                        v = (v - v[c] * redJ[i]) % p
                return v
            q = len(comp)
            Q = np.zeros((q, q, q), dtype=np.int64)
            for a, ca in enumerate(comp):
                for b, cb in enumerate(comp):
                    ea = np.zeros(n, dtype=np.int64); ea[ca] = 1
                    eb = np.zeros(n, dtype=np.int64); eb[cb] = 1
                    prod = reduce(self.mul(ea, eb))
                    Q[a, b] = prod[comp]
        quotient = Algebra(Q, p)
        k = len(quotient.central_idempotents()) + 1  # including zero
        t = int(round(math.log2(k)))
        assert 2 ** t == k
        return t


# ---------------------------------------------------------------- lower bounds

def substitution_bound(T, p):
    """max over modes of d + m - 1, d the dimension of the slice space and m the least rank of a
    nonzero slice combination."""
    best = 0
    for mode in range(3):
        sl = mode_slices(T, mode)
        S = row_space_fp(sl.reshape(sl.shape[0], -1), p)
        d = S.shape[0]
        if d == 0:
            continue
        coeffs = all_vectors(d, p)[1:]
        mats = ((coeffs @ S) % p).reshape(-1, sl.shape[1], sl.shape[2])
        m = int(batch_rank(mats, p).min())
        best = max(best, d + m - 1)
    return best


def koszul_bound(T, p, samples=60, rng=None):
    """Border rank lower bound ceil(rank / 2) from degree-one Koszul flattenings of restrictions
    of one mode to three dimensions, over coordinate and random projections."""
    rng = rng or np.random.default_rng(0)
    best = 0
    n = T.shape
    for mode in range(3):
        sl = mode_slices(T, mode)
        a = sl.shape[0]
        if a < 3:
            continue
        projs = [np.eye(a, dtype=np.int64)[list(c)] for c in itertools.combinations(range(a), 3)]
        for _ in range(samples):
            projs.append(rng.integers(0, p, size=(3, a)))
        for P in projs:
            if rank_fp(P, p) < 3:
                continue
            R = np.tensordot(P, sl, axes=1) % p  # (3, n2, n3)
            kz = koszul_rank_3(R, p, 0)
            best = max(best, (kz + 1) // 2)
    return best


# ---------------------------------------------------------------- upper bounds

@lru_cache(maxsize=None)
def _f2_tables(na, nb):
    """Rank-one indicator for all na x nb matrices over F_2, as codes with bit a*nb + b."""
    size = 1 << (na * nb)
    rank_one = np.zeros(size, dtype=bool)
    for u in range(1, 1 << na):
        for v in range(1, 1 << nb):
            code = 0
            for a in range(na):
                if (u >> a) & 1:
                    code |= v << (a * nb)
            rank_one[code] = True
    codes = np.nonzero(rank_one)[0].astype(np.int64)
    return rank_one, codes


def _mat_code_f2(m):
    flat = np.array(m, dtype=np.int64).reshape(-1) % 2
    return int((flat << np.arange(len(flat), dtype=np.int64)).sum())


def rank_le_f2(sl, r, combo_limit=3 * 10 ** 8):
    """Slice test over F_2 with lookup tables: (YES, extras), (NO, None), or (BIG, None)."""
    d, na, nb = sl.shape
    if r < d:
        return NO, None
    k = r - d
    if na * nb > 25:
        return BIG, None
    rank_one, R1 = _f2_tables(na, nb)
    S_codes = np.array([_mat_code_f2(s) for s in sl], dtype=np.int64)
    # all elements of S, index = coefficient bits
    elems = np.zeros(1 << d, dtype=np.int64)
    for idx in range(1 << d):
        c = 0
        for i in range(d):
            if (idx >> i) & 1:
                c ^= S_codes[i]
        elems[idx] = c
    # spanning masks: a set U of elements of S (bit idx) spans S iff it meets the complement of
    # every hyperplane; hyperplane of functional f: idx with popcount(idx & f) even
    nU = 1 << (1 << d)
    if d > 4:
        spans = None
        comp = []
        for f in range(1, 1 << d):
            mask = 0
            for idx in range(1 << d):
                if bin(idx & f).count('1') % 2:
                    mask |= 1 << idx
            comp.append(mask)
    else:
        comp = []
        for f in range(1, 1 << d):
            mask = 0
            for idx in range(1 << d):
                if bin(idx & f).count('1') % 2:
                    mask |= 1 << idx
            comp.append(mask)
        Us = np.arange(nU, dtype=np.int64)
        spans = np.ones(nU, dtype=bool)
        for c in comp:
            spans &= (Us & c) != 0

    def rs_mask(Y):
        """For matrix codes Y (array), the mask of s in S with Y + s rank one."""
        out = np.zeros(Y.shape, dtype=np.int64)
        for idx in range(1 << d):
            out |= rank_one[Y ^ elems[idx]].astype(np.int64) << idx
        return out

    def spans_of(U):
        if spans is not None:
            return spans[U]
        ok = np.ones(U.shape, dtype=bool)
        for c in comp:
            ok &= (U & c) != 0
        return ok

    if k == 0:
        U = rs_mask(np.zeros(1, dtype=np.int64))
        return (YES, []) if spans_of(U)[0] else (NO, None)
    # restrict candidate rank-one matrices to one per coset of S (W depends only on cosets)
    # canonical coset key: least code in the coset
    coset_key = np.min(R1[:, None] ^ elems[None, :], axis=1)
    _, first = np.unique(coset_key, return_index=True)
    cand = R1[np.sort(first)]
    # drop the coset of S itself (matrices in S add nothing)
    cand = cand[coset_key[np.sort(first)] != 0]
    nc = len(cand)
    from math import comb
    if comb(nc, k) > combo_limit:
        return BIG, None
    chunk = 200000
    combos_iter = itertools.combinations(range(nc), k)
    subsets = [s for s in range(1, 1 << k)]
    base_mask = int(rs_mask(np.zeros(1, dtype=np.int64))[0])
    while True:
        block = list(itertools.islice(combos_iter, chunk))
        if not block:
            return NO, None
        idx = np.array(block, dtype=np.int64)
        M = cand[idx]  # (c, k)
        U = np.full(len(block), base_mask, dtype=np.int64)
        for sub in subsets:
            Y = np.zeros(len(block), dtype=np.int64)
            for i in range(k):
                if (sub >> i) & 1:
                    Y ^= M[:, i]
            U |= rs_mask(Y)
        ok = spans_of(U)
        if ok.any():
            codes = M[int(np.argmax(ok))]
            return YES, [np.array([(int(c) >> t) & 1 for t in range(na * nb)]).reshape(na, nb) for c in codes]


# ---------------------------------------------------------------- F_3

@lru_cache(maxsize=None)
def _f3_tables(na, nb):
    """Rank-one indicator for all na x nb matrices over F_3 (codes base 3, digit a*nb + b), and
    a digitwise addition table for half codes."""
    N = na * nb
    size = 3 ** N
    rank_one = np.zeros(size, dtype=bool)
    us = all_vectors(na, 3)[1:]
    vs = all_vectors(nb, 3)[1:]
    pw = 3 ** np.arange(N, dtype=np.int64)
    for u in us:
        mats = (np.outer(u, np.ones(nb, dtype=np.int64))[None] * vs[:, None, :]) % 3  # (V, na, nb)
        rank_one[mats.reshape(len(vs), -1) @ pw] = True
    h = (N + 1) // 2
    half = 3 ** h
    digits = all_vectors(h, 3)[:, ::-1]  # row x has digit i at column i (least significant first)
    hp = 3 ** np.arange(h, dtype=np.int64)
    add = np.zeros((half, half), dtype=np.int32)
    dg = digits.astype(np.int8)
    for i in range(h):
        add += (((dg[:, None, i] + dg[None, :, i]) % 3).astype(np.int32)) * int(hp[i])
    return rank_one, add, h


def _f3_add(x, y, add, h):
    half = 3 ** h
    xl, xh = x % half, x // half
    yl, yh = y % half, y // half
    return add[xl, yl].astype(np.int64) + half * add[xh, yh].astype(np.int64)


def _f3_scale2(x, add, h):
    return _f3_add(x, x, add, h)


def rank_le_f3(sl, r, combo_limit=2 * 10 ** 6):
    """Slice test over F_3 with lookup tables: (YES, extras), (NO, None), or (BIG, None)."""
    d, na, nb = sl.shape
    if r < d:
        return NO, None
    k = r - d
    if na * nb > 16:
        return BIG, None
    rank_one, add, h = _f3_tables(na, nb)
    pw = 3 ** np.arange(na * nb, dtype=np.int64)
    coeffs = all_vectors(d, 3)  # (3^d, d)
    elems = ((coeffs @ sl.reshape(d, -1)) % 3) @ pw  # codes of all elements of S
    phis = projective_points(d, 3)
    compl = ((coeffs @ phis.T) % 3 != 0).astype(np.float32)  # (3^d, F)

    def rs(Y):
        """Boolean matrix (len(Y), 3^d): s with Y + s rank one."""
        out = np.zeros((len(Y), len(elems)), dtype=bool)
        for i, e in enumerate(elems):
            out[:, i] = rank_one[_f3_add(Y, np.full(len(Y), e, dtype=np.int64), add, h)]
        return out

    def spans(U):
        return ((U.astype(np.float32) @ compl) > 0).all(axis=1)

    base = rs(np.zeros(1, dtype=np.int64))
    if k == 0:
        return (YES, []) if spans(base)[0] else (NO, None)
    R1 = np.nonzero(rank_one)[0].astype(np.int64)
    # one rank-one matrix per coset of S up to scalars: key = least code over s + {M, 2M}
    keys = []
    for M in R1:
        a = _f3_add(np.full(len(elems), M, dtype=np.int64), elems, add, h).min()
        M2 = _f3_scale2(np.array([M]), add, h)[0]
        b = _f3_add(np.full(len(elems), M2, dtype=np.int64), elems, add, h).min()
        keys.append(min(a, b))
    keys = np.array(keys)
    _, first = np.unique(keys, return_index=True)
    first = np.sort(first)
    cand = R1[first]
    cand = cand[keys[first] != 0]
    nc = len(cand)
    from math import comb
    if comb(nc, k) > combo_limit:
        return BIG, None
    combos = [c for c in itertools.product(range(3), repeat=k) if any(c)]
    it = itertools.combinations(range(nc), k)
    while True:
        block = list(itertools.islice(it, 20000))
        if not block:
            return NO, None
        idx = np.array(block, dtype=np.int64)
        M = cand[idx]
        M2 = _f3_scale2(M.reshape(-1), add, h).reshape(M.shape)
        U = np.repeat(base, len(block), axis=0)
        for c in combos:
            Y = np.zeros(len(block), dtype=np.int64)
            for i, ci in enumerate(c):
                if ci == 1:
                    Y = _f3_add(Y, M[:, i], add, h)
                elif ci == 2:
                    Y = _f3_add(Y, M2[:, i], add, h)
            U |= rs(Y)
        ok = spans(U)
        if ok.any():
            codes = M[int(np.argmax(ok))]
            return YES, [np.array([(int(c) // 3 ** t) % 3 for t in range(na * nb)]).reshape(na, nb) for c in codes]


# ---------------------------------------------------------------- bit-plane path for any format

def _bp_add(p, aP, aN, bP, bN):
    if p == 2:
        return aP ^ bP, aN
    az, bz = ~(aP | aN), ~(bP | bN)
    rP = (aP & bz) | (bP & az) | (aN & bN)
    rN = (aN & bz) | (bN & az) | (aP & bP)
    return rP, rN


def _bp_rank_one(P, N, na, nb):
    """Whether each matrix (bit a*nb + b) is nonzero of rank one: its nonzero rows are equal up to
    sign."""
    m = (1 << nb) - 1
    refP = np.zeros_like(P)
    refN = np.zeros_like(P)
    have = np.zeros(P.shape, dtype=bool)
    ok = np.ones(P.shape, dtype=bool)
    for a in range(na):
        rP = (P >> (a * nb)) & m
        rN = (N >> (a * nb)) & m
        nz = (rP | rN) != 0
        new = nz & ~have
        refP = np.where(new, rP, refP)
        refN = np.where(new, rN, refN)
        have |= nz
        same = ((rP == refP) & (rN == refN)) | ((rP == refN) & (rN == refP))
        ok &= ~nz | same
    return ok & have


def _bp_of(mat, p):
    flat = np.array(mat, dtype=np.int64).reshape(-1) % p
    P = int(sum(1 << i for i, x in enumerate(flat) if x == 1))
    N = int(sum(1 << i for i, x in enumerate(flat) if x == 2))
    return P, N


def rank_le_bp(sl, p, r, combo_limit=5 * 10 ** 7):
    """Slice test with bit-plane matrices over F_p: (YES, extras), (NO, None), or (BIG, None)."""
    d, na, nb = sl.shape
    if r < d:
        return NO, None
    k = r - d
    if na * nb > 31:
        return BIG, None
    coeffs = all_vectors(d, p)
    elems = (coeffs @ sl.reshape(d, -1)) % p
    eP = np.array([_bp_of(e, p)[0] for e in elems], dtype=np.int64)
    eN = np.array([_bp_of(e, p)[1] for e in elems], dtype=np.int64)
    phis = projective_points(d, p)
    compl = ((coeffs @ phis.T) % p != 0).astype(np.float32)

    def rs(YP, YN):
        out = np.zeros((len(YP), len(eP)), dtype=bool)
        for i in range(len(eP)):
            sP, sN = _bp_add(p, YP, YN, np.int64(eP[i]), np.int64(eN[i]))
            out[:, i] = _bp_rank_one(sP, sN, na, nb)
        return out

    def spans(U):
        return ((U.astype(np.float32) @ compl) > 0).all(axis=1)

    z = np.zeros(1, dtype=np.int64)
    base = rs(z, z)
    if k == 0:
        return (YES, []) if spans(base)[0] else (NO, None)
    # rank-one matrices up to scalars
    us = projective_points(na, p)
    vs = all_vectors(nb, p)[1:]
    mats = (us[:, None, :, None] * vs[None, :, None, :]) % p  # (U, V, na, nb)
    mats = mats.reshape(-1, na * nb)
    RP = np.array([_bp_of(x, p)[0] for x in mats], dtype=np.int64)
    RN = np.array([_bp_of(x, p)[1] for x in mats], dtype=np.int64)
    # one per coset of S up to scalars: key = least code of lambda M + s
    width = na * nb
    keys = np.full(len(RP), np.iinfo(np.int64).max, dtype=np.int64)
    for lam in range(1, p):
        MP, MN = (RP, RN) if lam == 1 else (RN, RP)
        for i in range(len(eP)):
            sP, sN = _bp_add(p, MP, MN, np.int64(eP[i]), np.int64(eN[i]))
            keys = np.minimum(keys, sP | (sN << width))
    _, first = np.unique(keys, return_index=True)
    first = np.sort(first)
    nonzero_coset = keys[first] != 0
    CP, CN = RP[first][nonzero_coset], RN[first][nonzero_coset]
    nc = len(CP)
    from math import comb
    combos = [c for c in itertools.product(range(p), repeat=k) if any(c)]
    if comb(nc, k) * len(combos) * len(eP) > combo_limit:
        return BIG, None
    it = itertools.combinations(range(nc), k)
    while True:
        block = list(itertools.islice(it, max(1, 2000000 // (len(combos) * len(eP)))))
        if not block:
            return NO, None
        idx = np.array(block, dtype=np.int64)
        U = np.repeat(base, len(block), axis=0)
        for c in combos:
            YP = np.zeros(len(block), dtype=np.int64)
            YN = np.zeros(len(block), dtype=np.int64)
            for i, ci in enumerate(c):
                if ci == 0:
                    continue
                mP, mN = CP[idx[:, i]], CN[idx[:, i]]
                if ci == 2:
                    mP, mN = mN, mP
                YP, YN = _bp_add(p, YP, YN, mP, mN)
            U |= rs(YP, YN)
        ok = spans(U)
        if ok.any():
            row = idx[int(np.argmax(ok))]
            return YES, [np.array([((int(CP[t]) >> q) & 1) + 2 * ((int(CN[t]) >> q) & 1)
                                   for q in range(na * nb)]).reshape(na, nb) for t in row]


def algebra_lower(T, p, cfg):
    """Lower bounds valid for the rank of the algebra with tensor T: flattenings, substitution,
    Koszul flattenings, and Alder-Strassen when the algebra is unital."""
    n = T.shape[0]
    fl = max(flattening_ranks(T, p))
    kz = koszul_bound(T, p, samples=cfg['koszul_samples'])
    sub = substitution_bound(T, p)
    A = Algebra(T, p)
    AS = 0
    if A.unit() is not None:
        AS = 2 * n - A.maximal_ideal_count(A.radical())
    return max(fl, kz, sub, AS), max(fl, kz), dict(flat=fl, koszul=kz, subst=sub, AS=AS)


# ---------------------------------------------------------------- bounds for one table

def flip_upper(T, p, cfg):
    """The shortest decomposition found by flip-graph walks from the trivial decomposition, in the
    given basis and in random bases of the three modes, as terms in the given basis."""
    T = np.array(T, dtype=np.int64) % p
    n1, n2, n3 = T.shape
    ops = VecOps(p, max(n1, n2, n3))
    best = None
    rng = np.random.default_rng(0)
    changes = [None]
    for _ in range(cfg['bases']):
        mats = []
        for d in (n1, n2, n3):
            while True:
                g = rng.integers(0, p, size=(d, d))
                if rank_fp(g, p) == d:
                    break
            mats.append(g)
        changes.append(mats)
    for ch in changes:
        T2 = T if ch is None else np.einsum('ia,jb,kc,abc->ijk', *ch, T) % p
        init = terms_of_tensor(ops, T2.tolist())
        for seed in cfg['seeds']:
            found = flip_search(ops, init, budget=cfg['budget'], plateau=cfg['plateau'],
                                rng=random.Random(seed))
            if best is not None and len(found) >= len(best):
                continue
            terms = [(np.array(ops.to_list(a))[:n1], np.array(ops.to_list(b))[:n2],
                      (s * np.array(ops.to_list(c))[:n3]) % p) for s, a, b, c in found]
            if ch is not None:
                inv = [inverse_fp(g, p) for g in ch]
                terms = [((inv[0] @ a) % p, (inv[1] @ b) % p, (inv[2] @ c) % p) for a, b, c in terms]
            assert check_terms(T, terms, p), "decomposition check failed"
            best = terms
    return best


def exact_search(T, p, lower, upper, limit_table, limit_bp):
    """Test rank <= r for r = lower, lower + 1, ... below upper. Returns (lo, terms): terms is a
    decomposition of lo terms when the rank is lo, and None when every r below lo was refuted
    (lo == upper) or the next test was too large (lo < upper)."""
    r = lower
    while r < upper:
        status, terms = rank_le(T, p, r, limit_table, limit_bp)
        if status == BIG:
            return r, None
        if status == YES:
            return len(terms), terms
        r += 1
    return upper, None


def shortest(*candidates):
    return min((c for c in candidates if c is not None), key=len)


def block_decomposition(T2, p, cfg):
    """A short decomposition of one block, of least length when the search settles it."""
    C = compress(T2, p)
    if max(C.shape) <= 3:
        return small_decomposition(T2, p)
    best = shortest(slice_terms(T2, p), flip_upper(T2, p, cfg))
    lo = algebra_lower(T2, p, cfg)[0]
    if lo < len(best):
        _, terms = exact_search(T2, p, lo, len(best), cfg['limit'], 10 * cfg['limit'])
        best = shortest(best, terms)
    return best


def embed(terms, red, P, p):
    """Terms of a block with basis red (rows, reduced echelon form) as terms of the algebra, where P
    is the projection x -> e x onto the block: the coordinates of a block element z are z[pivots]."""
    piv = [next(c for c in range(red.shape[1]) if row[c]) for row in red]
    Pp = P[piv, :].T % p
    return [((Pp @ a) % p, (Pp @ b) % p, (c @ red) % p) for a, b, c in terms]


def bounds(table, p, cfg):
    """Bounds on the tensor rank and the border rank of the algebra F_p[S] of the table of S, with a
    decomposition of tr_upper terms."""
    T = magma_tensor(table)
    n = T.shape[0]
    A = Algebra(T, p)
    res = {'semisimple': A.radical().shape[0] == 0}
    C = compress(T, p)
    if max(C.shape) <= 3:
        terms = small_decomposition(T, p)
        r = len(terms)
        b = border_rank_small(C, p, r)
        # the value 4 below a rank of at least 5 is certified only in the census of magmas
        res.update(tr_lower=r, tr_upper=r, br_lower=b, br_upper=min(r, 5) if b == 4 < r else b,
                   terms=terms)
        return res
    # split off the one-dimensional blocks with nonzero product: R(T + e) = R(T) + 1
    unit_terms, rest = [], []
    for B, P in A.blocks():
        T2, red = A.restrict(B)
        if B.shape[0] == 1 and T2.any():
            unit_terms += embed([(np.array([1]), np.array([1]), np.array([T2[0, 0, 0]]))], red, P, p)
        else:
            rest.append((T2, red, P))
    units = len(unit_terms)
    br_lower = algebra_lower(T, p, cfg)[1]
    if not rest:
        assert check_terms(T, unit_terms, p)
        res.update(tr_lower=units, tr_upper=units, br_lower=units, br_upper=units, terms=unit_terms)
        return res
    basis = np.concatenate([red for _, red, _ in rest], axis=0)
    TR, redR = A.restrict(basis)
    PR = sum(P for _, _, P in rest) % p
    CR = compress(TR, p)
    if max(CR.shape) <= 3:
        rest_terms = embed(small_decomposition(TR, p), redR, PR, p)
        lo = len(rest_terms)
    else:
        lo = algebra_lower(TR, p, cfg)[0]
        candidates = [embed(slice_terms(TR, p), redR, PR, p)]
        if not cfg.get('retry'):
            candidates.append([t for T2, red, P in rest
                               for t in embed(block_decomposition(T2, p, cfg), red, P, p)])
        if min(map(len, candidates)) > lo:
            candidates.append(embed(flip_upper(TR, p, cfg), redR, PR, p))
        rest_terms = shortest(*candidates)
        if lo < len(rest_terms):
            lo, terms = exact_search(TR, p, lo, len(rest_terms), cfg['limit'], 10 * cfg['limit'])
            if terms is not None:
                rest_terms = embed(terms, redR, PR, p)
    terms = unit_terms + rest_terms
    whole = slice_terms(T, p)
    if len(whole) < len(terms):
        terms = whole
    assert check_terms(T, terms, p), "decomposition check failed"
    up = len(terms)
    res.update(tr_lower=min(units + lo, up), tr_upper=up, br_lower=br_lower, br_upper=up, terms=terms)
    return res


def bounds_with_retry(table, p):
    """bounds with the default effort, and again when the bounds differ with longer flip-graph walks
    on the algebra without its one-dimensional blocks, more Koszul flattenings, and larger
    exhaustive tests."""
    res = bounds(table, p, EFFORT[0])
    if res['tr_lower'] < res['tr_upper']:
        res2 = bounds(table, p, EFFORT[1])
        res['tr_lower'] = max(res['tr_lower'], res2['tr_lower'])
        res['br_lower'] = max(res['br_lower'], res2['br_lower'])
        if len(res2['terms']) < len(res['terms']):
            res['terms'] = res2['terms']
            res['tr_upper'] = res['br_upper'] = len(res2['terms'])
    return res


EFFORT = [dict(budget=30000, plateau=3000, bases=3, seeds=(1,), koszul_samples=10, limit=3 * 10 ** 6),
          dict(budget=100000, plateau=10000, bases=5, seeds=(1, 2), koszul_samples=30, limit=3 * 10 ** 7,
               retry=True)]


# ---------------------------------------------------------------- border decompositions

# Border rank 4 below a tensor rank of at least 5 is certified by an explicit border decomposition:
# four terms a(eps) (x) b(eps) (x) c(eps) whose sum is eps^h T + O(eps^(h+1)), over F_p or F_{p^2}.

MODULI = {2: (2, ()), 3: (3, ()), 4: (2, (1, 1)), 8: (2, (1, 1, 0)), 16: (2, (1, 1, 0, 0)),
          9: (3, (1, 0)), 27: (3, (2, 2, 0))}   # t^2+t+1, t^3+t+1, t^4+t+1, t^2+1, t^3+2t+2


class GF:
    def __init__(self, q):
        p, low = MODULI[q]
        m = max(1, len(low))
        self.q, self.p, self.m = q, p, m

        def digits(a):
            return [(a // p ** i) % p for i in range(m)]

        def enc(v):
            return sum(int(c) * p ** i for i, c in enumerate(v))
        add = np.zeros((q, q), dtype=np.int64)
        mul = np.zeros((q, q), dtype=np.int64)
        for a in range(q):
            for b in range(q):
                add[a, b] = enc([(x + y) % p for x, y in zip(digits(a), digits(b))])
                prod = [0] * (2 * m - 1)
                for i, x in enumerate(digits(a)):
                    for j, y in enumerate(digits(b)):
                        prod[i + j] = (prod[i + j] + x * y) % p
                for d in range(2 * m - 2, m - 1, -1):
                    for j, c in enumerate(low):
                        prod[d - m + j] = (prod[d - m + j] - prod[d] * c) % p
                mul[a, b] = enc(prod[:m])
        self.add, self.mul = add, mul
        self.neg = np.array([int(np.nonzero(add[a] == 0)[0][0]) for a in range(q)])
        self.inv = np.array([0] + [int(np.nonzero(mul[a] == 1)[0][0]) for a in range(1, q)])
        self.sub = add[:, self.neg]

    def dot(self, x, y):
        s = 0
        for a, b in zip(x, y):
            s = self.add[s, self.mul[a, b]]
        return s

    def rref(self, M):
        a = np.array(M, dtype=np.int64)
        rows, cols = a.shape
        r, piv = 0, []
        for c in range(cols):
            nz = [i for i in range(r, rows) if a[i, c]]
            if not nz:
                continue
            a[[r, nz[0]]] = a[[nz[0], r]]
            a[r] = self.mul[self.inv[a[r, c]], a[r]]
            for k in range(rows):
                if k != r and a[k, c]:
                    a[k] = self.sub[a[k], self.mul[a[k, c], a[r]]]
            piv.append(c)
            r += 1
            if r == rows:
                break
        return a[:r], piv

    def rank(self, M):
        return len(self.rref(M)[1])

    def solve(self, basis, v):
        B = np.array(basis, dtype=np.int64)
        aug = np.concatenate([B.T, np.array(v).reshape(-1, 1)], axis=1)
        red, piv = self.rref(aug)
        k = B.shape[0]
        if k in piv:
            return None
        x = np.zeros(k, dtype=np.int64)
        for i, c in enumerate(piv):
            x[c] = red[i, k]
        return x

    def combine(self, x, B):
        """x @ B over the field."""
        out = np.zeros(B.shape[1], dtype=np.int64)
        for c, row in zip(x, B):
            out = self.add[out, self.mul[c, row]]
        return out

    def reducer(self, basis):
        red, piv = self.rref(basis)

        def reduce(V):
            V = np.array(V, dtype=np.int64)
            for i, c in enumerate(piv):
                V = self.sub[V, self.mul[V[:, c][:, None], red[i][None, :]]]
            return V
        return reduce


@lru_cache(maxsize=None)
def gf_field(q):
    """The field with q elements."""
    return GF(q)


def gf_vectors(n, F, normalized):
    out = []
    for v in itertools.product(range(F.q), repeat=n):
        nz = [x for x in v if x]
        if nz and (not normalized or nz[0] == 1):
            out.append(np.array(v, dtype=np.int64))
    return out


def gf_outer(F, a, b, c):
    ab = F.mul[a[:, None], b[None, :]]
    return F.mul[ab[:, :, None], c[None, None, :]]


def gf_tensor_sum(F, terms, shape):
    S = np.zeros(shape, dtype=np.int64)
    for a, b, c in terms:
        S = F.add[S, gf_outer(F, a, b, c)]
    return S


def gf_tangent(F, a, b, c):
    n1, n2, n3 = len(a), len(b), len(c)
    I = lambda n, x: np.eye(n, dtype=np.int64)[x]
    return np.array([gf_outer(F, I(n1, x), b, c).reshape(-1) for x in range(n1)]
                    + [gf_outer(F, a, I(n2, y), c).reshape(-1) for y in range(n2)]
                    + [gf_outer(F, a, b, I(n3, z)).reshape(-1) for z in range(n3)], dtype=np.int64)


def border_tangent(F, T, r, max_points=None):
    """An order-one border decomposition T = tangent at a point + (r - 2) rank-one tensors over F."""
    T = np.array(T, dtype=np.int64)
    n1, n2, n3 = T.shape
    A, B, Cn = gf_vectors(n1, F, True), gf_vectors(n2, F, True), gf_vectors(n3, F, True)
    Call = gf_vectors(n3, F, False)
    ones = [(a, b, c) for a in A for b in B for c in Call]
    R = np.array([gf_outer(F, *x).reshape(-1) for x in ones], dtype=np.int64)
    t = T.reshape(-1)
    k = r - 2
    count = 0
    for a in A:
        for b in B:
            for c in Cn:
                count += 1
                if max_points and count > max_points:
                    return None
                reduce = F.reducer(gf_tangent(F, a, b, c))
                rt = reduce(t[None])[0]
                if k == 0:
                    if not rt.any():
                        return border_assemble(F, T, (a, b, c), [])
                    continue
                RR = reduce(R)
                if k == 1:
                    hit = np.nonzero((RR == rt[None]).all(axis=1))[0]
                    if len(hit):
                        return border_assemble(F, T, (a, b, c), [ones[hit[0]]])
                    continue
                key = lambda V: [hash(row.tobytes()) for row in V]
                lookup = {}
                for i, h in enumerate(key(RR)):
                    lookup.setdefault(h, i)
                D = F.sub[rt[None, :], RR]
                for i, h in enumerate(key(D)):
                    j = lookup.get(h)
                    if j is not None and (RR[j] == D[i]).all():
                        return border_assemble(F, T, (a, b, c), [ones[i], ones[j]])
    return None


def border_assemble(F, T, point, extra):
    a, b, c = point
    rest = T.copy()
    for u, v, w in extra:
        rest = F.sub[rest, gf_outer(F, u, v, w)]
    x = F.solve(gf_tangent(F, a, b, c), rest.reshape(-1))
    n1, n2 = len(a), len(b)
    a1, b1, c1 = x[:n1], x[n1:n1 + n2], x[n1 + n2:]
    z = np.zeros_like
    terms = [((a, a1), (b, b1), (c, c1)), ((F.neg[a], z(a)), (b, z(b)), (c, z(c)))]
    for u, v, w in extra:
        terms.append(((z(u), u), (v, z(v)), (w, z(w))))
    return dict(h=1, terms=terms)


def border_expand(F, cert, shape):
    out = {}
    for fa, fb, fc in cert['terms']:
        for i, a in enumerate(fa):
            for j, b in enumerate(fb):
                for k, c in enumerate(fc):
                    e = i + j + k
                    out[e] = F.add[out.get(e, np.zeros(shape, dtype=np.int64)), gf_outer(F, a, b, c)]
    return out


def border_check(F, T, cert):
    T = np.array(T, dtype=np.int64)
    ex = border_expand(F, cert, T.shape)
    h = cert['h']
    zero = np.zeros(T.shape, dtype=np.int64)
    return all(not ex.get(e, zero).any() for e in range(h)) and bool((ex.get(h, zero) == T).all())


def border_two_tangents(F, T):
    """An order-one border decomposition with four terms: T in the sum of the tangent spaces at
    two points."""
    T = np.array(T, dtype=np.int64)
    n1, n2, n3 = T.shape
    points = [(a, b, c) for a in gf_vectors(n1, F, True) for b in gf_vectors(n2, F, True)
              for c in gf_vectors(n3, F, True)]
    tangents = [gf_tangent(F, *P) for P in points]
    t = T.reshape(-1)
    for i, P1 in enumerate(points):
        reduce = F.reducer(tangents[i])
        rt = reduce(t[None])[0]
        for j in range(i + 1, len(points)):
            x = F.solve(reduce(tangents[j]), rt)
            if x is not None:
                t2 = F.combine(x, tangents[j])
                t1 = F.sub[t, t2]
                terms = []
                for (a, b, c), tt in ((P1, t1), (points[j], t2)):
                    y = F.solve(gf_tangent(F, a, b, c), tt)
                    a1, b1, c1 = y[:n1], y[n1:n1 + n2], y[n1 + n2:]
                    z = np.zeros_like
                    terms += [((a, a1), (b, b1), (c, c1)), ((F.neg[a], z(a)), (b, z(b)), (c, z(c)))]
                return dict(h=1, terms=terms)
    return None


EXTENSION = {2: 4, 3: 9}


def border_certificate(T, p, length):
    """An order-one border decomposition of the given length over F_p, or over F_{p^2} when none is
    found over F_p, as (q, certificate), or None."""
    for q, kinds in ((p, ('tangent', 'two')), (EXTENSION[p], ('tangent',))):
        F = gf_field(q)
        for kind in kinds:
            if kind == 'two' and length != 4:
                continue
            cert = border_tangent(F, T, length) if kind == 'tangent' else border_two_tangents(F, T)
            if cert is not None:
                assert border_check(F, T, cert) and len(cert['terms']) == length
                return q, cert
    return None


# ---------------------------------------------------------------- an invariant of tables

INVARIANT_MODULUS = (1 << 61) - 1


def colour(t, x, op):
    """The colour of x: counts read as base-64 digits, for the product (reversed when op)."""
    n = len(t)
    R = range(n)
    m = (lambda a, b: t[b][a]) if op else (lambda a, b: t[a][b])
    f = [int(m(x, x) == x), sum(m(y, y) == x for y in R), sum(m(y, z) == x for y in R for z in R),
         sum(m(x, y) == m(y, x) for y in R), sum(m(m(x, y), x) == x for y in R),
         sum(m(x, y) == x for y in R), sum(m(x, y) == y for y in R),
         sum(m(y, x) == x for y in R), sum(m(y, x) == y for y in R),
         sum(any(m(x, y) == z for y in R) for z in R), sum(any(m(y, x) == z for y in R) for z in R)]
    c = 0
    for v in f:
        c = c * 64 + v
    return c


def invariant_one(t, op):
    n = len(t)
    R = range(n)
    m = (lambda a, b: t[b][a]) if op else (lambda a, b: t[a][b])
    col = [colour(t, x, op) for x in R]
    total = 0
    for x in R:
        s = col[x] * 1000003
        for y in R:
            s += (col[y] * 7 + col[m(x, y)] * 131 + col[m(y, x)] * 1009) ** 2
        s %= INVARIANT_MODULUS
        total += s * s % INVARIANT_MODULUS
    return n + 16 * (total % INVARIANT_MODULUS)


def invariant(t, anti):
    """The invariant `invariant` of the Lean census modules: under isomorphism, and under
    anti-isomorphism too when anti holds."""
    a = invariant_one(t, False)
    return min(a, invariant_one(t, True)) if anti else a


# ---------------------------------------------------------------- tables

def text(table):
    return ''.join(str(x) for row in table for x in row)


def from_text(s):
    n = math.isqrt(len(s))
    return [[int(s[i * n + j]) for j in range(n)] for i in range(n)]


def relabel(table, perm):
    n = len(table)
    out = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            out[perm[i]][perm[j]] = perm[table[i][j]]
    return out


def canonical_magma(table):
    """The least row-major text among the relabellings, and the number of automorphisms."""
    s0 = text(table)
    best, fixed = None, 0
    for perm in itertools.permutations(range(len(table))):
        s = text(relabel(table, perm))
        if best is None or s < best:
            best = s
        fixed += s == s0
    return best, fixed


def symmetries(table):
    """The numbers of automorphisms and of anti-automorphisms of a table."""
    n = len(table)
    t = np.array(table, dtype=np.int64)
    P = np.array(list(itertools.permutations(range(n))), dtype=np.int64)
    lhs = P[:, t]  # p(t[i, j])
    auto = (lhs == t[P[:, :, None], P[:, None, :]]).all(axis=(1, 2))
    anti = (lhs == t[P[:, None, :], P[:, :, None]]).all(axis=(1, 2))
    return int(auto.sum()), int(anti.sum())


def properties(t):
    n = len(t)
    R = range(n)
    assoc = all(t[t[i][j]][k] == t[i][t[j][k]] for i in R for j in R for k in R)
    identity = [e for e in R if all(t[e][x] == x and t[x][e] == x for x in R)]
    latin = all(len(set(t[i])) == n for i in R) and all(len({t[i][j] for i in R}) == n for j in R)
    inverses = [sum(t[t[x][y]][x] == x and t[t[y][x]][y] == y for y in R) for x in R]
    return dict(associative=assoc, commutative=all(t[i][j] == t[j][i] for i in R for j in R),
                unital=bool(identity), idempotent=all(t[i][i] == i for i in R), quasigroup=latin,
                inverse=assoc and all(c == 1 for c in inverses), group=assoc and latin)


def yes(b):
    return 'yes' if b else 'no'


# ---------------------------------------------------------------- inputs

GAP_EXPORT = r'''
LoadPackage("smallsemi");
out := OutputTextFile(OUT, false);
SetPrintFormattingStatus(out, false);
emit := function(n, i)
  local t;
  t := RecoverMultiplicationTable(n, i);
  AppendTo(out, n, " ", i, " ",
    JoinStringsWithSeparator(List(Concatenation(t), x -> String(x - 1)), ","), "\n");
end;
for n in [1 .. 5] do
  for i in [1 .. NrSmallSemigroups(n)] do emit(n, i); od;
od;
for p in Union(IdsOfSmallSemigroups(6, IsMonoidAsSemigroup, true),
               IdsOfSmallSemigroups(6, IsInverseSemigroup, true),
               IdsOfSmallSemigroups(7, IsInverseSemigroup, true)) do
  emit(p[1], p[2]);
od;
CloseStream(out);
QUIT;
'''


def smallsemi_tables(gap, root):
    """(n, i, table) for the semigroups of order at most 5 and the monoids and inverse semigroups
    of orders 6 and 7 of Smallsemi, with the elements numbered from 0."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'smallsemi.txt'
        script = Path(tmp) / 'export.g'
        script.write_text(f'OUT := "{out}";\n' + GAP_EXPORT)
        subprocess.run([gap, '-q', '-l', f';{root}', str(script)], check=True, stdout=subprocess.DEVNULL)
        rows = []
        for line in out.read_text().split('\n'):
            if line.strip():
                n, i, entries = line.split()
                e = [int(x) for x in entries.split(',')]
                rows.append((int(n), int(i), [e[r * int(n):(r + 1) * int(n)] for r in range(int(n))]))
    return rows


# ---------------------------------------------------------------- the magma census

def law(table, d):
    """The structure constants of the algebra of a table of order n <= d, padded to dimension d,
    in the order of tools/census.py: position k d^2 + i d + j for the coefficient of e_k in e_i e_j."""
    out = [0] * d ** 3
    n = len(table)
    for i in range(n):
        for j in range(n):
            out[table[i][j] * d * d + i * d + j] = 1
    return tuple(out)


def census_rows(family, q):
    from tools import census
    record, path = census.find_family(family)
    table = census.census_of(record, q)
    return {r[table['key']]: r for r in census.rows(path, table)}


def _border_job(args):
    s, q = args
    return border_certificate(magma_tensor(from_text(s)), q, 4)


def magma_census(jobs):
    from tools import census
    three = census_rows('F000003', 2)
    two = {q: census_rows('F000002', q) for q in (2, 3)}
    rows, border_jobs = [], []
    for n in (1, 2, 3):
        classes = {}
        for entries in itertools.product(range(n), repeat=n * n):
            t = [list(entries[i * n:(i + 1) * n]) for i in range(n)]
            c, fixed = canonical_magma(t)
            if c == text(t):
                classes[c] = fixed
        for s in sorted(classes):
            t = from_text(s)
            T = magma_tensor(t)
            row = dict(magma=s, order=n, orbit_size=math.factorial(n) // classes[s], **properties(t))
            for q in (2, 3):
                terms = small_decomposition(T, q)
                tr = len(terms)
                row[f'tr{q}'], row[f'br{q}'] = tr, border_rank_small(T, q, tr)
                row[f'terms{q}'] = terms
                if row[f'br{q}'] == 4 and tr >= 5:
                    border_jobs.append((len(rows), s, q))
                row[f'semisimple{q}'] = Algebra(T, q).radical().shape[0] == 0
            value, _ = census.canonical(2, 3, law(t, 3))
            r3 = three[census.code_text(2, 3, value)]
            assert (int(r3['tr']), int(r3['br_lower'])) == (row['tr2'], row['br2']), s
            row['tensor_class2'] = r3['tensor_equivalence_code']
            row['code2'] = r3['algebra_code'] if n == 3 else ''
            row['code3'] = ''
            if n == 2:
                for q in (2, 3):
                    value, _ = census.canonical(q, 2, law(t, 2))
                    r2 = two[q][census.code_text(q, 2, value)]
                    assert (int(r2['tr']), int(r2['br'])) == (row[f'tr{q}'], row[f'br{q}']), (s, q)
                    row[f'code{q}'] = r2['code']
            rows.append(row)
    with Pool(jobs) as pool:
        found = pool.map(_border_job, [(s, q) for _, s, q in border_jobs], chunksize=1)
    for (k, s, q), cert in zip(border_jobs, found):
        assert cert is not None, ('no border decomposition', s, q)
        rows[k][f'border{q}'] = cert
    return rows


# ---------------------------------------------------------------- the semigroup censuses

def _bounds_job(args):
    table, p = args
    return bounds_with_retry(table, p)


def semigroup_rows(tables, magmas, jobs):
    """Rows of all Smallsemi tables: properties, symmetries, and rank bounds over F_2 and F_3; the
    tables of order at most 3 take their ranks from the magma census."""
    by_magma = {m['magma']: m for m in magmas}
    rows = []
    work = []
    for n, i, t in tables:
        auto, anti = symmetries(t)
        row = dict(id=f'SmallSemigroup({n},{i})', order=n, index=i, table=text(t), automorphisms=auto,
                   self_dual=anti > 0, **properties(t))
        size = math.factorial(n) // auto
        row['orbit_size'] = size if anti > 0 else 2 * size
        row['invariant'] = invariant(t, True)
        if n <= 3:
            m = by_magma[canonical_magma(t)[0]]
            for q in (2, 3):
                row[f'tr{q}'] = (m[f'tr{q}'], m[f'tr{q}'])
                row[f'br{q}'] = (m[f'br{q}'], m[f'br{q}'])
                row[f'semisimple{q}'] = m[f'semisimple{q}']
                row[f'terms{q}'] = small_decomposition(magma_tensor(t), q)
                assert len(row[f'terms{q}']) == m[f'tr{q}']
        else:
            work += [(len(rows), t, q) for q in (2, 3)]
        rows.append(row)
    results = []
    with Pool(jobs) as pool:
        for k, res in enumerate(pool.imap(_bounds_job, [(t, q) for _, t, q in work], chunksize=1)):
            results.append(res)
            if (k + 1) % 500 == 0:
                print(f'{k + 1} of {len(work)} bounds', file=sys.stderr, flush=True)
    for (k, _, q), res in zip(work, results):
        rows[k][f'tr{q}'] = (res['tr_lower'], res['tr_upper'])
        rows[k][f'br{q}'] = (res['br_lower'], res['br_upper'])
        rows[k][f'semisimple{q}'] = res['semisimple']
        rows[k][f'terms{q}'] = res['terms']
    return rows


# ---------------------------------------------------------------- checks

OEIS = {
    'magmas': [1, 10, 3330],                                # A001329
    'semigroups': [1, 4, 18, 126, 1160],                    # A001423
    'monoids': [1, 2, 6, 27, 156, 1373],                    # A058133
    'inverse': [1, 2, 5, 16, 52, 208, 911],                 # A001428
    'labelled semigroups': [1, 8, 113, 3492, 183732],      # A023814
    'labelled monoids': [1, 4, 33, 624, 20610, 1252032],   # A058153
    'self-dual semigroups': [1, 3, 12, 64, 405],           # A029851
}


def by_order(rows, f=lambda r: 1):
    c = Counter()
    for r in rows:
        c[r['order']] += f(r)
    return [c[n] for n in sorted(c)]


def check(magmas, semigroups, monoids, inverse):
    assert by_order(magmas) == OEIS['magmas']
    assert by_order(magmas, lambda r: r['orbit_size']) == [n ** (n * n) for n in (1, 2, 3)]
    assert len({invariant(from_text(r['magma']), False) for r in magmas}) == len(magmas)
    assert by_order(semigroups) == OEIS['semigroups']
    assert by_order(semigroups, lambda r: r['orbit_size']) == OEIS['labelled semigroups']
    assert by_order(semigroups, lambda r: r['self_dual']) == OEIS['self-dual semigroups']
    assert by_order(monoids) == OEIS['monoids']
    assert by_order(monoids, lambda r: r['orbit_size']) == OEIS['labelled monoids']
    assert by_order(inverse) == OEIS['inverse']
    for rows in (semigroups, monoids, inverse):
        assert all(r['associative'] for r in rows)
        assert len({r['invariant'] for r in rows}) == len(rows)
    assert all(r['unital'] for r in monoids)
    assert all(r['inverse'] and r['self_dual'] for r in inverse)
    for rows in (semigroups, monoids, inverse):
        for r in rows:
            for q in (2, 3):
                lo, up = r[f'tr{q}']
                blo, bup = r[f'br{q}']
                assert 0 < lo <= up and 0 < blo <= bup <= up and blo <= lo, r


# ---------------------------------------------------------------- output

def write(path, header, rows):
    with gzip.GzipFile(path, 'wb', mtime=0) as raw:
        with open(os.devnull, 'w'):
            pass
        text_rows = [header] + rows
        data = ''.join(','.join(f'"{c}"' if ',' in str(c) else str(c) for c in row) + '\r\n'
                       for row in text_rows)
        raw.write(data.encode('utf-8'))


def term_text(terms):
    return [[''.join(str(int(x)) for x in f) for f in t] for t in terms]


def border_text(q, cert):
    """A border decomposition as JSON: the field, the order h, and the terms, each three lists of
    the coefficients of eps^0, eps^1, ... as strings of digits (elements of F_q as in GF)."""
    return {'field': q, 'h': cert['h'],
            'terms': [[[''.join(str(int(x)) for x in v) for v in f] for f in t] for t in cert['terms']]}


def write_decompositions(path, entries):
    """A gzip-compressed JSON object mapping each row key to its decomposition: a list of rank-one
    terms, each three strings of digits, the coefficients of a, b, and c, with the tensor equal to the
    sum of the terms a (x) b (x) c."""
    data = json.dumps(entries, separators=(',', ':'), sort_keys=False) + '\n'
    with gzip.GzipFile(path, 'wb', mtime=0) as raw:
        raw.write(data.encode('utf-8'))


def rank_cells(lo, up):
    return [lo if lo == up else '', lo, up]


def write_all(out, magmas, semigroups, monoids, inverse):
    folder = out / 'small-magmas'
    folder.mkdir(parents=True, exist_ok=True)
    for q in (2, 3):
        header = ['magma', 'order', 'orbit_size', 'associative', 'commutative', 'unital', 'idempotent',
                  'quasigroup', 'algebra_code'] + (['tensor_class'] if q == 2 else []) + ['semisimple', 'tr', 'br']
        rows = [[m['magma'], m['order'], m['orbit_size'], yes(m['associative']), yes(m['commutative']),
                 yes(m['unital']), yes(m['idempotent']), yes(m['quasigroup']), m[f'code{q}']]
                + ([m['tensor_class2']] if q == 2 else [])
                + [yes(m[f'semisimple{q}']), m[f'tr{q}'], m[f'br{q}']] for m in magmas]
        write(folder / f'census-magmas-f{q}.csv.gz', header, rows)
        write_decompositions(folder / f'decompositions-magmas-f{q}.json.gz',
                             {m['magma']: term_text(m[f'terms{q}']) for m in magmas})
        write_decompositions(folder / f'border-decompositions-magmas-f{q}.json.gz',
                             {m['magma']: border_text(*m[f'border{q}']) for m in magmas if f'border{q}' in m})
    for slug, name, rows, key, drop in [
            ('small-semigroups', 'semigroups', semigroups, 'semigroup', ()),
            ('small-monoids', 'monoids', monoids, 'monoid', ('unital',)),
            ('small-inverse-semigroups', 'inverse-semigroups', inverse, 'semigroup', ('inverse',))]:
        folder = out / slug
        folder.mkdir(parents=True, exist_ok=True)
        flags = [f for f in ('commutative', 'unital', 'idempotent', 'inverse', 'group', 'self_dual')
                 if f not in drop]
        for q in (2, 3):
            header = [key, 'order', 'table', 'orbit_size'] + flags + [
                'semisimple', 'tr', 'tr_lower', 'tr_upper', 'br_lower', 'br_upper']
            body = [[r['id'], r['order'], r['table'], r['orbit_size']] + [yes(r[f]) for f in flags]
                    + [yes(r[f'semisimple{q}'])] + rank_cells(*r[f'tr{q}']) + list(r[f'br{q}'])
                    for r in rows]
            write(folder / f'census-{name}-f{q}.csv.gz', header, body)
            write_decompositions(folder / f'decompositions-{name}-f{q}.json.gz',
                                 {r['id']: term_text(r[f'terms{q}']) for r in rows})


CENSUS_FILES = [('small-magmas', 'magmas', 'magma', 'tr'),
                ('small-semigroups', 'semigroups', 'semigroup', 'tr_upper'),
                ('small-monoids', 'monoids', 'monoid', 'tr_upper'),
                ('small-inverse-semigroups', 'inverse-semigroups', 'semigroup', 'tr_upper')]


def verify(families):
    """Re-check every stored decomposition against the structure tensor of the table of its row:
    the terms sum to the tensor over the field, and their number is the row's rank or upper bound."""
    ok = True
    for slug, name, key, column in CENSUS_FILES:
        folder = families / slug
        for q in (2, 3):
            with gzip.open(folder / f'census-{name}-f{q}.csv.gz', 'rt', newline='') as fh:
                rows = list(csv.DictReader(fh))
            with gzip.open(folder / f'decompositions-{name}-f{q}.json.gz', 'rt') as fh:
                decompositions = json.load(fh)
            bad = 0
            for r in rows:
                table = from_text(r['magma'] if name == 'magmas' else r['table'])
                T = magma_tensor(table)
                terms = [tuple(np.array([int(ch) for ch in f], dtype=np.int64) for f in t)
                         for t in decompositions[r[key]]]
                if len(terms) != int(r[column]) or not check_terms(T, terms, q) or \
                        any(len(f) != len(table) for t in terms for f in t):
                    bad += 1
            print(f'{slug} over F_{q}: {len(rows)} decompositions checked, {bad} failed')
            ok = ok and bad == 0 and len(decompositions) == len(rows)
            if name == 'magmas':
                with gzip.open(folder / f'border-decompositions-magmas-f{q}.json.gz', 'rt') as fh:
                    borders = json.load(fh)
                need = [r for r in rows if int(r['br']) == 4 and int(r['tr']) >= 5]
                bad = 0
                for r in need:
                    entry = borders.get(r['magma'])
                    if entry is None or len(entry['terms']) != 4:
                        bad += 1
                        continue
                    F = gf_field(entry['field'])
                    cert = dict(h=entry['h'], terms=[tuple(tuple(np.array([int(ch) for ch in v], dtype=np.int64)
                                                                 for v in f) for f in t) for t in entry['terms']])
                    if not border_check(F, magma_tensor(from_text(r['magma'])), cert):
                        bad += 1
                print(f'{slug} over F_{q}: {len(need)} border decompositions of length 4 checked, {bad} failed')
                ok = ok and bad == 0 and len(borders) == len(need)
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--smallsemi-root', help='GAP root directory with pkg/smallsemi')
    parser.add_argument('--check', action='store_true',
                        help='only re-check the stored decompositions of the four censuses in --out')
    parser.add_argument('--gap', default='gap')
    parser.add_argument('--jobs', type=int, default=8)
    parser.add_argument('--database', type=Path, default=DATABASE,
                        help='root folder of the database (by default the one holding this program)')
    parser.add_argument('--out', type=Path, help='folder of the family folders (by default DATABASE/families)')
    args = parser.parse_args()
    sys.path.insert(0, str(args.database))
    args.out = args.out or args.database / 'families'
    if args.check:
        sys.exit(0 if verify(args.out) else 1)
    if not args.smallsemi_root:
        parser.error('--smallsemi-root is required to compute the censuses')
    magmas = magma_census(args.jobs)
    tables = sorted(smallsemi_tables(args.gap, args.smallsemi_root))
    rows = semigroup_rows(tables, magmas, args.jobs)
    semigroups = [r for r in rows if r['order'] <= 5]
    monoids = [r for r in rows if r['unital'] and r['order'] <= 6]
    inverse = [r for r in rows if r['inverse'] and r['order'] <= 7]
    check(magmas, semigroups, monoids, inverse)
    write_all(args.out, magmas, semigroups, monoids, inverse)
    for name, rs in (('semigroups', semigroups), ('monoids', monoids), ('inverse', inverse)):
        for q in (2, 3):
            exact = sum(r[f'tr{q}'][0] == r[f'tr{q}'][1] for r in rs)
            print(f'{name} over F_{q}: {len(rs)} rows, tensor rank exact in {exact}')


if __name__ == '__main__':
    main()
