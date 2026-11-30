"""Circuit distances against a column ("aligned syndromes") model written out here from
the problem statement, independently of both ``twoflag`` and the circuit builder."""
import random

from stim_helpers import D5_VALID, D5_VALID_NOT_LEGACY, capped_distance, random_schedule

from twoflag_stim.circuits import CODES, experiment_a, experiment_b
from twoflag_stim.placements import all_placements, parse_schedule


def column_model_distance(d, pi, placement):
    """Minimum number of fault columns with zero (syndrome, flags) and odd data weight,
    capped at d.  Columns: every data error, every flag flip, and the error an ancilla
    fault at each gadget location propagates to (the suffix of the gadget's events)."""
    n, supports = CODES[d]
    tokens = parse_schedule(placement)
    columns = [(1 << q, 0) for q in range(n)]  # (data error mask, flag mask)
    n_flags = 0
    gadgets = []
    for support in supports:
        if len(support) == 4:
            events = [("d", support[0]), ("f", n_flags), ("d", support[1]), ("d", support[2]),
                      ("f", n_flags), ("d", support[3])]
            n_flags += 1
        else:
            events, n_data_cnots = [], 0
            for token in tokens:
                if token == "d":
                    events.append(("d", support[pi[n_data_cnots]]))
                    n_data_cnots += 1
                else:
                    events.append(("f", n_flags + int(token[1]) - 1))
            n_flags += 2
        gadgets.append(events)
    columns += [(0, 1 << f) for f in range(n_flags)]
    for events in gadgets:
        for start in range(len(events)):
            error, flags = 0, 0
            for kind, x in events[start:]:
                if kind == "d":
                    error ^= 1 << x
                else:
                    flags ^= 1 << x
            columns.append((error, flags))
    check_masks = [sum(1 << q for q in support) for support in supports]
    keys = set()  # (syndrome and flags, parity of the data error)
    for error, flags in columns:
        syndrome = sum((bin(error & mask).count("1") & 1) << i for i, mask in enumerate(check_masks))
        keys.add(((syndrome << n_flags) | flags, bin(error).count("1") & 1))
    keys.discard((0, 0))
    # Breadth-first search over XORs of up to `half` keys: a set of at most d - 1 keys
    # splits into two parts of at most ceil((d - 1) / 2) keys each.
    min_weight = {(0, 0): 0}  # (signature, parity) -> fewest keys reaching it
    frontier = {(0, 0)}
    half = d // 2
    for weight in range(1, half + 1):
        reached = set()
        for signature, parity in frontier:
            for key_signature, key_parity in keys:
                state = (signature ^ key_signature, parity ^ key_parity)
                if state not in min_weight:
                    min_weight[state] = weight
                    reached.add(state)
        frontier = reached
    best = min((weight + min_weight[(signature, parity ^ 1)]
                for (signature, parity), weight in min_weight.items()
                if (signature, parity ^ 1) in min_weight), default=None)
    return d if best is None or best >= d else best


def test_column_model_agrees_with_circuit_random_d5():
    rng = random.Random(7)
    placements = all_placements()
    for _ in range(25):
        pi, placement = random_schedule(rng, placements)
        column = column_model_distance(5, pi, placement)
        a = capped_distance(experiment_a(5, pi, placement), 5)
        b2 = capped_distance(experiment_b(5, pi, placement, R=2), 5)
        assert a == column == b2, (pi, placement, column, a, b2)
    assert column_model_distance(5, *D5_VALID) == 5
    assert column_model_distance(5, *D5_VALID_NOT_LEGACY) == 5


def test_column_model_agrees_d7_sample():
    rng = random.Random(3)
    placements = all_placements()
    for _ in range(4):
        pi, placement = random_schedule(rng, placements)
        assert column_model_distance(7, pi, placement) == capped_distance(experiment_a(7, pi, placement), 7)
