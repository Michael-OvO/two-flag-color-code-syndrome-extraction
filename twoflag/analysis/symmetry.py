"""Symmetries of the schedule space and of the valid sets.

Actions on schedules ``(pi, P)``
  * **relabelling** ``sigma in S_8`` of the local indices: ``(sigma o pi, P)``;
    the local toll table becomes ``kappa(sigma^{-1} E)``;
  * **time reversal**: ``(reverse(pi), reverse(P))``;
  * the flag-label swap is already quotiented out by the canonical placements.

What is computed (every number is pinned in ``tests/analysis/test_symmetry.py``
and written to ``analysis_summary.json`` by :mod:`twoflag.analysis.make_figures`)
  * :func:`validity_stabilizer`: the exact group ``L_d`` of relabellings that
    map the valid set onto itself;
  * :func:`profile_permuting_group`: the relabellings that permute the danger
    profiles of the blocks.  Validity is the conjunction of the per-block
    conditions (:mod:`twoflag.analysis.structure`), so each of them preserves
    validity.  ``L_d`` can be larger, because some block conditions are
    redundant;
  * :class:`AutomorphismSearch`: the permutation automorphisms of the code,
    the subgroup that permutes the weight-8 generators, and the relabellings
    of a block they induce.  For d >= 7 they induce only the identity of
    ``L_d`` uniformly on all blocks: the other validity symmetries do not come
    from the geometry of the code;
  * :func:`dihedral_group`: the symmetry group D8 of the octagon;
  * :func:`orbits`: the orbits of the valid schedules under ``L_d`` and reversal;
  * :func:`toll_classes`: the valid schedules grouped by closed toll table
    (the verdict depends only on it), the class sizes and the ``L_d`` orbits
    of the classes.  Every class has a multiple of 48 schedules and every
    orbit a multiple of 8 classes, which accounts for all but one factor 2 of
    the divisibility of the valid counts by 256; no group of order 256 acts
    freely.
"""
from __future__ import annotations

import itertools
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import reduce
from math import gcd

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from ..codes import ColorCode
from ..schedule import N_DATA, N_PERMS, all_placements, placement_id, reverse_placement
from .common import (N_PATTERNS, N_PLACEMENTS, OCTAGON_CYCLE, PERMS, all_pattern_actions, base_tables,
                     closed_base_tables, danger_profiles, load_valid, local_tables, pattern_action, perm_rank,
                     valid_matrix)

Permutation = tuple[int, ...]
IDENTITY: Permutation = tuple(range(N_DATA))


def _as_tuple(perm) -> Permutation:
    return tuple(int(x) for x in perm)


# ===================================================================== group helpers
def rank_map(sigma) -> np.ndarray:
    """``out[r] = rank(sigma o PERMS[r])``: the action of a relabelling on Lehmer ranks."""
    return perm_rank(np.asarray(sigma, dtype=np.int64)[PERMS])


def reversal_maps() -> tuple[np.ndarray, np.ndarray]:
    """``(placement map, rank map)`` of time reversal."""
    placement_map = np.array([placement_id(reverse_placement(p)) for p in all_placements()], dtype=np.int64)
    return placement_map, perm_rank(PERMS[:, ::-1])


def generate_group(gens: list[Permutation]) -> list[Permutation]:
    """Closure of a set of permutations of 0..7 under composition, sorted."""
    seen = {IDENTITY}
    frontier = [IDENTITY]
    while frontier:
        new = []
        for g in frontier:
            for h in gens:
                product = tuple(h[i] for i in g)
                if product not in seen:
                    seen.add(product)
                    new.append(product)
        frontier = new
    return sorted(seen)


def generators(group) -> list[Permutation]:
    """A small generating set of a permutation group (greedy)."""
    gens: list[Permutation] = []
    span = {IDENTITY}
    for g in group:
        if g not in span:
            gens.append(g)
            span = set(generate_group(gens))
            if len(span) == len(group):
                break
    return gens


def label_orbits(group) -> list[list[int]]:
    """Orbits of a permutation group on the 8 local labels."""
    seen: set[int] = set()
    out = []
    for label in range(N_DATA):
        if label not in seen:
            orbit = sorted({g[label] for g in group})
            seen |= set(orbit)
            out.append(orbit)
    return out


def dihedral_group(cycle=OCTAGON_CYCLE) -> list[Permutation]:
    """D8 acting on local labels: rotations and reflections of the octagon ``cycle``."""
    position = {label: k for k, label in enumerate(cycle)}
    rotation = tuple(cycle[(position[i] + 1) % N_DATA] for i in range(N_DATA))
    reflection = tuple(cycle[(-position[i]) % N_DATA] for i in range(N_DATA))
    return generate_group([rotation, reflection])


# ===================================================================== validity stabilizer
#: Number of valid orders of one placement on which candidate relabellings are tried first.
PROBE_ORDERS = 64


def validity_stabilizer(d: int) -> list[Permutation]:
    """All sigma in S_8 with ``(sigma o pi, P)`` valid iff ``(pi, P)`` valid, sorted.

    The result is exact:

    1. *Candidates.*  A stabilizer element maps a valid schedule ``(pi_0, P)``
       to a valid schedule ``(pi_1, P)``, so it equals ``pi_1 o pi_0^{-1}``
       for a valid order ``pi_1`` of ``P``.  ``P`` is the placement with the
       fewest valid orders and ``pi_0`` its first one.
    2. *Rejection.*  A candidate that sends one of the first
       :data:`PROBE_ORDERS` valid orders of ``P`` to an invalid order is not in
       the stabilizer.
    3. *Confirmation.*  A remaining candidate is in the stabilizer iff it maps
       every valid schedule to a valid one (an injective map of a finite set
       into itself is onto).  The stabilizer is a group, so a product of
       confirmed elements needs no test of its own.
    """
    valid = valid_matrix(d)
    placement_ids, ranks = load_valid(d)
    orders_per_placement = valid.sum(axis=1)
    sparsest = int(np.argmin(np.where(orders_per_placement > 0, orders_per_placement, N_PERMS + 1)))
    orders = PERMS[np.flatnonzero(valid[sparsest])].astype(np.int64)
    candidates = orders[:, np.argsort(orders[0])]  # candidates[j] = orders[j] o orders[0]^{-1}
    probe_images = candidates[:, orders[:PROBE_ORDERS]]  # [j, i] = candidates[j] o orders[i]
    survives_probe = valid[sparsest, perm_rank(probe_images)].all(axis=1)

    confirmed: list[Permutation] = []
    stabilizer = {IDENTITY}
    for sigma in map(_as_tuple, candidates[survives_probe]):
        if sigma not in stabilizer and valid[placement_ids, rank_map(sigma)[ranks]].all():
            confirmed.append(sigma)
            stabilizer = set(generate_group(confirmed))
    return sorted(stabilizer)


# ===================================================================== symmetries of danger profiles
def profile_automorphisms(profile: np.ndarray) -> list[Permutation]:
    """All sigma with ``profile(sigma E) = profile(E)`` for every E, in rank order."""
    fixes_profile = (profile[all_pattern_actions()] == profile).all(axis=1)
    return [_as_tuple(PERMS[r]) for r in np.flatnonzero(fixes_profile)]


def profile_automorphism_groups(d: int) -> list[list[Permutation]]:
    """Per block, the group of relabellings that fix the block's danger profile."""
    return [profile_automorphisms(profile) for profile in danger_profiles(d)]


def profile_permuting_group(d: int) -> list[Permutation]:
    """All sigma that permute the danger profiles: ``{m_b o sigma}`` = ``{m_b}`` as multisets over the blocks."""
    profiles = danger_profiles(d)
    distinct = np.unique(profiles, axis=0)
    # occurrences[u, r] = number of blocks b with m_b o PERMS[r] equal to the u-th distinct profile
    occurrences = np.zeros((len(distinct), N_PERMS), dtype=np.int64)
    for profile in profiles:
        relabelled = profile[all_pattern_actions()]  # row r = m_b o PERMS[r]
        for u, target in enumerate(distinct):
            occurrences[u] += (relabelled == target).all(axis=1)
    # Two multisets are equal iff every distinct element occurs equally often in both.
    permutes = (occurrences == occurrences[:, :1]).all(axis=0)  # rank 0 is the identity
    return [_as_tuple(PERMS[r]) for r in np.flatnonzero(permutes)]


# ===================================================================== code automorphisms
def rowspace(code: ColorCode) -> np.ndarray:
    """All stabilizer-group elements (X part) as uint64 bitmasks."""
    pivots: dict[int, int] = {}  # highest bit -> basis vector
    for vector in code.check_masks:
        for high_bit in sorted(pivots, reverse=True):
            if vector >> high_bit & 1:
                vector ^= pivots[high_bit]
        if vector:
            pivots[vector.bit_length() - 1] = vector
    span = np.zeros(1, dtype=np.uint64)
    for basis_vector in pivots.values():
        span = np.concatenate([span, span ^ np.uint64(basis_vector)])
    return span


def point_orbit(point: int, permutations) -> set[int]:
    """The orbit of ``point`` under the group generated by ``permutations``."""
    orbit = {point}
    frontier = [point]
    while frontier:
        x = frontier.pop()
        for g in permutations:
            if g[x] not in orbit:
                orbit.add(g[x])
                frontier.append(g[x])
    return orbit


def _nonzero_submasks(mask: int):
    sub = mask
    while sub:
        yield sub
        sub = (sub - 1) & mask


def _merge_maps(maps) -> dict[int, int] | None:
    """The union of partial maps, or None if two of them disagree on a qubit."""
    merged: dict[int, int] = {}
    for partial_map in maps:
        for q, x in partial_map.items():
            if merged.setdefault(q, x) != x:
                return None
    return merged


class _PartialMap:
    """An injective partial map of the qubits, kept together with the image of every word under it."""

    def __init__(self, n: int, words_through: list[list[int]], allowed_images: list[set[int]]):
        self.image = [-1] * n  # qubit -> image, -1 if unassigned
        self._taken = [False] * n
        self._word_image = [0] * len(allowed_images)
        self._words_through = words_through
        self._allowed_images = allowed_images

    def assign(self, q: int, x: int) -> bool:
        """Map q to x.  False, leaving the map unchanged, if x is taken or a word through q gets a forbidden image."""
        if self._taken[x]:
            return False
        bit = 1 << x
        words = self._words_through[q]
        for position, word in enumerate(words):
            self._word_image[word] |= bit
            if self._word_image[word] not in self._allowed_images[word]:
                for touched in words[:position + 1]:
                    self._word_image[touched] ^= bit
                return False
        self.image[q] = x
        self._taken[x] = True
        return True

    def unassign(self, q: int) -> None:
        bit = 1 << self.image[q]
        for word in self._words_through[q]:
            self._word_image[word] ^= bit
        self._taken[self.image[q]] = False
        self.image[q] = -1


class AutomorphismSearch:
    """Backtracking search for the qubit permutations that preserve the stabilizer group.

    The stabilizer group is generated by its elements of weight 4 and 8 (the
    *words*), so a permutation preserves the group iff it maps the set of
    words onto itself.  The logical class (all-ones) is invariant under every
    permutation, so nothing else is needed.

    The *class* of a word is its weight and whether it is marked; a word may
    only map to a word of its class.  Marking the weight-8 generators
    (:meth:`preserving_blocks`) restricts the search to automorphisms that
    permute the octagons.

    The search maps one qubit at a time and backtracks as soon as the partial
    image of a word is not part of any word of its class.
    """

    def __init__(self, code: ColorCode, marked=()):
        self.code = code
        self.n = code.n
        elements = rowspace(code)
        weights = np.bitwise_count(elements)
        words = [int(x) for x in elements[(weights == 4) | (weights == 8)]]
        marked = frozenset(int(m) for m in marked)

        def word_class(word):
            return word.bit_count(), word in marked

        parts_of_class: dict[tuple[int, bool], set[int]] = defaultdict(set)
        for word in words:
            parts_of_class[word_class(word)].update(_nonzero_submasks(word))
        self._allowed_images = [parts_of_class[word_class(word)] for word in words]
        self._words_through = [[i for i, word in enumerate(words) if word >> q & 1] for q in range(self.n)]
        membership = np.array([[word >> q & 1 for q in range(self.n)] for word in words])
        self._shared_words = membership.T @ membership  # [p, q] = number of words containing both p and q

    @classmethod
    def preserving_blocks(cls, code: ColorCode) -> "AutomorphismSearch":
        """Search restricted to automorphisms that permute the weight-8 generators."""
        return cls(code, marked=[code.check_masks[row] for row in code.weight8])

    def extend(self, partial_map: dict[int, int]) -> Permutation | None:
        """One automorphism extending ``partial_map`` (qubit -> qubit), or None if there is none."""
        mapping = _PartialMap(self.n, self._words_through, self._allowed_images)
        if not all(mapping.assign(q, x) for q, x in partial_map.items()):
            return None
        return tuple(mapping.image) if self._complete(mapping, self._search_order(list(partial_map)), 0) else None

    def _search_order(self, placed: list[int]) -> list[int]:
        """The unplaced qubits, most constrained first: each shares the most words with the qubits before it."""
        score = self._shared_words[:, placed].sum(axis=1)
        remaining = [q for q in range(self.n) if q not in placed]
        order = []
        while remaining:
            q = max(remaining, key=score.__getitem__)
            remaining.remove(q)
            order.append(q)
            score = score + self._shared_words[:, q]
        return order

    def _complete(self, mapping: _PartialMap, order: list[int], depth: int) -> bool:
        """Assign ``order[depth:]`` so that the map becomes an automorphism; False (map unchanged) if impossible."""
        if depth == len(order):
            return True
        q = order[depth]
        for x in range(self.n):
            if mapping.assign(q, x):
                if self._complete(mapping, order, depth + 1):
                    return True
                mapping.unassign(q)
        return False

    def order(self) -> int:
        """The group order, by orbit-stabilizer along the base 0, 1, ..., n-1.

        With ``G_b`` the automorphisms that fix the qubits ``0..b-1``, the
        order is the product over b of the size of the orbit of b under
        ``G_b``.  A qubit x lies in that orbit iff some automorphism fixes
        ``0..b-1`` and maps b to x, which :meth:`extend` decides.

        The levels are visited from the last base point to the first, so every
        automorphism found so far lies in ``G_b``.  The orbit of b under the
        found ones is part of the true orbit, and when x is not in the true
        orbit neither is any image of x under them, so one search settles a
        whole orbit of the found automorphisms.
        """
        found: list[Permutation] = []
        total = 1
        for b in reversed(range(self.n)):
            fixed = {q: q for q in range(b)}
            orbit = {b}
            outside: set[int] = set()
            for x in range(b + 1, self.n):
                if x in orbit or x in outside:
                    continue
                automorphism = self.extend({**fixed, b: x})
                if automorphism is None:
                    outside |= point_orbit(x, found)
                else:
                    found.append(automorphism)
                    orbit = point_orbit(b, found)
            total *= len(orbit)
        return total

    def induced_block_group(self, block: int, candidates) -> list[Permutation]:
        """The candidates sigma for which some automorphism maps qubit i of the block to its qubit sigma[i]."""
        support = self.code.checks[self.code.weight8[block]]
        return [sigma for sigma in candidates
                if self.extend({support[i]: support[sigma[i]] for i in range(N_DATA)}) is not None]

    def realizes_uniform(self, sigma) -> bool:
        """True iff some automorphism maps every block onto a block with the same local relabelling sigma."""
        blocks = [self.code.checks[row] for row in self.code.weight8]
        for target_blocks in itertools.permutations(blocks):
            partial_map = _merge_maps({support[i]: target[sigma[i]] for i in range(N_DATA)}
                                      for support, target in zip(blocks, target_blocks))
            if partial_map is not None and self.extend(partial_map) is not None:
                return True
        return False


# ===================================================================== orbits
def orbits(d: int, group, include_reversal: bool = True) -> dict:
    """Orbits of the valid schedules under the relabellings ``group`` (and time reversal)."""
    placement_ids, ranks = load_valid(d)
    n = len(placement_ids)
    position = -np.ones(N_PLACEMENTS * N_PERMS, dtype=np.int64)  # schedule number -> index in the valid list
    position[placement_ids * N_PERMS + ranks] = np.arange(n)
    images = []
    if include_reversal:
        reversed_placement, reversed_rank = reversal_maps()
        images.append(position[reversed_placement[placement_ids] * N_PERMS + reversed_rank[ranks]])
    for sigma in generators(list(group)):
        images.append(position[placement_ids * N_PERMS + rank_map(sigma)[ranks]])
    targets = np.concatenate(images)
    if (targets < 0).any():
        raise AssertionError("group does not preserve the valid set")
    sources = np.tile(np.arange(n), len(images))
    graph = coo_matrix((np.ones(len(sources)), (sources, targets)), shape=(n, n))
    n_orbits, orbit_of = connected_components(graph, directed=False)
    size_hist = Counter(Counter(orbit_of.tolist()).values())
    return {"n_orbits": int(n_orbits), "orbit_size_hist": dict(sorted(size_hist.items()))}


# ===================================================================== toll classes
@dataclass
class TollClasses:
    """Valid schedules grouped by their local closed toll table."""

    d: int
    n_valid: int
    n_raw_tables: int  # distinct capped kappa tables (the finest invariant)
    n_classes: int  # distinct closed tables (the verdict depends only on these)
    multiplicity_hist: dict[int, int]  # schedules per class -> number of classes
    gcd_multiplicity: int
    n_orbits: int  # classes modulo the group
    orbit_size_hist: dict[int, int]


def _distinct_rows(tables: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """``(distinct rows, number of occurrences of each)`` of an ``(N, 256)`` uint8 array."""
    row_type = np.dtype((np.void, N_PATTERNS))
    keys, counts = np.unique(tables.view(row_type).ravel(), return_counts=True)
    return np.frombuffer(keys.tobytes(), dtype=np.uint8).reshape(-1, N_PATTERNS), counts


def _orbit_sizes(tables: np.ndarray, group) -> list[int]:
    """Sizes of the orbits of the given distinct local tables under the relabellings ``group``."""
    index = {table.tobytes(): i for i, table in enumerate(tables)}
    actions = [pattern_action(sigma) for sigma in group]
    assigned = np.zeros(len(tables), dtype=bool)
    sizes = []
    for i, table in enumerate(tables):
        if assigned[i]:
            continue
        orbit = set()
        for action in actions:
            relabelled = np.empty(N_PATTERNS, dtype=np.uint8)
            relabelled[action] = table  # the table of the relabelled schedule: t(sigma E) = table(E)
            orbit.add(index[relabelled.tobytes()])
        assigned[list(orbit)] = True
        sizes.append(len(orbit))
    return sizes


def toll_classes(d: int, group=None) -> TollClasses:
    """Distinct (raw and closed) local toll tables among the valid schedules, and their orbits.

    ``group`` defaults to the validity stabilizer ``L_d``.
    """
    placement_ids, ranks = load_valid(d)
    n_raw_tables = len(_distinct_rows(local_tables(np.minimum(base_tables(), d), placement_ids, ranks))[0])
    classes, multiplicities = _distinct_rows(local_tables(closed_base_tables(), placement_ids, ranks))
    orbit_sizes = _orbit_sizes(classes, validity_stabilizer(d) if group is None else group)
    return TollClasses(d=d, n_valid=len(placement_ids), n_raw_tables=n_raw_tables, n_classes=len(classes),
                       multiplicity_hist=dict(sorted(Counter(multiplicities.tolist()).items())),
                       gcd_multiplicity=reduce(gcd, multiplicities.tolist()), n_orbits=len(orbit_sizes),
                       orbit_size_hist=dict(sorted(Counter(orbit_sizes).items())))
