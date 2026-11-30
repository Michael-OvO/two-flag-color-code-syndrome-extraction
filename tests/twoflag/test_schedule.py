"""Placements, data orders, the legacy714 encoding and schedules.

Every name is imported from ``twoflag.schedule``, which re-exports the
placement, permutation and legacy714 modules.
"""
import itertools

from known_schedules import D7_INVALID_D5_VALID_TWISTED

from twoflag.schedule import (N_PERMS, Schedule, all_placements, canonical, canonical_to_legacy,
                              flag_gaps, is_admissible, legacy_pairs, legacy_sequence,
                              legacy_to_canonical, lehmer_rank, lehmer_unrank, placement_id,
                              reverse_placement, swap_flags)


def test_954_canonical_placements():
    P = all_placements()
    assert len(P) == 954
    assert list(P) == sorted(set(P))
    assert all(is_admissible(s) and canonical(s) == s for s in P)
    # brute-force recount of labelled admissible sequences: each canonical one has
    # exactly one distinct flag-swapped partner
    labelled = set()
    for p1 in itertools.combinations(range(12), 2):
        for p2 in itertools.combinations([i for i in range(12) if i not in p1], 2):
            s = ["D"] * 12
            for i in p1:
                s[i] = "1"
            for i in p2:
                s[i] = "2"
            if is_admissible("".join(s)):
                labelled.add("".join(s))
    assert len(labelled) == 2 * 954
    assert {canonical(s) for s in labelled} == set(P)


def test_placement_ids_stable_and_swap_invariant():
    P = all_placements()
    for i, s in enumerate(P):
        assert placement_id(s) == i
        assert placement_id(swap_flags(s)) == i


def test_legacy_714_map():
    assert len(legacy_pairs()) == 714
    m = legacy_to_canonical()
    assert len(m) == 714 and len(set(m)) == 714  # injective
    assert len(canonical_to_legacy()) == 714
    missing = set(range(954)) - set(m)
    assert len(missing) == 240
    # every uncovered placement has the two flags sharing a gap
    for pid in missing:
        (a, b), (c, d) = flag_gaps(all_placements()[pid])
        assert {a, b} & {c, d}


def test_legacy_sequences_examples():
    assert legacy_sequence(0) == "12D1D2DDDDDD"  # (0,1),(0,2)
    assert legacy_sequence(legacy_pairs().index(((0, 2), (0, 7), -1))) == "12DD1DDDDD2D"
    p = legacy_pairs().index(((0, 2), (2, 7), 2))  # twisted at gap 2
    assert legacy_sequence(p) == "1DD21DDDDD2D"
    p = legacy_pairs().index(((0, 2), (2, 7), -1))  # touching, untwisted
    assert legacy_sequence(p) == "1DD12DDDDD2D"


def test_legacy_flag_gaps_roundtrip():
    for p, (f1, f2, tw) in enumerate(legacy_pairs()):
        g = flag_gaps(legacy_sequence(p))
        assert g == (f1, f2)


def test_lehmer_roundtrip_and_lexicographic():
    perms = list(itertools.permutations(range(8)))  # lexicographic
    for i in range(0, N_PERMS, 7):
        assert lehmer_unrank(i) == perms[i]
        assert lehmer_rank(perms[i]) == i
    assert lehmer_rank(range(8)) == 0 and lehmer_rank(range(7, -1, -1)) == N_PERMS - 1


def test_from_legacy_config_index():
    known = D7_INVALID_D5_VALID_TWISTED  # twisted pair 641
    s = Schedule.from_legacy714(known.legacy714_index)
    assert s.pi == (0, 3, 1, 5, 2, 4, 7, 6) == tuple(int(c) for c in known.pi)
    assert s.placement == "1DD21DDDDD2D" == known.placement
    assert s.legacy714_index == 25846609 == known.legacy714_index
    for idx in (0, 1573969, 28788479, 630 * N_PERMS):
        assert Schedule.from_legacy714(idx).legacy714_index == idx


def test_reversal():
    P = set(all_placements())
    for s in P:
        r = reverse_placement(s)
        assert r in P and reverse_placement(r) == s
    leg = set(legacy_to_canonical())
    assert {placement_id(reverse_placement(all_placements()[p])) for p in leg} == leg
    s = Schedule((3, 1, 4, 0, 5, 2, 7, 6), "1D2DD1DDD2DD")
    assert s.reversed().reversed() == s
    assert s.reversed().pi == (6, 7, 2, 5, 0, 4, 1, 3)
