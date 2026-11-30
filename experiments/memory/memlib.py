"""Memory experiments for flagged syndrome extraction on the d = 5 4.8.8 color code.

Everything here is built on the circuits of ``twoflag_stim.circuits`` (read-only import).

Contents
    memory_circuit      Z-basis memory, R noisy rounds, noisy readout, full depolarizing
                        noise of strength p; X-syndrome detectors removed (see README).
    FaultModel          per-location, per-Pauli effect table of such a circuit ("atoms"),
                        and its reduction to classes (distinct detector/observable effects).
    MinWeightDecoder    exact minimum-weight decoder with class selection by summed
                        leading-order likelihood (tables up to weight 3, on demand to 6).
    exact_f / sample_f  failure probability given exactly w faulty locations.
    subset_ler          logical error rate from the f_w (binomial mixture) with bounds.

Conventions
    An *effect* is a uint64: bits 0..62 are detectors, bit 63 is the observable.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy.stats
import stim

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from twoflag_stim import circuits as tfc  # noqa: E402
from twoflag_stim.distance import dem_of  # noqa: E402

OBS_BIT = np.uint64(1) << np.uint64(63)
DET_MASK = OBS_BIT - np.uint64(1)
DROPPED_DETECTOR_KINDS = (tfc.DET_X_SYNDROME, tfc.DET_Z_GADGET_FLAG)


# ----------------------------------------------------------------------------- circuits
def memory_circuit(d: int, pi, placement: str | None, p: float, rounds: int = 3,
                   keep_all_detectors: bool = False) -> stim.Circuit:
    """Z-basis memory experiment B(R): data |0>^n, ``rounds`` noisy rounds (X sub-round
    then Z sub-round), noisy transversal Z readout; observable Z^n.  X-check gadgets carry
    the flags given by ``placement`` (weight 8) and the fixed single-flag weight-4 gadget;
    Z-check gadgets are unflagged.  Noise: ``tfc.Noise('depolarize', p)``.

    Detectors that only see Z-type errors (X syndromes) are removed unless
    ``keep_all_detectors``: they carry no information on the Z^n observable except through
    Y-error correlations, which the decoders used here ignore.
    """
    circuit = tfc.build_circuit(d, pi, placement, rounds=(True,) * rounds,
                                noise=tfc.Noise("depolarize", p), final_noisy=True, basis="Z")
    if keep_all_detectors:
        return circuit
    kept = stim.Circuit()
    for instruction in circuit:
        if instruction.name == "DETECTOR" and int(instruction.gate_args_copy()[0]) in DROPPED_DETECTOR_KINDS:
            continue
        kept.append(instruction)
    return kept


# ----------------------------------------------------------------------------- fault model
_ONE_QUBIT_PAULIS = {"X_ERROR": ["X"], "Z_ERROR": ["Z"], "DEPOLARIZE1": ["X", "Y", "Z"]}
_TWO_QUBIT_PAULIS = [a + b for a in "IXYZ" for b in "IXYZ"][1:]


@dataclass
class FaultModel:
    """Fault locations of a circuit and what each Pauli component does.

    A *location* is one target (pair) of one noise instruction; it fails with probability
    p and then applies one of its k Pauli components uniformly at random (k = 1 for
    X_ERROR, Z_ERROR and measurement flips, 3 for DEPOLARIZE1, 15 for DEPOLARIZE2).

    loc_ptr[l]..loc_ptr[l+1] index the atoms of location l in ``atom_class``;
    class 0 is the trivial effect; ``class_effect[a]`` is the uint64 effect of class a;
    ``class_rate[a]`` = sum over atoms of class a of 1/k (so the class occurs with
    probability class_rate[a] * p to first order).
    """
    n_locations: int
    loc_ptr: np.ndarray
    atom_class: np.ndarray
    loc_k: np.ndarray
    loc_desc: list
    class_effect: np.ndarray
    class_rate: np.ndarray
    n_detectors: int

    @property
    def n_classes(self) -> int:
        return len(self.class_effect)

    def trivial_fraction(self) -> float:
        """Probability that a faulty location has no effect on the kept detectors."""
        return float(self.class_rate[0] / self.n_locations)


def _effect_of_single_error(lines: list[str]) -> int:
    """Effect (python int, obs at bit 63) of the only error in the circuit ``lines``."""
    dem = stim.Circuit("\n".join(lines)).detector_error_model(decompose_errors=False)
    effect, n_errors = 0, 0
    for instruction in dem.flattened():
        if instruction.type != "error":
            continue
        n_errors += 1
        for target in instruction.targets_copy():
            if target.is_relative_detector_id():
                effect ^= 1 << target.val
            elif target.is_logical_observable_id():
                assert target.val == 0
                effect ^= 1 << 63
    assert n_errors <= 1
    return effect


def fault_model(circuit: stim.Circuit) -> FaultModel:
    """Build the atom table by propagating, one at a time, a single X or Z error at every
    noise location (and a single flip at every noisy measurement) through the noiseless
    circuit with Stim.  Y and two-qubit Paulis follow by linearity (XOR of effects)."""
    if circuit.num_detectors > 63:
        raise ValueError("more than 63 detectors: effects do not fit in a uint64")
    instructions = [str(instruction) for instruction in circuit.flattened()]
    names = [text.split("(")[0].split(" ")[0] for text in instructions]

    def noiseless(text: str, name: str) -> str | None:
        if name in ("X_ERROR", "Z_ERROR", "DEPOLARIZE1", "DEPOLARIZE2"):
            return None
        if name in ("M", "MX") and "(" in text:
            return name + " " + text.split(") ", 1)[1]
        return text

    base = [noiseless(text, name) for text, name in zip(instructions, names)]

    def effect_with(i: int, replacement: list[str]) -> int:
        lines = [line for line in base[:i] if line] + replacement + [line for line in base[i + 1:] if line]
        return _effect_of_single_error(lines)

    loc_atoms: list[list[int]] = []
    loc_desc = []
    for i, (text, name) in enumerate(zip(instructions, names)):
        if name in ("M", "MX") and "(" in text:
            targets = text.split(") ", 1)[1].split()
            for t, q in enumerate(targets):
                parts = []
                if targets[:t]:
                    parts.append(f"{name} " + " ".join(targets[:t]))
                parts.append(f"{name}(0.25) {q}")
                if targets[t + 1:]:
                    parts.append(f"{name} " + " ".join(targets[t + 1:]))
                loc_atoms.append([effect_with(i, parts)])
                loc_desc.append((i, name, q))
        elif name in _ONE_QUBIT_PAULIS:
            for q in text.split(") ", 1)[1].split():
                gen = {P: effect_with(i, [f"{P}_ERROR(0.25) {q}"]) for P in "XZ"
                       if any(P in pauli or pauli == "Y" for pauli in _ONE_QUBIT_PAULIS[name])}
                atoms = []
                for pauli in _ONE_QUBIT_PAULIS[name]:
                    atoms.append(gen["X"] ^ gen["Z"] if pauli == "Y" else gen[pauli])
                loc_atoms.append(atoms)
                loc_desc.append((i, name, q))
        elif name == "DEPOLARIZE2":
            targets = text.split(") ", 1)[1].split()
            for a, b in zip(targets[0::2], targets[1::2]):
                gen = {(P, q): effect_with(i, [f"{P}_ERROR(0.25) {q}"]) for P in "XZ" for q in (a, b)}
                atoms = []
                for pauli in _TWO_QUBIT_PAULIS:
                    effect = 0
                    for letter, q in zip(pauli, (a, b)):
                        if letter in "XY":
                            effect ^= gen[("X", q)]
                        if letter in "ZY":
                            effect ^= gen[("Z", q)]
                    atoms.append(effect)
                loc_atoms.append(atoms)
                loc_desc.append((i, name, f"{a},{b}"))

    effects = sorted({effect for atoms in loc_atoms for effect in atoms} | {0})
    class_of = {effect: index for index, effect in enumerate(effects)}
    assert class_of[0] == 0
    loc_ptr = np.zeros(len(loc_atoms) + 1, dtype=np.int64)
    loc_ptr[1:] = np.cumsum([len(atoms) for atoms in loc_atoms])
    atom_class = np.array([class_of[effect] for atoms in loc_atoms for effect in atoms], dtype=np.int64)
    loc_k = np.diff(loc_ptr)
    class_rate = np.zeros(len(effects))
    np.add.at(class_rate, atom_class, np.repeat(1.0 / loc_k, loc_k))
    return FaultModel(len(loc_atoms), loc_ptr, atom_class, loc_k, loc_desc,
                      np.array(effects, dtype=np.uint64), class_rate, circuit.num_detectors)


def check_against_stim_dem(model: FaultModel, circuit_builder, p: float = 1e-6) -> dict:
    """Compare the class table with Stim's own DEM of the noisy circuit at strength p:
    same set of (detectors, observable) effects, and probabilities equal to
    class_rate * p up to O(p^2).  ``circuit_builder(p)`` returns the circuit."""
    dem = dem_of(circuit_builder(p))
    stim_probability: dict[int, float] = {}
    for instruction in dem.flattened():
        if instruction.type != "error":
            continue
        effect = 0
        for target in instruction.targets_copy():
            if target.is_relative_detector_id():
                effect ^= 1 << target.val
            elif target.is_logical_observable_id():
                effect ^= 1 << 63
        if effect:
            q = instruction.args_copy()[0]
            old = stim_probability.get(effect, 0.0)
            stim_probability[effect] = old * (1 - q) + q * (1 - old)
    ours = {int(effect): rate * p for effect, rate in zip(model.class_effect[1:], model.class_rate[1:])}
    same_support = set(ours) == set(stim_probability)
    worst = max((abs(ours[e] / stim_probability[e] - 1) for e in ours if e in stim_probability), default=float("nan"))
    return {"same_mechanism_set": same_support, "n_mechanisms": len(ours),
            "max_relative_probability_difference": worst, "p": p}


# ----------------------------------------------------------------------------- decoder
def _group(keys: np.ndarray, obs: np.ndarray, weight: np.ndarray):
    """Aggregate weights by key and observable: (unique keys, W[:, 2])."""
    unique, inverse = np.unique(keys, return_inverse=True)
    table = np.zeros((len(unique), 2))
    np.add.at(table, (inverse, obs.astype(np.int64)), weight)
    return unique, table


class MinWeightDecoder:
    """Exact minimum-weight decoder on the class hypergraph.

    For a syndrome s let w*(s) be the least number of classes (mechanisms) whose
    syndromes XOR to s.  The decoder returns the observable value o maximising
    L_o(s) = sum over all sets E of w*(s) classes with syndrome s and observable o of
    prod_{a in E} class_rate[a]  (ties: o = 0).  This is the p -> 0 limit of
    maximum-likelihood decoding of the independent-mechanism model with probabilities
    class_rate * p.  It is independent of p.

    Guarantee: if the circuit-level distance is D, every fault set of at most
    floor((D - 1) / 2) faults is decoded correctly (all minimum-weight explanations then
    have the same observable).

    Tables for w* <= 3 are built by enumerating all pairs and triples of classes.
    w* = 4, 5, 6 are evaluated on demand by combining the tables (2+2, 2+3, 3+3).
    Syndromes with w* >= 7 are reported as ``GIVE_UP``.
    """
    GIVE_UP = 2

    def __init__(self, model: FaultModel, max_table_weight: int = 3):
        effect = model.class_effect[1:]
        self.syndrome = effect & DET_MASK
        self.obs = (effect >> np.uint64(63)).astype(np.int8)
        self.rate = model.class_rate[1:].copy()
        self.n_detectors = model.n_detectors
        m = len(effect)
        seen = np.array([0], dtype=np.uint64)
        self.tables = {}
        # weight 1
        keys, table = _group(self.syndrome, self.obs, self.rate)
        keep = ~np.isin(keys, seen)
        self.tables[1] = (keys[keep], table[keep])
        seen = np.union1d(seen, keys)
        # weight 2
        a, b = np.triu_indices(m, 1)
        keys, table = _group(self.syndrome[a] ^ self.syndrome[b], self.obs[a] ^ self.obs[b],
                             self.rate[a] * self.rate[b])
        keep = ~np.isin(keys, seen)
        self.tables[2] = (keys[keep], table[keep])
        seen = np.union1d(seen, keys)
        # weight 3
        if max_table_weight >= 3:
            pair_syndrome, pair_obs, pair_rate = self.syndrome[a] ^ self.syndrome[b], self.obs[a] ^ self.obs[b], self.rate[a] * self.rate[b]
            all_keys, all_tables = [], []
            for c in range(2, m):
                sel = b < c
                k, t = _group(pair_syndrome[sel] ^ self.syndrome[c], pair_obs[sel] ^ self.obs[c],
                              pair_rate[sel] * self.rate[c])
                all_keys.append(k)
                all_tables.append(t)
            keys = np.concatenate(all_keys)
            stacked = np.concatenate(all_tables)
            unique, inverse = np.unique(keys, return_inverse=True)
            table = np.zeros((len(unique), 2))
            np.add.at(table, inverse, stacked)
            keep = ~np.isin(unique, seen)
            self.tables[3] = (unique[keep], table[keep])
        # per-detector lists of table keys (for the on-demand searches)
        self._by_bit = {}

    # -- lookup helpers
    def _lookup(self, weight: int, keys: np.ndarray):
        """(found mask, W[:, 2]) of ``keys`` in the table of the given weight."""
        table_keys, table = self.tables[weight]
        position = np.searchsorted(table_keys, keys)
        position[position == len(table_keys)] = 0
        found = table_keys[position] == keys if len(table_keys) else np.zeros(len(keys), bool)
        return found, table[position]

    def _keys_with_bit(self, weight: int, bit: int):
        """Table rows whose key contains detector ``bit`` (cached for the small tables)."""
        key = (weight, bit)
        if key in self._by_bit:
            return self._by_bit[key]
        table_keys, table = self.tables[weight]
        sel = (table_keys >> np.uint64(bit)) & np.uint64(1) == 1
        rows = (table_keys[sel], table[sel])
        if weight <= 2:
            self._by_bit[key] = rows
        return rows

    def _combine(self, s: np.uint64, w1: int, w2: int):
        """(L_same, L_different) summed over all splits of a minimum-weight explanation of
        s into a part of weight w1 and a part of weight w2, or None if there is none.
        If w1 == w2 the first part is restricted to keys containing the lowest detector
        of s: exactly one of the two parts contains it, so every unordered split is
        counted once.  If w1 != w2 every split is counted once as well.  In both cases
        each explanation is counted the same number of times, which is all the comparison
        of the two observable classes needs."""
        if w1 == w2:
            bit = (int(s) & -int(s)).bit_length() - 1
            keys1, table1 = self._keys_with_bit(w1, bit)
        else:
            keys1, table1 = self.tables[w1]
        found, table2 = self._lookup(w2, keys1 ^ s)
        if not found.any():
            return None
        t1, t2 = table1[found], table2[found]
        same = float(t1[:, 0] @ t2[:, 0] + t1[:, 1] @ t2[:, 1])
        different = float(t1[:, 0] @ t2[:, 1] + t1[:, 1] @ t2[:, 0])
        return same, different

    def decode_one_deep(self, s: np.uint64):
        """Decode a syndrome that is in no table: returns (prediction, w*)."""
        for weight, (w1, w2) in ((4, (2, 2)), (5, (2, 3)), (6, (3, 3))):
            if w2 not in self.tables:
                break
            result = self._combine(s, w1, w2)
            if result is not None:
                return (1 if result[1] > result[0] else 0), weight
        return self.GIVE_UP, 7

    def decode(self, syndromes: np.ndarray, return_weight: bool = False):
        """Predictions (0, 1 or GIVE_UP) for an array of uint64 syndromes."""
        syndromes = np.asarray(syndromes, dtype=np.uint64)
        unique, inverse = np.unique(syndromes, return_inverse=True)
        prediction = np.full(len(unique), -1, dtype=np.int8)
        weight = np.full(len(unique), -1, dtype=np.int8)
        zero = unique == 0
        prediction[zero], weight[zero] = 0, 0
        for w in sorted(self.tables):
            found, table = self._lookup(w, unique)
            new = found & (prediction < 0)
            prediction[new] = (table[new, 1] > table[new, 0]).astype(np.int8)
            weight[new] = w
        for index in np.flatnonzero(prediction < 0):
            prediction[index], weight[index] = self.decode_one_deep(unique[index])
        if return_weight:
            return prediction[inverse], weight[inverse]
        return prediction[inverse]

    def circuit_distance_lower_bound_check(self) -> int:
        """Smallest w <= 3 such that some syndrome of minimum weight w has explanations
        with both observable values at that weight (0 if none): then the circuit distance
        is at most 2 w.  Diagnostic only."""
        for w in sorted(self.tables):
            table = self.tables[w][1]
            if len(table) and np.any((table[:, 0] > 0) & (table[:, 1] > 0)):
                return w
        return 0


# ----------------------------------------------------------------------------- f_w
def location_class_matrix(model: FaultModel) -> np.ndarray:
    """q[l, a] = probability that faulty location l produces class a."""
    q = np.zeros((model.n_locations, model.n_classes))
    location = np.repeat(np.arange(model.n_locations), model.loc_k)
    np.add.at(q, (location, model.atom_class), np.repeat(1.0 / model.loc_k, model.loc_k))
    return q


def exact_f(model: FaultModel, decode, max_weight: int = 3) -> dict:
    """Exact failure probabilities f_1, f_2, f_3 given exactly w faulty locations (chosen
    uniformly among all sets of w locations; each applies a uniformly random Pauli
    component), by enumeration of all ordered class tuples with inclusion-exclusion for
    coincident locations.  ``decode(syndromes) -> predictions``; GIVE_UP counts as failure.
    Returns {'f': {w: value}, 'fail_classes': ...}."""
    q = location_class_matrix(model)
    n, m = q.shape
    effect = model.class_effect
    syndrome, obs = effect & DET_MASK, (effect >> np.uint64(63)).astype(np.int8)
    Q1 = q.sum(0)
    out = {}
    fail1 = decode(syndrome) != obs
    out[1] = float(Q1[fail1].sum() / n)
    if max_weight >= 2:
        Q2 = q.T @ q
        s2 = syndrome[:, None] ^ syndrome[None, :]
        o2 = obs[:, None] ^ obs[None, :]
        fail2 = (decode(s2.ravel()) != o2.ravel()).reshape(m, m)
        weight2 = np.outer(Q1, Q1) - Q2
        out[2] = float(weight2[fail2].sum() / (n * (n - 1)))
    if max_weight >= 3:
        # Q3[a, b, c] = sum_l q[l,a] q[l,b] q[l,c], accumulated sparsely per location
        Q3 = np.zeros((m, m, m))
        for l in range(n):
            classes = np.flatnonzero(q[l])
            v = q[l, classes]
            Q3[np.ix_(classes, classes, classes)] += v[:, None, None] * v[None, :, None] * v[None, None, :]
        total = 0.0
        for a in range(m):
            s3 = (s2 ^ syndrome[a]).ravel()
            o3 = (o2 ^ obs[a]).ravel()
            fail3 = (decode(s3) != o3).reshape(m, m)
            if not fail3.any():
                continue
            weight3 = (Q1[a] * np.outer(Q1, Q1) - Q2[a][:, None] * Q1[None, :] - Q2[a][None, :] * Q1[:, None]
                       - Q1[a] * Q2 + 2 * Q3[a])
            total += weight3[fail3].sum()
        out[3] = float(total / (n * (n - 1) * (n - 2)))
    return out


def sample_effects(model: FaultModel, w: int, n_samples: int, rng: np.random.Generator) -> np.ndarray:
    """Effects (uint64, obs at bit 63) of n_samples random fault sets of exactly w distinct
    locations, each with a uniformly random Pauli component."""
    n = model.n_locations
    locations = np.empty((n_samples, w), dtype=np.int64)
    filled = 0
    while filled < n_samples:   # rejection sampling of distinct locations
        candidate = rng.integers(0, n, size=(int((n_samples - filled) * 1.1) + 16, w))
        ordered = np.sort(candidate, axis=1)
        distinct = np.all(ordered[:, 1:] != ordered[:, :-1], axis=1) if w > 1 else np.ones(len(candidate), bool)
        candidate = candidate[distinct][: n_samples - filled]
        locations[filled: filled + len(candidate)] = candidate
        filled += len(candidate)
    pauli = (rng.random((n_samples, w)) * model.loc_k[locations]).astype(np.int64)
    classes = model.atom_class[model.loc_ptr[locations] + pauli]
    return np.bitwise_xor.reduce(model.class_effect[classes], axis=1)


def sample_f(model: FaultModel, decode, w: int, n_samples: int, rng: np.random.Generator) -> dict:
    """Monte Carlo estimate of f_w: counts of failures and give-ups."""
    effects = sample_effects(model, w, n_samples, rng)
    prediction = decode(effects & DET_MASK)
    actual = (effects >> np.uint64(63)).astype(np.int8)
    give_up = prediction == MinWeightDecoder.GIVE_UP
    wrong = (prediction != actual) & ~give_up
    return {"w": w, "samples": int(n_samples), "wrong": int(wrong.sum()), "give_up": int(give_up.sum())}


# ----------------------------------------------------------------------------- statistics
def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (95% by default)."""
    if n == 0:
        return 0.0, 1.0
    phat = k / n
    denom = 1 + z * z / n
    centre = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def binomial_pmf(n: int, w: int, p: float) -> float:
    return math.exp(math.lgamma(n + 1) - math.lgamma(w + 1) - math.lgamma(n - w + 1)
                    + w * math.log(p) + (n - w) * math.log1p(-p))


def subset_ler(n_locations: int, f: dict, f_err: dict, p: float) -> tuple[float, float, float, float]:
    """Logical error rate from the f_w, w = 1..wmax:
        value   = sum_w Binom(N, w, p) f_w               (truncated mixture; a lower bound
                                                          up to the sampling error of f_w)
        tail    = P(W > wmax)                            (value + tail is an upper bound)
        sigma   = one-sigma sampling error of value.
    Returns (value, sigma, tail, value + tail)."""
    wmax = max(f)
    value = sum(binomial_pmf(n_locations, w, p) * f[w] for w in f)
    sigma = math.sqrt(sum((binomial_pmf(n_locations, w, p) * f_err.get(w, 0.0)) ** 2 for w in f))
    tail = float(scipy.stats.binom.sf(wmax, n_locations, p))   # P(W > wmax), accurate for tiny tails
    return value, sigma, tail, value + tail


# ----------------------------------------------------------------------------- BP+OSD
class BpOsd:
    """Belief propagation + ordered statistics decoding (package ``ldpc``) on the class
    hypergraph: check matrix H[detector, class], priors class_rate * p_prior.  The
    prediction is the observable parity of the returned error.  Flag detectors are rows
    of H like any other detector.  Not a minimum-weight decoder: it carries no distance
    guarantee."""

    def __init__(self, model: FaultModel, p_prior: float, max_iter: int = 100, osd_order: int = 10,
                 bp_method: str = "minimum_sum", osd_method: str = "OSD_CS", ms_scaling_factor: float = 0.625):
        import scipy.sparse
        from ldpc import BpOsdDecoder
        effect = model.class_effect[1:]
        self.n_detectors = model.n_detectors
        bits = ((effect[None, :] >> np.arange(self.n_detectors, dtype=np.uint64)[:, None]) & np.uint64(1)).astype(np.uint8)
        self.obs = (effect >> np.uint64(63)).astype(np.uint8)
        self.parameters = dict(p_prior=p_prior, max_iter=max_iter, osd_order=osd_order, bp_method=bp_method,
                               osd_method=osd_method, ms_scaling_factor=ms_scaling_factor, schedule="parallel")
        self.decoder = BpOsdDecoder(scipy.sparse.csr_matrix(bits),
                                    error_channel=list(np.minimum(model.class_rate[1:] * p_prior, 0.49)),
                                    max_iter=max_iter, bp_method=bp_method, ms_scaling_factor=ms_scaling_factor,
                                    schedule="parallel", osd_method=osd_method, osd_order=osd_order)

    def decode(self, syndromes: np.ndarray) -> np.ndarray:
        syndromes = np.asarray(syndromes, dtype=np.uint64)
        unique, inverse = np.unique(syndromes, return_inverse=True)
        bits = ((unique[:, None] >> np.arange(self.n_detectors, dtype=np.uint64)[None, :]) & np.uint64(1)).astype(np.uint8)
        prediction = np.zeros(len(unique), dtype=np.int8)
        for index in range(len(unique)):
            if unique[index]:
                error = self.decoder.decode(bits[index])
                prediction[index] = int(error @ self.obs) & 1
        return prediction[inverse]
