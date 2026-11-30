"""dem_mindist against brute force on small random hypergraph DEMs.

Every instance is solved by the production build and by a test build with leaf-table
depth 1 and a 12-bit hash, in which even small inputs go through the branching, the
refutation table and hash collisions.  Both must return the brute-force minimum weight
and a witness that verifies.

The instance families target the corner cases of the search: empty inputs, duplicate
mechanisms, weight-1 logicals, mechanisms with an empty symptom, detectors listed
several times in one mechanism (an even number of listings cancels), a weight cap below
or above the answer, DEMs without any logical, minimum logicals of weight up to 10
(deep search), many stabilizers of both parities (shared symptoms in the refutation
table) and symptoms longer than one 64-bit word.

Real circuits have far more mechanisms than brute force can handle, and for them the
production build uses leaf-table depth 2.  ``test_pair_table_regime_known_answer``
covers that regime with instances whose answer is known by construction.  The last
tests fix the input format: repeated detectors and the rejection of malformed input.
"""
import random
import re

import numpy as np
import pytest

from twoflag_stim.distance import compile_solver, ensure_built, run_solver, solver_input

Row = tuple[int, list[int]]  # (observable bit, detectors) of one mechanism


@pytest.fixture(scope="module")
def solvers(tmp_path_factory):
    stress_build = tmp_path_factory.mktemp("dem_mindist") / "leaf_depth_1_weak_hash"
    compile_solver(stress_build, ["-DDEM_MINDIST_LEAF_DEPTH=1", "-DDEM_MINDIST_WEAK_HASH"])
    return {"production": ensure_built(), "leaf depth 1, weak hash": stress_build}


# ---------------------------------------------------------------- reference
def brute_force_distance(rows: list[Row], max_weight: int) -> int | None:
    """Size of a smallest subset of the rows with XOR-zero detectors and odd observable
    parity, found by listing all 2^M subsets; None if there is none of size <= max_weight."""
    used_detectors = sorted({d for _, detectors in rows for d in detectors})
    assert len(rows) <= 20 and len(used_detectors) < 64
    bit_of_detector = {d: 1 << (i + 1) for i, d in enumerate(used_detectors)}  # bit 0: observable parity
    subset_keys = np.zeros(1, dtype=np.uint64)
    subset_sizes = np.zeros(1, dtype=np.uint8)
    for observable_bit, detectors in rows:
        key = observable_bit
        for d in detectors:
            key ^= bit_of_detector[d]
        subset_keys = np.concatenate([subset_keys, subset_keys ^ np.uint64(key)])
        subset_sizes = np.concatenate([subset_sizes, subset_sizes + 1])
    logical_sizes = subset_sizes[subset_keys == 1]
    if logical_sizes.size == 0 or logical_sizes.min() > max_weight:
        return None
    return int(logical_sizes.min())


def is_logical(rows: list[Row], subset: list[int]) -> bool:
    symptom, parity = set(), 0
    for i in subset:
        observable_bit, detectors = rows[i]
        for d in detectors:
            symptom ^= {d}
        parity ^= observable_bit
    return not symptom and parity == 1 and len(set(subset)) == len(subset)


# ---------------------------------------------------------------- instance families
def linear_background(rng, num_detectors: int, num_mechanisms: int, max_degree: int) -> tuple[list[Row], set[int]]:
    """Random mechanisms whose observable bit is the parity of the symptom on a fixed
    detector mask.  The observable is then linear in the symptom, so no subset is a
    logical.  Returns (rows, mask)."""
    mask = set(rng.sample(range(num_detectors), rng.randint(0, num_detectors)))
    rows = []
    for _ in range(num_mechanisms):
        detectors = sorted(rng.sample(range(num_detectors), rng.randint(1, min(num_detectors, max_degree))))
        rows.append((len(mask & set(detectors)) % 2, detectors))
    return rows, mask


def planted_chain(rng, mask: set[int], num_background_detectors: int, first_fresh_detector: int,
                  length: int, max_links: int) -> list[Row]:
    """``length`` mechanisms chained through ``length - 1`` fresh detectors (mechanism i
    covers fresh detectors i - 1 and i), each with up to ``max_links`` background
    detectors, such that the whole chain has an empty symptom.  All observable bits
    follow the background's linear rule except one, which is flipped.

    A logical must contain the flipped mechanism, and every fresh detector is covered
    by exactly two consecutive chain mechanisms, so a logical contains the whole chain:
    added to a linear background, the chain is the unique minimum logical."""
    symptoms = []
    for i in range(length):
        fresh = {first_fresh_detector + j for j in (i - 1, i) if 0 <= j < length - 1}
        links = set()
        for _ in range(rng.randint(0, max_links)):
            links ^= {rng.randrange(num_background_detectors)}
        symptoms.append(fresh | links)
    leftover = set()
    for symptom in symptoms:
        leftover ^= symptom
    symptoms[-1] ^= leftover
    flipped = rng.randrange(length)
    return [((len(mask & symptom) + (i == flipped)) % 2, sorted(symptom)) for i, symptom in enumerate(symptoms)]


def small_random(rng):
    """Tiny unstructured DEMs with the degenerate cases mixed in."""
    num_detectors = rng.randint(0, 8)
    max_degree = rng.randint(0, num_detectors)
    p_observable = rng.choice([0.0, 0.1, 0.3, 0.5, 0.9, 1.0])
    rows = [(int(rng.random() < p_observable),
             sorted(rng.sample(range(num_detectors), rng.randint(0, max_degree))))
            for _ in range(rng.randint(0, 12))]
    if rows and rng.random() < 0.4:  # a duplicate, with the same or the opposite observable bit
        observable_bit, detectors = rng.choice(rows)
        rows.append((observable_bit ^ rng.randint(0, 1), list(detectors)))
    if rng.random() < 0.15:
        rows.append((1, []))  # a weight-1 logical
    if rng.random() < 0.2:
        rows.append((0, []))  # a mechanism without any effect
    if rows and rng.random() < 0.2:  # a detector listed three times counts once
        observable_bit, detectors = rng.choice(rows)
        if detectors:
            rows.append((observable_bit, detectors + [detectors[0], detectors[0]]))
    rng.shuffle(rows)
    max_weight = rng.choice([0, 1, 2, 3, len(rows), len(rows) + 2])
    return num_detectors, rows, max_weight


def no_logical(rng):
    num_detectors = rng.randint(1, 12)
    rows, _ = linear_background(rng, num_detectors, rng.randint(1, 16), max_degree=4)
    rows += [rng.choice(rows) for _ in range(rng.randint(0, 3))]
    return num_detectors, rows, rng.randint(1, 8)


def rings(rng):
    """A ring of two-detector mechanisms with an odd number of observable flips (its only
    logical without chords is the whole ring), plus a few random chords."""
    n = rng.randint(5, 12)
    rows = [(0, sorted({i, (i + 1) % n})) for i in range(n)]
    for i in rng.sample(range(n), rng.choice([1, 1, 3])):
        rows[i] = (1, rows[i][1])
    for _ in range(rng.randint(0, 5)):
        rows.append((int(rng.random() < 0.3), sorted(rng.sample(range(n), rng.choice([1, 2, 2, 3, 4])))))
    rng.shuffle(rows)
    return n, rows, rng.randint(4, 12)


def planted(rng):
    num_background_detectors = rng.randint(6, 12)
    rows, mask = linear_background(rng, num_background_detectors, rng.randint(6, 12), max_degree=4)
    length = rng.randint(1, 7)
    rows += planted_chain(rng, mask, num_background_detectors, num_background_detectors, length, max_links=1)
    rng.shuffle(rows)
    return num_background_detectors + length - 1, rows, rng.randint(max(1, length - 2), length + 2)


def stabilizer_rich(rng):
    """A dense background on very few detectors (many stabilizers) crossed by one or two
    chains, plus sometimes one extra observable flip, so that many partial sets share a
    symptom at different depths and with both parities."""
    num_background_detectors = rng.randint(3, 6)
    rows, mask = linear_background(rng, num_background_detectors, rng.randint(8, 11), max_degree=3)
    num_detectors = num_background_detectors
    for _ in range(rng.choice([1, 1, 2])):
        length = rng.randint(3, 5)
        if len(rows) + length > 19:
            break
        rows += planted_chain(rng, mask, num_background_detectors, num_detectors, length, max_links=2)
        num_detectors += length - 1
    if rng.random() < 0.3:
        i = rng.randrange(len(rows))
        rows[i] = (rows[i][0] ^ 1, rows[i][1])
    rng.shuffle(rows)
    return num_detectors, rows, rng.randint(5, 10)


def multiword(rng):
    """An instance of another family with its detectors moved into a range of several
    64-bit words: spread uniformly, or all inside the last word (then every symptom is
    zero on the other words)."""
    num_detectors, rows, max_weight = rng.choice([rings, planted, stabilizer_rich])(rng)
    wide = rng.choice([65, 128, 129, 200, 320])
    last_word = range(64 * ((wide - 1) // 64), wide)
    in_last_word = rng.random() < 0.5 and len(last_word) >= num_detectors
    new_index = rng.sample(last_word if in_last_word else range(wide), num_detectors)
    return wide, [(observable_bit, [new_index[d] for d in detectors]) for observable_bit, detectors in rows], max_weight


def repeated_detectors(rng):
    """An instance of another family in which mechanisms list detectors several times:
    every listing of the original is written once or three times, and other detectors
    are added two or four times.  Only the parity of the number of listings counts, so
    the symptoms, and with them the answer, are those of the original instance."""
    num_detectors, rows, max_weight = rng.choice([small_random, rings, planted, stabilizer_rich])(rng)
    rewritten = []
    for observable_bit, detectors in rows:
        listed = [d for d in detectors for _ in range(rng.choice([1, 1, 3]))]
        if num_detectors and rng.random() < 0.6:
            for d in rng.sample(range(num_detectors), rng.randint(1, min(2, num_detectors))):
                listed += [d] * rng.choice([2, 2, 4])
        rng.shuffle(listed)
        rewritten.append((observable_bit, listed))
    return num_detectors, rewritten, max_weight


# family -> (number of instances, largest brute-force answer among them).  The second
# number pins the depth that the module docstring and the README state.
FAMILIES = {small_random: (90, 3), no_logical: (30, None), rings: (50, 10), planted: (40, 7),
            stabilizer_rich: (40, 5), multiword: (50, 10), repeated_detectors: (40, 7)}


# ---------------------------------------------------------------- tests
@pytest.mark.parametrize("family", FAMILIES, ids=lambda family: family.__name__)
def test_matches_brute_force(family, solvers):
    rng = random.Random(f"dem_mindist {family.__name__}")
    num_instances, largest_answer = FAMILIES[family]
    distances_seen = set()
    for instance in range(num_instances):
        num_detectors, rows, max_weight = family(rng)
        expected = brute_force_distance(rows, max_weight)
        distances_seen.add(expected)
        text = solver_input(num_detectors, rows, max_weight)
        for name, binary in solvers.items():
            distance, witness = run_solver(text, binary=binary)
            assert distance == expected, (instance, name, text)
            if distance is not None:
                assert len(witness) == distance and is_logical(rows, witness), (instance, name, text)
    if family is no_logical:
        assert distances_seen == {None}
    else:  # the family is not degenerate: it produces "none" and several distinct distances
        assert None in distances_seen and len(distances_seen) >= 4, distances_seen
        assert max(distances_seen - {None}) == largest_answer


def test_pair_table_regime_known_answer(solvers):
    """More than 106 mechanisms, so the production build uses leaf-table depth 2 (the
    triple table would hold more than 2e5 sets), as it does for every real circuit.
    The planted chain is the unique minimum logical (see ``planted_chain``)."""
    rng = random.Random("dem_mindist pair table")
    for instance in range(12):
        num_background_detectors = rng.randint(12, 20)
        background, mask = linear_background(rng, num_background_detectors, rng.randint(107, 130), max_degree=4)
        length = rng.randint(4, 7)
        planted_rows = planted_chain(rng, mask, num_background_detectors, num_background_detectors, length,
                                     max_links=1)
        order = list(range(len(background) + length))
        rng.shuffle(order)
        rows = [(background + planted_rows)[i] for i in order]
        chain_indices = sorted(order.index(len(background) + i) for i in range(length))
        num_detectors = num_background_detectors + length - 1
        assert run_solver(solver_input(num_detectors, rows, length - 1), binary=solvers["production"]) == (None, [])
        assert run_solver(solver_input(num_detectors, rows, length + 1), binary=solvers["production"]) \
            == (length, chain_indices), instance


# ---------------------------------------------------------------- refutation table
def path(detectors: list[int], first_observable_bit: int = 0) -> list[Row]:
    """Two-detector mechanisms linking consecutive detectors of the list."""
    return [(first_observable_bit if i == 0 else 0, [a, b])
            for i, (a, b) in enumerate(zip(detectors, detectors[1:]))]


def chain(detectors: list[int], last_observable_bit: int = 0) -> list[Row]:
    """A path closed by a one-detector mechanism on the last detector: the only subset
    whose symptom is the first detector alone is the whole chain."""
    return path(detectors) + [(last_observable_bit, [detectors[-1]])]


@pytest.mark.parametrize("chain_length", [3, 4, 5])
def test_refuted_state_is_searched_again_with_a_larger_budget(chain_length, solvers):
    """{x, y, z} is a stabilizer, so the partial sets {r, y, z} and {r, x} have the same
    symptom {2}.  The search reaches it through {r, y, z} first, where the budget is one
    short of the chain that completes the minimum logical {r, x} + chain.  That
    refutation must not prune {r, x}.  (The situation arises at leaf depth 1 for every
    chain length here and at leaf depth 3 for chain length 5.)"""
    r, y, z, x = (1, [0]), (0, [0, 1]), (0, [1, 2]), (0, [0, 2])
    rows = [r, y, z, x] + chain(list(range(2, 2 + chain_length)))
    minimum_logical = [0, 3] + list(range(4, 4 + chain_length))
    assert brute_force_distance(rows, max_weight=20) == len(minimum_logical)
    for name, binary in solvers.items():
        assert run_solver(solver_input(2 + chain_length, rows, 20), binary=binary) \
            == (len(minimum_logical), minimum_logical), name


@pytest.mark.parametrize("path_length, chain_length", [(2, 2), (3, 3), (4, 4)])
def test_refutation_is_per_observable_parity(path_length, chain_length, solvers):
    """Two roots r1 < r2 lead through paths of equal length to the same symptom {0}, with
    odd and even observable parity.  Under r1 the state is refuted: the chain from
    detector 0 gives the wrong parity.  Under r2 the same chain completes the minimum
    logical, so the refutation must not carry over to the other parity.  (The situation
    arises at leaf depth 1 for every size here and at leaf depth 3 for the largest.)"""
    first_path = list(range(1, 1 + path_length)) + [0]
    second_path = list(range(1 + path_length, 1 + 2 * path_length)) + [0]
    chain_detectors = [0] + list(range(1 + 2 * path_length, 2 * path_length + chain_length))
    rows = ([(1, [first_path[0]])] + path(first_path)
            + [(1, [second_path[0]])] + path(second_path, first_observable_bit=1)
            + chain(chain_detectors, last_observable_bit=1))
    num_detectors = 2 * path_length + chain_length
    minimum_weight = 1 + path_length + chain_length  # r2, the second path and the chain
    assert brute_force_distance(rows, max_weight=20) == minimum_weight
    for name, binary in solvers.items():
        distance, witness = run_solver(solver_input(num_detectors, rows, 20), binary=binary)
        assert distance == minimum_weight and is_logical(rows, witness), name


# ---------------------------------------------------------------- input format
@pytest.mark.parametrize("num_detectors, rows, minimum_logical", [
    (6, [(1, [5]), (1, [0, 0])], [1]),                       # [0, 0] is the empty symptom
    (6, [(1, [5]), (1, [2, 2, 2, 2])], [1]),                 # so is a detector listed four times
    (6, [(1, [5, 3]), (0, [3, 5, 3, 3, 5, 5])], [0, 1]),     # three listings count once
    (6, [(0, [4]), (1, [1, 4, 1]), (1, [4, 1])], [0, 1]),    # [1, 4, 1] is {4}, not {1, 4}
    (130, [(1, [129, 3, 129]), (0, [3, 64, 64])], [0, 1]),   # the same beyond the first word
])
def test_repeated_detectors_cancel_in_pairs(num_detectors, rows, minimum_logical, solvers):
    """A detector listed an even number of times in one mechanism is not in its symptom,
    one listed an odd number of times is (header of dem_mindist.cpp).  The Python driver
    never writes such input.  A solver that took the union of the listings would fail
    every case but the third, which guards the odd counts."""
    assert brute_force_distance(rows, max_weight=5) == len(minimum_logical)
    for name, binary in solvers.items():
        assert run_solver(solver_input(num_detectors, rows, 5), binary=binary) \
            == (len(minimum_logical), minimum_logical), name


@pytest.mark.parametrize("text, message", [
    ("", ""),                                          # no header line
    ("3 2\n", ""),                                     # incomplete header line
    ("3 2 4\n", "truncated input"),                    # no mechanism lines
    ("3 2 4\n1 2 0 1\n0 2 1", "truncated input"),      # the last mechanism is cut short
    ("3 1 4\n1 1 x\n", "truncated input"),             # not a number
    ("70000 65535 3\n", "truncated input"),            # large sizes and nothing else
    ("3 1 4\n1 1 3\n", "detector index out of range"),
    ("3 1 4\n1 1 -1\n", "detector index out of range"),
    ("3 -1 4\n", "negative size"),
    ("-3 1 4\n1 0\n", "negative size"),
    ("3 1 121\n1 1 0\n", "max_weight too large"),
    ("1 65535 1\n" + "0 1 0\n" * 65535, "too many mechanisms"),
])
def test_malformed_input_is_rejected(text, message, solvers):
    """Exit status 2 and the reason on stderr, at once: no answer, no crash, no long
    loop over sizes that the input does not back up."""
    for binary in solvers.values():
        with pytest.raises(RuntimeError, match=re.escape(f"dem_mindist failed (2): {message}") + "$"):
            run_solver(text, timeout=10, binary=binary)
