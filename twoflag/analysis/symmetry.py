"""Symmetries of the schedule space and of the valid sets.

Actions on schedules ``(pi, P)``
  * **relabelling** ``sigma in S_8`` of the local indices: ``(sigma o pi, P)``;
    the local toll table becomes ``kappa(sigma^{-1} E)``;
  * **time reversal** ``R``: ``(reverse(pi), reverse(P))``;
  * **flag-label swap**: already quotiented out by the canonical placements.

Results computed here (see :func:`summary`)
  * :func:`validity_stabilizer`: the exact group ``L_d`` of relabellings that
    map the valid set onto itself (computed from the sweep results);
  * :func:`profile_group`: relabellings that permute the per-block danger
    profiles ``m_d^b``; because validity is exactly the conjunction of the
    per-block conditions (:mod:`twoflag.analysis.structure`), every element of
    this group preserves validity;
  * :class:`AutSearch`: permutation automorphisms of the code (qubit
    permutations preserving the stabilizer group, hence the logical class), the
    subgroup preserving the set of weight-8 generators, and which relabellings
    of a block they induce;
  * :func:`dihedral_group`: the symmetry group D8 of the octagon in the cyclic
    order :data:`OCTAGON_CYCLE`;
  * :func:`orbits`: orbits of valid schedules under ``<L_d, R>``;
  * :func:`toll_classes`: classes of valid schedules with the same data-closed
    toll table (the verdict depends only on it), their multiplicities and
    their ``L_d`` orbits, which explain the factorisation of the counts.

Results (tests/analysis/test_symmetry.py; the full set is written by make_figures)
  * ``|L_5| = 720 = S_5 x S_3`` on the label blocks {0,1,2,4,6} | {3,5,7};
    ``|L_7| = 8`` (orbits {0,1} {2,4} {3,5} {6} {7}); ``|L_9| = 32`` (orbits
    {0,1} {2,3,4,5} {6,7}).  Each equals the group permuting the danger
    profiles of an irredundant set of block conditions (D5: the boundary
    block; D7: interior block 0 + one boundary block; D9: interior blocks 0
    and 1).  The profile group of *all* six D9 blocks has order 8 only.
  * D8 of the octagon meets L_d in {id, one reflection} (d = 5, 9) or {id} (d = 7).
  * Orbits of valid schedules under <L_d, R>: 552 (all of size 1440), 1104
    (all of size 16), 232 (8 of size 32, 224 of size 64).
  * Code automorphisms: |Aut| = 322,560 (D5; = |AGL(4,2)|), 1,486,356,480
    (D7); preserving the weight-8 generators: 2880 (D5), 6912 (D7).  They
    induce all 720 elements of L_5, but at d = 7, 9 only the identity of
    L_d is induced uniformly on all blocks: the extra validity symmetries are
    emergent, not geometric.
  * Toll classes: distinct capped tables among valid schedules 524,520 /
    12,336 / 10,048; distinct data-closed tables 7,920 / 224 / 160, every one
    realised by 48 k schedules (k in {1, 2, 5, 18}); they form 14 / 28 / 9
    orbits under L_d.  Hence 2^4 | count via the multiplicity 48 = 3 * 2^4,
    2^3 via orbit sizes (all multiples of 8), and one final factor 2 is
    arithmetic (the weighted orbit counts 2070 / 46 / 38 are even): there is
    no free group action of order 256.
"""
from __future__ import annotations

import itertools
from collections import Counter
from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from ..codes import ColorCode, get_code
from ..schedule import all_placements, placement_id, reverse_placement
from .common import (N_PERMS, OCTAGON_CYCLE, PERMS, closed_base_tables, danger_profiles,
                     load_valid, local_tables, pattern_action, perm_rank, valid_matrix)


# ===================================================================== group helpers
def rank_map(sigma) -> np.ndarray:
    """``out[r] = rank(sigma o PERMS[r])``: the action of a relabelling on Lehmer ranks."""
    s = np.asarray(sigma, dtype=np.int64)
    return perm_rank(s[PERMS.astype(np.int64)])


def reversal_maps() -> tuple[np.ndarray, np.ndarray]:
    """``(placement map, rank map)`` of time reversal."""
    pl = all_placements()
    rev_p = np.array([placement_id(reverse_placement(s)) for s in pl], dtype=np.int64)
    rev_r = perm_rank(PERMS[:, ::-1].astype(np.int64))
    return rev_p, rev_r


def generate_group(gens: list[tuple[int, ...]]) -> list[tuple[int, ...]]:
    """Closure of a set of permutations of 0..7 under composition."""
    ident = tuple(range(8))
    seen = {ident}
    frontier = [ident]
    while frontier:
        nxt = []
        for g in frontier:
            for h in gens:
                x = tuple(h[i] for i in g)
                if x not in seen:
                    seen.add(x)
                    nxt.append(x)
        frontier = nxt
    return sorted(seen)


def generators(group) -> list[tuple[int, ...]]:
    """A small generating set of a permutation group (greedy)."""
    gens: list[tuple[int, ...]] = []
    span = {tuple(range(8))}
    for g in group:
        if g not in span:
            gens.append(g)
            span = set(generate_group(gens))
            if len(span) == len(group):
                break
    return gens


def label_orbits(group) -> list[list[int]]:
    """Orbits of a permutation group on the 8 local labels."""
    seen, out = set(), []
    for i in range(8):
        if i in seen:
            continue
        orb = sorted({g[i] for g in group})
        seen |= set(orb)
        out.append(orb)
    return out


def dihedral_group(cycle=OCTAGON_CYCLE) -> list[tuple[int, ...]]:
    """D8 acting on local labels: rotations and reflections of the octagon ``cycle``."""
    pos = {lab: k for k, lab in enumerate(cycle)}
    rot = tuple(cycle[(pos[i] + 1) % 8] for i in range(8))
    ref = tuple(cycle[(-pos[i]) % 8] for i in range(8))
    return generate_group([rot, ref])


# ===================================================================== validity stabilizer
def validity_stabilizer(d: int, V: np.ndarray | None = None) -> list[tuple[int, ...]]:
    """All sigma in S_8 with ``(sigma o pi, P)`` valid iff ``(pi, P)`` valid (exact).

    Candidates are ``pi_1 o pi_0^{-1}`` for a fixed valid ``pi_0`` of the
    placement with the fewest valid orders; each is tested on every valid
    schedule (a bijection mapping the finite valid set into itself is onto).
    """
    if V is None:
        V = valid_matrix(d)
    pids, ranks = load_valid(d)
    sizes = np.where(V.any(axis=1), V.sum(axis=1), N_PERMS + 1)
    p0 = int(np.argmin(sizes))
    idx = np.flatnonzero(V[p0])
    inv0 = np.argsort(PERMS[idx[0]].astype(np.int64))
    out = []
    for j in idx:
        sigma = PERMS[j].astype(np.int64)[inv0]
        if V[pids, rank_map(sigma)[ranks]].all():
            out.append(tuple(int(x) for x in sigma))
    return sorted(out)


def profile_group(d: int, per_block: bool = False):
    """Relabellings sigma with ``{m_b o sigma} = {m_b}`` as a multiset over blocks.

    With ``per_block`` return instead the list (one per block) of groups
    ``Aut(m_b) = {sigma : m_b(sigma E) = m_b(E)}``.
    """
    profiles = danger_profiles(d)
    acts = np.array([pattern_action(p) for p in PERMS])  # (40320, 256)
    if per_block:
        return [[tuple(int(x) for x in PERMS[j]) for j in np.flatnonzero((m[acts] == m).all(axis=1))]
                for m in profiles]
    canon = sorted(m.tobytes() for m in profiles)
    out = []
    for j in range(N_PERMS):
        if sorted(m[acts[j]].tobytes() for m in profiles) == canon:
            out.append(tuple(int(x) for x in PERMS[j]))
    return out


# ===================================================================== code automorphisms
def rowspace(code: ColorCode) -> np.ndarray:
    """All stabilizer-group elements (X part) as uint64 bitmasks."""
    piv: dict[int, int] = {}
    for v in code.check_masks:
        for h in sorted(piv, reverse=True):
            if v >> h & 1:
                v ^= piv[h]
        if v:
            piv[v.bit_length() - 1] = v
    out = np.zeros(1, dtype=np.uint64)
    for b in piv.values():
        out = np.concatenate([out, out ^ np.uint64(b)])
    return out


class AutSearch:
    """Backtracking search for qubit permutations preserving the stabilizer group.

    The stabilizer group is generated by weight-4 and weight-8 elements, so a
    permutation preserves it iff it maps the set W of weight-4 and weight-8
    stabilizer elements onto itself.  The search assigns qubit images one at a
    time and prunes as soon as the partial image of some word of W is not a
    subset of a word of W of the same weight (and the same *mark*: marked words,
    e.g. the weight-8 generators, must map to marked words).  The logical class
    (all-ones) is invariant under every permutation, so nothing else is needed.
    """

    def __init__(self, code: ColorCode, marked=()):
        self.code = code
        self.n = code.n
        rs = rowspace(code)
        w = np.bitwise_count(rs)
        self.words = [int(x) for x in rs[(w == 4) | (w == 8)]]
        self.marked = frozenset(int(m) for m in marked)
        self._subsets: set[tuple[int, int, bool]] = set()
        for x in self.words:
            bits = [q for q in range(self.n) if x >> q & 1]
            tag = x in self.marked
            for m in range(1, 1 << len(bits)):
                s = 0
                for i, q in enumerate(bits):
                    if m >> i & 1:
                        s |= 1 << q
                self._subsets.add((s, len(bits), tag))
        self._words_of = [[x for x in self.words if x >> q & 1] for q in range(self.n)]

    @classmethod
    def preserving_blocks(cls, code: ColorCode) -> "AutSearch":
        """Search restricted to automorphisms that permute the weight-8 generators."""
        return cls(code, marked=[code.check_masks[r] for r in code.weight8])

    def _consistent(self, img: list[int], q: int) -> bool:
        for x in self._words_of[q]:
            s = 0
            y = x
            while y:
                p = (y & -y).bit_length() - 1
                y &= y - 1
                if img[p] >= 0:
                    s |= 1 << img[p]
            if (s, x.bit_count(), x in self.marked) not in self._subsets:
                return False
        return True

    def extend(self, fixed: dict[int, int]) -> tuple[int, ...] | None:
        """One automorphism extending the partial map ``fixed`` (qubit -> qubit), or None."""
        n = self.n
        if len(set(fixed.values())) != len(fixed):
            return None
        img = [-1] * n
        used = [False] * n
        for a, b in fixed.items():
            img[a] = b
            used[b] = True
        if not all(self._consistent(img, q) for q in fixed):
            return None
        order, assigned = [], set(fixed)
        rest = [q for q in range(n) if q not in fixed]
        while rest:  # most constrained qubit next
            q = max(rest, key=lambda q: sum(1 for x in self._words_of[q] for p in assigned if x >> p & 1))
            rest.remove(q)
            order.append(q)
            assigned.add(q)

        def rec(i: int) -> bool:
            if i == len(order):
                return True
            q = order[i]
            for x in range(n):
                if used[x]:
                    continue
                img[q] = x
                used[x] = True
                if self._consistent(img, q) and rec(i + 1):
                    return True
                img[q] = -1
                used[x] = False
            return False

        return tuple(img) if rec(0) else None

    def order(self) -> int:
        """Group order by orbit-stabilizer along the base 0, 1, ..., n-1."""
        total, fixed = 1, {}
        for b in range(self.n):
            orbit = [x for x in range(self.n) if x not in fixed.values() and self.extend({**fixed, b: x})]
            total *= len(orbit)
            fixed[b] = b
        return total

    def induced_block_group(self, block: int, candidates) -> list[tuple[int, ...]]:
        """Relabellings sigma of weight-8 block ``block`` induced by automorphisms fixing that block."""
        sup = self.code.checks[self.code.weight8[block]]
        return [s for s in candidates if self.extend({sup[i]: sup[s[i]] for i in range(8)}) is not None]

    def realizes_uniform(self, sigma) -> bool:
        """True iff some automorphism maps every block b to a block b' with local relabelling sigma."""
        blocks = [self.code.checks[r] for r in self.code.weight8]
        for beta in itertools.permutations(range(len(blocks))):
            fx: dict[int, int] = {}
            ok = True
            for b, sup in enumerate(blocks):
                for i in range(8):
                    q, x = sup[i], blocks[beta[b]][sigma[i]]
                    if fx.setdefault(q, x) != x:
                        ok = False
                        break
                if not ok:
                    break
            if ok and self.extend(fx) is not None:
                return True
        return False


# ===================================================================== orbits
def orbits(d: int, group, include_reversal: bool = True) -> dict:
    """Orbits of the valid schedules under the relabellings ``group`` (and reversal)."""
    V = valid_matrix(d)
    pids, ranks = load_valid(d)
    n = len(pids)
    pos = -np.ones(V.size, dtype=np.int64)
    flat = pids * N_PERMS + ranks
    pos[flat] = np.arange(n)
    targets = []
    if include_reversal:
        rev_p, rev_r = reversal_maps()
        targets.append(pos[rev_p[pids] * N_PERMS + rev_r[ranks]])
    for sigma in generators(list(group)):
        targets.append(pos[pids * N_PERMS + rank_map(sigma)[ranks]])
    tgt = np.concatenate(targets)
    if (tgt < 0).any():
        raise AssertionError("group does not preserve the valid set")
    src = np.tile(np.arange(n), len(targets))
    k, lab = connected_components(coo_matrix((np.ones(len(src)), (src, tgt)), shape=(n, n)), directed=False)
    sizes = Counter(Counter(lab.tolist()).values())
    return {"n_orbits": int(k), "orbit_size_hist": dict(sorted(sizes.items()))}


# ===================================================================== toll classes
@dataclass
class TollClasses:
    """Valid schedules grouped by their local data-closed toll table."""

    d: int
    n_valid: int
    n_raw_tables: int  # distinct capped kappa tables (finest invariant)
    n_classes: int  # distinct data-closed tables (the verdict depends only on these)
    multiplicity_hist: dict[int, int]  # schedules per class -> number of classes
    gcd_multiplicity: int
    n_orbits: int  # classes modulo L_d
    orbit_size_hist: dict[int, int]


def toll_classes(d: int, group=None) -> TollClasses:
    """Distinct (raw and data-closed) local toll tables among valid schedules and their L_d orbits."""
    from math import gcd
    from functools import reduce

    from .common import base_tables

    pids, ranks = load_valid(d)
    raw = local_tables(np.minimum(base_tables(), d), pids, ranks)
    n_raw = len(np.unique(raw.view(np.dtype((np.void, 256))).ravel()))
    del raw
    loc = local_tables(closed_base_tables(), pids, ranks)
    keys, counts = np.unique(loc.view(np.dtype((np.void, 256))).ravel(), return_counts=True)
    uniq = np.frombuffer(keys.tobytes(), dtype=np.uint8).reshape(-1, 256)
    group = validity_stabilizer(d) if group is None else group
    index = {u.tobytes(): i for i, u in enumerate(uniq)}
    label = -np.ones(len(uniq), dtype=np.int64)
    sizes = []
    acts = [pattern_action(s) for s in group]
    for i in range(len(uniq)):
        if label[i] >= 0:
            continue
        orb = set()
        for a in acts:
            t = np.empty(256, dtype=np.uint8)
            t[a] = uniq[i]  # table of the relabelled schedule: t(sigma E) = u(E)
            orb.add(index[t.tobytes()])
        label[list(orb)] = len(sizes)
        sizes.append(len(orb))
    return TollClasses(d=d, n_valid=len(pids), n_raw_tables=n_raw, n_classes=len(uniq),
                       multiplicity_hist=dict(sorted(Counter(counts.tolist()).items())),
                       gcd_multiplicity=reduce(gcd, counts.tolist()), n_orbits=len(sizes),
                       orbit_size_hist=dict(sorted(Counter(sizes).items())))


def time_automorphism_orders() -> np.ndarray:
    """``|{tau in S_8 : hat_kappa_P(tau T) = hat_kappa_P(T)}|`` for every placement P."""
    acts = np.array([pattern_action(p) for p in PERMS])
    tabs = closed_base_tables()
    uniq, inv = np.unique(tabs, axis=0, return_inverse=True)
    orders = np.array([int((u[acts] == u).all(axis=1).sum()) for u in uniq])
    return orders[inv.ravel()]


# ===================================================================== summary
def summary(distances=(5, 7, 9), code_automorphisms: bool = True) -> dict:
    """Every symmetry number quoted in the analysis (takes about a few minutes)."""
    out: dict = {}
    D8 = set(dihedral_group())
    for d in distances:
        L = validity_stabilizer(d)
        Lset = set(L)
        prof = profile_group(d)
        per_block = profile_group(d, per_block=True)
        common = set.intersection(*(set(g) for g in per_block))
        entry = {
            "validity_stabilizer_order": len(L),
            "validity_stabilizer_label_orbits": label_orbits(L),
            "profile_permuting_group_order": len(prof),
            "profile_permuting_equals_stabilizer": set(prof) == Lset,
            "per_block_profile_aut_orders": [len(g) for g in per_block],
            "common_profile_aut_order": len(common),
            "D8_intersect_stabilizer_order": len(D8 & Lset),
            "D8_intersect_stabilizer": sorted(D8 & Lset),
            "orbits_L_and_reversal": orbits(d, L),
        }
        tc = toll_classes(d, L)
        entry["toll_classes"] = tc.__dict__
        if code_automorphisms:
            code = get_code(d)
            S = AutSearch.preserving_blocks(code)
            entry["block_preserving_automorphism_order"] = S.order() if d <= 7 else None
            entry["induced_block_groups"] = [len(S.induced_block_group(b, g)) for b, g in enumerate(per_block)]
            entry["uniform_relabellings_from_code_automorphisms"] = sum(S.realizes_uniform(s) for s in L)
        out[d] = entry
    return out
