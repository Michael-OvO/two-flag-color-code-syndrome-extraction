"""Placements, their ids and the legacy-714 encoding (twoflag_stim.placements)."""
import pytest
from stim_helpers import D5_VALID, D5_VALID_CONFIG, D5_VALID_NOT_LEGACY, D7_VALID, D7_VALID_CONFIG

from twoflag_stim.circuits import validate_schedule
from twoflag_stim.placements import (all_placements, canonical_placement, legacy714_config,
                                     legacy714_placement, legacy714_placement_ids, legacy714_triples,
                                     lehmer_rank, lehmer_unrank, parse_schedule, placement_by_id,
                                     placement_id, placement_strings, string_to_tokens)
from twoflag_stim.schedule_sets import check_valid_mapping, load_valid


def test_placement_space_counts():
    placements = all_placements()
    assert len(placements) == 954
    gap_pairs = [(a, b) for a in range(9) for b in range(a + 1, 9)]
    triples = [(s1, s2, -1) for i, s1 in enumerate(gap_pairs) for s2 in gap_pairs[i + 1:]]
    triples += [((a, b), (b, c), b) for a in range(9) for b in range(a + 1, 9) for c in range(b + 1, 9)]
    assert len(triples) == 714 and tuple(triples) == legacy714_triples()
    canonical = {canonical_placement(legacy714_placement(*triple)) for triple in triples}
    assert len(canonical) == 714 and canonical <= set(placements)
    assert canonical_placement(D5_VALID_NOT_LEGACY.placement) not in canonical


def test_legacy_placement_semantics():
    assert legacy714_placement([0, 2], [0, 7], -1) == "f1s f2s d d f1e d d d d d f2e d"
    # touching pair (1,3),(3,5): at gap 3 f1 ends before f2 starts; twisted: f2 starts first
    assert legacy714_placement([1, 3], [3, 5], -1) == "d f1s d d f1e f2s d d f2e d d d"
    assert legacy714_placement([1, 3], [3, 5], 3) == "d f1s d d f2s f1e d d f2e d d d"
    with pytest.raises(ValueError):
        validate_schedule(parse_schedule("d f1s f1e d d d d d d d"), 8)


def test_placement_strings_sorted_canonical():
    strings = placement_strings()
    assert len(strings) == 954 and list(strings) == sorted(strings)
    for string in strings:
        assert len(string) == 12 and string.count("D") == 8 and string.count("1") == 2 == string.count("2")
        assert next(char for char in string if char in "12") == "1"
    assert all(placement_id(placement_by_id(i)) == i for i in range(954))


def test_placement_ids_of_known_rows():
    # the known D5-valid row is stored as placement 21, the D7-valid row as placement 34
    assert placement_id(D5_VALID.placement) == 21
    assert placement_by_id(21) == "f1s f2s d d f1e d d d d d f2e d"
    assert legacy714_config(D5_VALID_CONFIG) == (D5_VALID.pi, D5_VALID.placement)
    pi, placement = legacy714_config(D7_VALID_CONFIG)
    assert placement_id(placement) == 34 and pi == D7_VALID.pi and placement == D7_VALID.placement
    assert len(set(legacy714_placement_ids())) == 714
    assert all(lehmer_rank(lehmer_unrank(r)) == r for r in (0, 1, 777, 40319))


def test_placement_list_matches_twoflag_package():
    """Cross-package consistency of the id convention (code written independently)."""
    tf = pytest.importorskip("twoflag.schedule")
    assert tuple(tf.all_placements()) == placement_strings()
    assert tuple(tf.legacy_to_canonical()) == legacy714_placement_ids()


@pytest.mark.parametrize("d", [7, 9])
def test_valid_list_mapping(d):
    rows = load_valid(d)
    mapping = check_valid_mapping(rows)
    assert mapping["n_mismatches"] == 0 and mapping["placements"] == 128
    assert mapping["legacy_rows_checked"] == {7: 16128, 9: 13056}[d]
    assert string_to_tokens(placement_strings()[rows[0][0]])  # ids are in range
