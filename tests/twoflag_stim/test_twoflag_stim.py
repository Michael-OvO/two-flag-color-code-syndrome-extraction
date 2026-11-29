"""Tests for the independent Stim cross-check harness (twoflag_stim).

Run: .venv/bin/python -m pytest tests/twoflag_stim -q
"""
import itertools
import os
import random
import subprocess
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from twoflag_stim.campaign import check_valid_mapping, load_valid  # noqa: E402
from twoflag_stim.circuits import (BARE8, CODES, all_placements, build_circuit,  # noqa: E402
                                   canonical_placement, experiment_a, experiment_b,
                                   experiment_both, legacy_placement, parse_schedule,
                                   validate_schedule)
from twoflag_stim.distance import (_SRC, dem_mechanisms, dem_of, exact_distance,  # noqa: E402
                                   exact_distances, milp_distance, stim_search)
from twoflag_stim.placements import (code_to_tokens, legacy_config, legacy_pair_to_id,  # noqa: E402
                                     lehmer_rank, lehmer_unrank, placement_by_id,
                                     placement_codes, placement_id)

# Known legacy rows (config_index, flag1 gaps, flag2 gaps, twist, pi)
D5_VALID = (1573969, [0, 2], [0, 7], -1, [0, 3, 1, 5, 2, 4, 7, 6])
D7_VALID = (2907270, [0, 3], [0, 7], -1, [0, 6, 7, 2, 3, 1, 4, 5])
A6 = ("d f1s d d d f2s d d d f2e f1e d", [6, 0, 3, 4, 1, 5, 2, 7])  # not in the legacy 714


def dist(c, d):
    return exact_distance(c, d - 1, want_witness=False).distance


# ---------------------------------------------------------------- codes
@pytest.mark.parametrize("d", [3, 5, 7, 9])
def test_code_is_valid_selfdual(d):
    n, sups = CODES[d]
    for a, b in itertools.combinations(sups, 2):
        assert len(set(a) & set(b)) % 2 == 0
    assert n % 2 == 1 and all(len(s) % 2 == 0 for s in sups)
    # rank (n-1)/2 over GF(2)
    rows = [sum(1 << q for q in s) for s in sups]
    basis = []
    for r in rows:
        for b in basis:
            r = min(r, r ^ b)
        if r:
            basis.append(r)
    assert len(basis) == (n - 1) // 2


@pytest.mark.parametrize("d", [3, 5, 7, 9])
def test_code_capacity_distance(d):
    assert dist(build_circuit(d, code_capacity=True), d + 1) == d


# ---------------------------------------------------------------- schedules
def test_placement_space_counts():
    P = all_placements()
    assert len(P) == 954
    singles = [(a, b) for a in range(9) for b in range(a + 1, 9)]
    enc = [(s1, s2, -1) for i, s1 in enumerate(singles) for s2 in singles[i + 1:]]
    enc += [((a, b), (b, c), b) for a in range(9) for b in range(a + 1, 9) for c in range(b + 1, 9)]
    assert len(enc) == 714
    canon = {canonical_placement(legacy_placement(*e)) for e in enc}
    assert len(canon) == 714 and canon <= set(P)
    assert canonical_placement(A6[0]) not in canon


def test_legacy_placement_semantics():
    assert legacy_placement([0, 2], [0, 7], -1) == "f1s f2s d d f1e d d d d d f2e d"
    # touching pair (1,3),(3,5): at gap 3 f1 ends before f2 starts; twisted: f2 starts first
    assert legacy_placement([1, 3], [3, 5], -1) == "d f1s d d f1e f2s d d f2e d d d"
    assert legacy_placement([1, 3], [3, 5], 3) == "d f1s d d f2s f1e d d f2e d d d"
    with pytest.raises(ValueError):
        validate_schedule(parse_schedule("d f1s f1e d d d d d d d"), 8)


# ---------------------------------------------------------------- harness validation
def test_d3_steane_single_flag_distance_3():
    for c in (experiment_a(3), experiment_b(3, R=2), experiment_b(3, R=3),
              experiment_a(3, noise_kind="depolarize")):
        assert dist(c, 3) == 3
    assert stim_search(experiment_a(3)).distance == 3


def test_d3_bare_weight4_gadget_drops_distance():
    assert dist(experiment_a(3, w4_schedule="d d d d"), 3) == 2


@pytest.mark.parametrize("d", [5, 7])
def test_bare_weight8_gadget_drops_distance(d):
    c = experiment_a(d, list(range(8)), BARE8)
    r = exact_distance(c, d - 1)
    assert r.distance < d and len(r.witness) == r.distance


def test_known_d5_valid_row():
    idx, f1, f2, tw, pi = D5_VALID
    pl = legacy_placement(f1, f2, tw)
    for c in (experiment_a(5, pi, pl), experiment_b(5, pi, pl, R=2), experiment_b(5, pi, pl, R=3)):
        assert dist(c, 5) == 5
    assert stim_search(experiment_a(5, pi, pl)).distance == 5
    assert milp_distance(experiment_a(5, pi, pl), want_witness=False).distance == 5
    assert dist(experiment_a(5, pi, pl, noise_kind="depolarize"), 5) == 5


def test_known_d7_valid_row():
    idx, f1, f2, tw, pi = D7_VALID
    pl = legacy_placement(f1, f2, tw)
    for c in (experiment_a(7, pi, pl), experiment_b(7, pi, pl, R=2)):
        assert dist(c, 7) == 7


def test_a6_unencoded_placement_is_d5_valid():
    pl, pi = A6
    assert dist(experiment_a(5, pi, pl), 5) == 5
    assert dist(experiment_b(5, pi, pl, R=2), 5) == 5


def test_d9_examples():
    # D7-valid legacy rows: one preserves D9, one does not (legacy fcc_port agrees)
    assert dist(experiment_a(9, [5, 1, 4, 3, 6, 7, 2, 0], "f1s d d d d f2s d d f1e d d f2e"), 9) == 9
    r = exact_distance(experiment_a(9, [3, 1, 2, 5, 4, 0, 6, 7], "f1s d d d f2s d d f1e d d f2e d"), 8)
    assert r.distance == 8 and len(r.witness) == 8


# ---------------------------------------------------------------- independent column model
def column_model_distance(d, pi, placement):
    """Column ("aligned syndromes") model written from the problem statement."""
    n, sups = CODES[d]
    toks = parse_schedule(placement)
    cols = [(1 << q, 0) for q in range(n)]
    nf = 0
    gadgets = []
    for s in sups:
        if len(s) == 4:
            ev = [("d", s[0]), ("f", nf), ("d", s[1]), ("d", s[2]), ("f", nf), ("d", s[3])]
            nf += 1
        else:
            ev, i = [], 0
            for t in toks:
                if t == "d":
                    ev.append(("d", s[pi[i]])); i += 1
                else:
                    ev.append(("f", nf + int(t[1]) - 1))
            nf += 2
        gadgets.append(ev)
    cols += [(0, 1 << f) for f in range(nf)]
    for ev in gadgets:
        for k in range(len(ev)):
            e, f = 0, 0
            for kind, x in ev[k:]:
                if kind == "d":
                    e ^= 1 << x
                else:
                    f ^= 1 << x
            cols.append((e, f))
    hm = [sum(1 << q for q in s) for s in sups]
    keys = set()
    for e, f in cols:
        syn = sum((bin(e & h).count("1") & 1) << i for i, h in enumerate(hm))
        keys.add(((syn << nf) | f, bin(e).count("1") & 1))
    keys.discard((0, 0))
    # BFS over subset XORs up to half the bound; best[(sig, par)] = min weight
    best = {(0, 0): 0}
    frontier = {(0, 0)}
    half = (d - 1 + 1) // 2
    for w in range(1, half + 1):
        nxt = set()
        for s, p in frontier:
            for k, q in keys:
                t = (s ^ k, p ^ q)
                if t not in best:
                    best[t] = w; nxt.add(t)
        frontier = nxt
    m = min((w + best[(s, p ^ 1)] for (s, p), w in best.items() if (s, p ^ 1) in best), default=None)
    return d if m is None or m >= d else m


def test_column_model_agrees_with_circuit_random_d5():
    rng = random.Random(7)
    P = all_placements()
    for _ in range(25):
        pl = rng.choice(P)
        pi = list(range(8)); rng.shuffle(pi)
        col = column_model_distance(5, pi, pl)
        a = dist(experiment_a(5, pi, pl), 5)
        b2 = dist(experiment_b(5, pi, pl, R=2), 5)
        assert a == col == b2, (pi, pl, col, a, b2)
    idx, f1, f2, tw, pi = D5_VALID
    assert column_model_distance(5, pi, legacy_placement(f1, f2, tw)) == 5
    assert column_model_distance(5, A6[1], A6[0]) == 5


def test_exact_solver_matches_stim_search_d5():
    rng = random.Random(11)
    P = all_placements()
    for _ in range(15):
        pl = rng.choice(P)
        pi = list(range(8)); rng.shuffle(pi)
        c = experiment_a(5, pi, pl)
        assert exact_distance(c, 4, want_witness=False).distance == stim_search(c).distance


def test_column_model_agrees_d7_sample():
    rng = random.Random(3)
    P = all_placements()
    for _ in range(4):
        pl = rng.choice(P)
        pi = list(range(8)); rng.shuffle(pi)
        assert column_model_distance(7, pi, pl) == dist(experiment_a(7, pi, pl), 7)


# ---------------------------------------------------------------- placement ids
def test_placement_codes_sorted_canonical():
    codes = placement_codes()
    assert len(codes) == 954 and list(codes) == sorted(codes)
    for c in codes:
        assert len(c) == 12 and c.count("D") == 8 and c.count("1") == 2 == c.count("2")
        assert next(x for x in c if x in "12") == "1"
    assert all(placement_id(placement_by_id(i)) == i for i in range(954))


def test_placement_ids_of_known_rows():
    # legacy D5 row 1573969 is stored as placement 21, D7 row 2907270 as placement 34
    assert placement_id(legacy_placement([0, 2], [0, 7], -1)) == 21
    assert placement_by_id(21) == "f1s f2s d d f1e d d d d d f2e d"
    pi, pl = legacy_config(2907270)
    assert placement_id(pl) == 34 and pi == [0, 6, 7, 2, 3, 1, 4, 5]
    assert len(set(legacy_pair_to_id())) == 714
    assert all(lehmer_rank(lehmer_unrank(r)) == r for r in (0, 1, 777, 40319))


def test_placement_list_matches_twoflag_package():
    """Cross-package consistency of the id convention (code written independently)."""
    tf = pytest.importorskip("twoflag.schedule")
    assert tuple(tf.all_placements()) == placement_codes()
    assert tuple(tf.legacy_to_canonical()) == legacy_pair_to_id()


@pytest.mark.parametrize("d", [7, 9])
def test_valid_list_mapping(d):
    rows = load_valid(d)
    m = check_valid_mapping(rows)
    assert m["n_mismatches"] == 0 and m["placements"] == 128
    assert m["legacy_rows_checked"] == {7: 16128, 9: 13056}[d]
    assert code_to_tokens(placement_codes()[rows[0][0]])  # ids are in range


# ---------------------------------------------------------------- exact search robustness
def _dem_text(c, max_weight, observable=0):
    dem = dem_of(c)
    mechs = dem_mechanisms(dem)
    lines = [f"{dem.num_detectors} {len(mechs)} {max_weight}"]
    lines += [f"{int(observable in o)} {len(dd)} " + " ".join(map(str, sorted(dd))) for dd, o in mechs]
    return "\n".join(lines) + "\n"


def test_dem_search_independent_of_hash(tmp_path):
    """A build whose hash has only 4096 values (so the 32-bit slot tags are all zero and
    every table hit is decided by full symptom-word comparison) gives the same answers."""
    weak = tmp_path / "dem_weak"
    subprocess.run(["clang++", "-std=c++20", "-O2", "-DDEM_MINDIST_WEAK_HASH", str(_SRC), "-o", str(weak)],
                   check=True)
    rng = random.Random(5)
    P = all_placements()
    cases = [(experiment_a(3), 2), (experiment_a(3, basis="X"), 2)]
    for _ in range(4):
        pl = rng.choice(P)
        pi = list(range(8)); rng.shuffle(pi)
        cases += [(experiment_a(5, pi, pl), 4), (experiment_b(5, pi, pl, R=2, basis="X"), 4)]
    idx, f1, f2, tw, pi = D5_VALID
    cases.append((experiment_a(5, pi, legacy_placement(f1, f2, tw)), 4))
    for c, mw in cases:
        out = subprocess.run([str(weak)], input=_dem_text(c, mw), capture_output=True, text=True,
                             check=True).stdout.split()
        weak_d = int(out[1]) if out[0] == "distance" else mw + 1
        assert weak_d == exact_distance(c, mw, want_witness=False).distance


# ---------------------------------------------------------------- Z sector and both sectors
@pytest.mark.parametrize("d", [3, 5, 7])
def test_x_basis_code_capacity_distance(d):
    assert dist(build_circuit(d, code_capacity=True, basis="X"), d + 1) == d


def test_z_sector_needs_flags_on_z_checks():
    idx, f1, f2, tw, pi = D5_VALID
    pl = legacy_placement(f1, f2, tw)
    assert dist(experiment_a(5, pi, pl, basis="X"), 5) == 5
    # same circuit with unflagged Z-check gadgets: Z hooks are invisible
    assert dist(experiment_a(5, pi, pl, basis="X", flagged=""), 5) < 5
    # X-basis memory with flags only on X checks is the same failure
    assert dist(experiment_a(5, pi, pl, basis="X", flagged="X"), 5) < 5


def test_z_sector_equals_x_sector_random_d5():
    """Duality: the X-basis memory (flagged Z-check gadgets, same event order) has the
    same exact distance as the Z-basis memory, in either sub-round order."""
    rng = random.Random(21)
    P = all_placements()
    for _ in range(12):
        pl = rng.choice(P)
        pi = list(range(8)); rng.shuffle(pi)
        a = dist(experiment_a(5, pi, pl), 5)
        assert dist(experiment_a(5, pi, pl, basis="X"), 5) == a
        assert dist(experiment_a(5, pi, pl, basis="X", order="ZX"), 5) == a
        assert dist(experiment_b(5, pi, pl, R=2, basis="X"), 5) == dist(experiment_b(5, pi, pl, R=2), 5)


def test_combined_circuit_both_observables():
    c = experiment_both(3)
    assert c.num_observables == 2
    assert exact_distances(c, 2) == [3, 3]
    idx, f1, f2, tw, pi = D5_VALID
    pl = legacy_placement(f1, f2, tw)
    assert exact_distances(experiment_both(5, pi, pl), 4) == [5, 5]
    # dropping the Z-check flags hurts only the X^n observable (Z hooks)
    zx = exact_distances(experiment_both(5, pi, pl, flagged="X"), 4)
    assert zx[0] == 5 and zx[1] < 5
    with pytest.raises(ValueError):
        build_circuit(5, pi, pl, rounds=(True,), basis="both")


def test_combined_matches_sectors_random_d5():
    rng = random.Random(4)
    P = all_placements()
    for _ in range(4):
        pl = rng.choice(P)
        pi = list(range(8)); rng.shuffle(pi)
        a = dist(experiment_a(5, pi, pl), 5)
        assert exact_distances(experiment_both(5, pi, pl), 4) == [a, a]
