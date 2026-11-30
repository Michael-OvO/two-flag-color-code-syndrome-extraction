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
    placements = all_placements()
    assert len(placements) == 954
    assert list(placements) == sorted(set(placements))
    assert all(is_admissible(placement) and canonical(placement) == placement for placement in placements)
    # brute-force recount of labelled admissible sequences: each canonical one has
    # exactly one distinct flag-swapped partner
    labelled = set()
    for flag1_positions in itertools.combinations(range(12), 2):
        free_positions = [i for i in range(12) if i not in flag1_positions]
        for flag2_positions in itertools.combinations(free_positions, 2):
            events = ["D"] * 12
            for i in flag1_positions:
                events[i] = "1"
            for i in flag2_positions:
                events[i] = "2"
            if is_admissible("".join(events)):
                labelled.add("".join(events))
    assert len(labelled) == 2 * 954
    assert {canonical(placement) for placement in labelled} == set(placements)


def test_placement_ids_stable_and_swap_invariant():
    for i, placement in enumerate(all_placements()):
        assert placement_id(placement) == i
        assert placement_id(swap_flags(placement)) == i


def test_legacy_714_map():
    assert len(legacy_pairs()) == 714
    placement_id_of_pair = legacy_to_canonical()
    assert len(placement_id_of_pair) == 714 and len(set(placement_id_of_pair)) == 714  # injective
    assert len(canonical_to_legacy()) == 714
    not_covered = set(range(954)) - set(placement_id_of_pair)
    assert len(not_covered) == 240
    # every uncovered placement has the two flags sharing a gap
    for uncovered_id in not_covered:
        flag1_gaps, flag2_gaps = flag_gaps(all_placements()[uncovered_id])
        assert set(flag1_gaps) & set(flag2_gaps)


def test_legacy_sequences_examples():
    assert legacy_sequence(0) == "12D1D2DDDDDD"  # (0,1),(0,2)
    assert legacy_sequence(legacy_pairs().index(((0, 2), (0, 7), -1))) == "12DD1DDDDD2D"
    twisted = legacy_pairs().index(((0, 2), (2, 7), 2))  # twisted at gap 2
    assert legacy_sequence(twisted) == "1DD21DDDDD2D"
    untwisted = legacy_pairs().index(((0, 2), (2, 7), -1))  # touching, untwisted
    assert legacy_sequence(untwisted) == "1DD12DDDDD2D"


def test_legacy_flag_gaps_roundtrip():
    for pair, (flag1_gaps, flag2_gaps, _twist) in enumerate(legacy_pairs()):
        assert flag_gaps(legacy_sequence(pair)) == (flag1_gaps, flag2_gaps)


def test_lehmer_roundtrip_and_lexicographic():
    perms = list(itertools.permutations(range(8)))  # lexicographic
    for i in range(0, N_PERMS, 7):
        assert lehmer_unrank(i) == perms[i]
        assert lehmer_rank(perms[i]) == i
    assert lehmer_rank(range(8)) == 0 and lehmer_rank(range(7, -1, -1)) == N_PERMS - 1


def test_from_legacy_config_index():
    known = D7_INVALID_D5_VALID_TWISTED  # twisted pair 641
    schedule = Schedule.from_legacy714(known.legacy714_index)
    assert schedule.pi == (0, 3, 1, 5, 2, 4, 7, 6) == tuple(int(c) for c in known.pi)
    assert schedule.placement == "1DD21DDDDD2D" == known.placement
    assert schedule.legacy714_index == 25846609 == known.legacy714_index
    for config_index in (0, 1573969, 28788479, 630 * N_PERMS):
        assert Schedule.from_legacy714(config_index).legacy714_index == config_index


def test_reversal():
    placements = set(all_placements())
    for placement in placements:
        reverse = reverse_placement(placement)
        assert reverse in placements and reverse_placement(reverse) == placement
    in_legacy = set(legacy_to_canonical())  # placement ids
    assert {placement_id(reverse_placement(all_placements()[i])) for i in in_legacy} == in_legacy
    schedule = Schedule((3, 1, 4, 0, 5, 2, 7, 6), "1D2DD1DDD2DD")
    assert schedule.reversed().reversed() == schedule
    assert schedule.reversed().pi == (6, 7, 2, 5, 0, 4, 1, 3)
