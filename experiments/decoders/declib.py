"""Library for the decoder tests: circuits, fault table, exact enumeration, decoders.

The question: does a decoder correct every set of at most (d - 1)/2 faults of a two-flag
memory circuit?  Three things are needed.

Fault table (``Faults``)
    One *fault* is one location (one target or target pair of one noise instruction) with
    one of its Pauli components.  Its effect is the set of detectors it flips and whether
    it flips the observable.  Faults with equal effects form a *class*.  The table is
    computed by propagating every generator through the noiseless circuit with
    ``stim.FlipSimulator``; there is no limit on the number of detectors.
    ``experiments/memory/memlib.py`` computes the same table in another way, one Stim
    detector error model per generator; ``validate.py`` compares the two.

Enumeration (``FaultSets``)
    All unordered sets of w classes, w <= 3, each with the exact integer number of
    sets of w faults at w different locations that realise it.  A decoder is called once
    per distinct syndrome, so the counts are exact.

Decoders
    Every decoder gets the same matrix (detectors x classes) and the same priors
    rate * p, and returns the predicted observable flip, or ``GIVE_UP``.  A give-up is
    counted as a failure.
"""
from __future__ import annotations

import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy.sparse
import stim

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
for path in (REPO, REPO / "experiments" / "memory"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from twoflag_stim import circuits as tfc  # noqa: E402
from twoflag_stim.placements import pi_from_string  # noqa: E402

GIVE_UP = 2
EQ1 = dict(placement="f1s f2s d d d f1e d d d d f2e d", pi="06723145")  # Eq. (1) of the article
ROUNDS = {5: 3, 7: 1}


# --------------------------------------------------------------------------- circuits
def memory_circuit(d: int, placement: str, pi: str, p: float, noise: str = "standard", flagged: str = "own",
                   detectors: str = "sector", basis: str = "Z", rounds: int | None = None) -> stim.Circuit:
    """Memory experiment of ``experiments/memory`` with two more options.

    flagged     'own': flags only on the gadgets whose hook errors flip the observable (X-type
                gadgets for basis Z), as in experiments/memory.  'XZ': flags on both types.
    detectors   'sector': only the detectors that see the errors which flip the observable (for
                basis Z: Z syndromes and the flags of the X-type gadgets), as in
                experiments/memory.  'all': every detector of the circuit.
    noise       'standard' (with idle errors) or 'noidle' (every DEPOLARIZE1 removed).
    """
    if flagged == "own":
        flagged = {"Z": "X", "X": "Z"}[basis]
    circuit = tfc.build_circuit(d, pi_from_string(pi), placement, rounds=(True,) * (rounds or ROUNDS[d]),
                                noise=tfc.Noise("depolarize", p), final_noisy=True, basis=basis, flagged=flagged)
    keep = {"Z": (tfc.DET_Z_SYNDROME, tfc.DET_X_GADGET_FLAG), "X": (tfc.DET_X_SYNDROME, tfc.DET_Z_GADGET_FLAG)}[basis]
    out = stim.Circuit()
    for instruction in circuit:
        if (detectors == "sector" and instruction.name == "DETECTOR"
                and int(instruction.gate_args_copy()[0]) not in keep):
            continue
        if noise == "noidle" and instruction.name == "DEPOLARIZE1":
            continue
        out.append(instruction)
    return out


# --------------------------------------------------------------------------- fault table
_COMPONENTS = {"X_ERROR": ["X"], "Z_ERROR": ["Z"], "DEPOLARIZE1": ["X", "Y", "Z"],
               "DEPOLARIZE2": [a + b for a in "IXYZ" for b in "IXYZ"][1:]}


@dataclass
class Faults:
    """class 0 is the trivial effect.  ``count[l, a]`` = number of components of location l
    with class a (integer, sparse); ``k[l]`` = number of components of location l."""
    n_detectors: int
    n_locations: int
    detectors: np.ndarray      # (classes, detectors) uint8
    observable: np.ndarray     # (classes,) uint8
    count: scipy.sparse.csr_matrix
    k: np.ndarray
    rate: np.ndarray           # expected number of occurrences of each class divided by p
    coordinates: list          # detector coordinates

    @property
    def n_classes(self) -> int:
        return len(self.observable)


def fault_table(circuit: stim.Circuit) -> Faults:
    """Propagate an X and a Z at every location, one per instance of a flip simulator."""
    instructions = list(circuit.flattened())
    # generators: (instruction index, qubit or measurement target, Pauli)
    slot: dict[tuple[int, int, str], int] = {}
    locations = []             # (component -> list of generator slots)

    def generator(i, q, pauli):
        return slot.setdefault((i, q, pauli), len(slot))

    def of(i, q, pauli):
        return [generator(i, q, c) for c in {"I": "", "X": "X", "Z": "Z", "Y": "XZ"}[pauli]]

    for i, ins in enumerate(instructions):
        targets = [t.value for t in ins.targets_copy()] if ins.name in _COMPONENTS or ins.name in ("M", "MX") else []
        if ins.name in ("X_ERROR", "Z_ERROR", "DEPOLARIZE1"):
            for q in targets:
                locations.append([of(i, q, pauli) for pauli in _COMPONENTS[ins.name]])
        elif ins.name == "DEPOLARIZE2":
            for a, b in zip(targets[0::2], targets[1::2]):
                locations.append([of(i, a, p[0]) + of(i, b, p[1]) for p in _COMPONENTS["DEPOLARIZE2"]])
        elif ins.name in ("M", "MX") and ins.gate_args_copy():
            for q in targets:
                locations.append([[generator(i, q, "flip")]])
        elif ins.name not in ("R", "RX", "M", "MX", "CX", "TICK", "DETECTOR", "OBSERVABLE_INCLUDE", "QUBIT_COORDS"):
            raise ValueError(f"instruction {ins.name} is not handled")
    simulator = stim.FlipSimulator(batch_size=len(slot), disable_stabilizer_randomization=True,
                                   num_qubits=circuit.num_qubits)
    at: dict[int, list] = {}
    for (i, q, pauli), s in slot.items():
        at.setdefault(i, []).append((q, pauli, s))

    for i, ins in enumerate(instructions):
        if ins.name in _COMPONENTS:
            masks = {}
            for q, pauli, s in at.get(i, ()):
                masks.setdefault(pauli, np.zeros((circuit.num_qubits, len(slot)), dtype=bool))[q, s] = True
            for pauli, mask in masks.items():
                simulator.broadcast_pauli_errors(pauli=pauli, mask=mask)
        elif ins.name in ("M", "MX"):
            # a result flip is the error that anticommutes with the basis, before and after
            letter = "X" if ins.name == "M" else "Z"
            mask = np.zeros((circuit.num_qubits, len(slot)), dtype=bool)
            for q, _, s in at.get(i, ()):
                mask[q, s] = True
            simulator.broadcast_pauli_errors(pauli=letter, mask=mask)
            simulator.do(stim.CircuitInstruction(ins.name, ins.targets_copy()))
            simulator.broadcast_pauli_errors(pauli=letter, mask=mask)
        else:
            simulator.do(ins)
    # rows: generators; columns: detectors, then the observable
    flips = np.concatenate([simulator.get_detector_flips(), simulator.get_observable_flips()]).T.astype(np.uint8)
    n_det = circuit.num_detectors
    assert flips.shape[1] == n_det + 1, "one observable expected"
    k = np.array([len(components) for components in locations])
    effect = np.zeros((int(k.sum()), n_det + 1), dtype=np.uint8)
    row = 0
    for components in locations:
        for generators in components:
            for g in generators:
                effect[row] ^= flips[g]
            row += 1
    # sorted as integers with the observable as the highest bit, the column order of memlib
    # (BP+OSD depends slightly on the order of the columns)
    classes, inverse = np.unique(np.vstack([np.zeros((1, n_det + 1), np.uint8), effect])[:, ::-1], axis=0,
                                 return_inverse=True)
    classes = classes[:, ::-1]
    inverse = inverse.ravel()
    assert inverse[0] == 0 and not classes[0].any()
    location = np.repeat(np.arange(len(k)), k)
    count = scipy.sparse.coo_matrix((np.ones(len(location), dtype=np.int64), (location, inverse[1:])),
                                    shape=(len(k), len(classes))).tocsr()
    # summed fault by fault as in memlib: BP+OSD is sensitive to rounding of the priors (README)
    rate = np.zeros(len(classes))
    np.add.at(rate, inverse[1:], np.repeat(1.0 / k, k))
    coordinates = circuit.get_detector_coordinates()
    return Faults(n_det, len(k), classes[:, :n_det], classes[:, n_det], count, k, rate,
                  [coordinates[i] for i in range(n_det)])


# --------------------------------------------------------------------------- packed syndromes
def pack(bits: np.ndarray) -> np.ndarray:
    """(n, detectors) 0/1 -> (n, words) uint64; XOR of rows is XOR of packed rows."""
    padded = np.zeros((len(bits), 64 * math.ceil(max(bits.shape[1], 1) / 64)), dtype=np.uint8)
    padded[:, :bits.shape[1]] = bits
    return np.packbits(padded, axis=1, bitorder="little").view(np.uint64)


def unpack(words: np.ndarray, n_detectors: int) -> np.ndarray:
    return np.unpackbits(words.view(np.uint8).reshape(len(words), -1), axis=1, bitorder="little")[:, :n_detectors]


def unique_rows(words: np.ndarray):
    """np.unique(axis=0) with inverse, on uint64 words (sorted by the last word first)."""
    order = np.lexsort(words.T)
    ordered = words[order]
    new = np.ones(len(words), dtype=bool)
    new[1:] = np.any(ordered[1:] != ordered[:-1], axis=1)
    inverse = np.empty(len(words), dtype=np.int64)
    inverse[order] = np.cumsum(new) - 1
    return ordered[new], inverse


# --------------------------------------------------------------------------- enumeration
class FaultSets:
    """All sets of at most ``max_weight`` faults, grouped by classes.

    For w faults at w different locations with classes a <= b <= c the number of such sets is
    an integer, obtained by inclusion-exclusion over coinciding locations; ``probability`` is
    the chance of the class set given that exactly w random locations fail.
    Sets with a trivial fault (class 0) are included: they behave as a smaller set.
    """

    def __init__(self, faults: Faults, max_weight: int):
        self.faults = faults
        self.max_weight = max_weight
        words, obs = pack(faults.detectors), faults.observable
        m = faults.n_classes
        self.members, self.syndrome_id, self.obs = {}, {}, {}
        blocks = []
        for w in range(1, max_weight + 1):
            if w == 1:
                members = np.arange(m, dtype=np.int32)[:, None]
            else:
                # (previous set, new class) with the new class >= the last one
                last = previous[:, -1]
                repeat = m - last
                index = np.repeat(np.arange(len(previous)), repeat)
                offset = np.arange(len(index)) - np.repeat(np.cumsum(repeat) - repeat, repeat)
                members = np.concatenate([previous[index], (last[index] + offset)[:, None].astype(np.int32)], axis=1)
            syndrome = words[members[:, 0]].copy()
            o = obs[members[:, 0]].copy()
            for j in range(1, w):
                syndrome ^= words[members[:, j]]
                o ^= obs[members[:, j]]
            self.members[w], self.obs[w] = members, o
            blocks.append(syndrome)
            previous = members
        self.unique, inverse = unique_rows(np.concatenate(blocks))
        start = 0
        for w in range(1, max_weight + 1):
            self.syndrome_id[w] = inverse[start: start + len(self.members[w])]
            start += len(self.members[w])

    def syndromes(self) -> np.ndarray:
        return unpack(self.unique, self.faults.n_detectors)

    def multiplicity(self, members: np.ndarray, rates: bool = False) -> np.ndarray:
        """Number of sets of faults (or, with ``rates``, their summed probability per choice of
        locations) that realise each row of classes."""
        c = self.faults.count
        if rates:
            c = scipy.sparse.diags(1.0 / self.faults.k) @ c
        c = np.asarray(c.todense())
        n = c.sum(axis=0)
        w = members.shape[1]
        if w == 1:
            return n[members[:, 0]]
        pair = c.T @ c
        a, b = members[:, 0], members[:, 1]
        if w == 2:
            ordered = n[a] * n[b] - pair[a, b]
            return ordered / np.where(a == b, 2, 1) if rates else ordered // np.where(a == b, 2, 1)
        e = members[:, 2]
        triple = np.empty(len(members), dtype=c.dtype)
        for s in range(0, len(members), 20000):
            t = slice(s, s + 20000)
            triple[t] = np.einsum("ij,ij,ij->j", c[:, a[t]], c[:, b[t]], c[:, e[t]])
        ordered = n[a] * n[b] * n[e] - n[e] * pair[a, b] - n[b] * pair[a, e] - n[a] * pair[b, e] + 2 * triple
        symmetry = np.where((a == b) & (b == e), 6, np.where((a == b) | (b == e), 2, 1))
        return ordered / symmetry if rates else ordered // symmetry

    def total(self, w: int) -> int:
        """Number of all sets of w faults at different locations."""
        e = [1] + [0] * w      # elementary symmetric polynomials of the k's
        for k in self.faults.k.tolist():
            for j in range(w, 0, -1):
                e[j] += e[j - 1] * k
        return e[w]

    def count_failures(self, prediction: np.ndarray) -> dict:
        """``prediction``: decoder output for ``self.unique``.  Exact counts for each w."""
        out = {}
        for w in range(1, self.max_weight + 1):
            wrong = np.flatnonzero(prediction[self.syndrome_id[w]] != self.obs[w])
            sets = self.multiplicity(self.members[w][wrong]) if len(wrong) else np.zeros(0, dtype=np.int64)
            wrong = wrong[sets > 0]
            f = 0.0
            if len(wrong):
                f = float(self.multiplicity(self.members[w][wrong], rates=True).sum()) / math.comb(self.faults.n_locations, w)
            out[w] = dict(failing_sets=int(sets.sum()), sets=self.total(w),
                          failing_syndromes=int(len(np.unique(self.syndrome_id[w][wrong]))),
                          give_up_syndromes=int(np.sum(prediction[np.unique(self.syndrome_id[w][wrong])] == GIVE_UP)) if len(wrong) else 0,
                          f=f)
        return out


# --------------------------------------------------------------------------- decoders
class Decoder:
    """``decode(bits)``: (n, detectors) uint8 -> (n,) int8 with 0, 1 or GIVE_UP."""

    def __init__(self, faults: Faults, prior: float | None):
        """prior p: the priors are rate * p.  prior None is not a model of the noise: every
        class gets the same prior 1e-3, so that the most likely error is one of minimum weight."""
        self.H = faults.detectors[1:].T                     # detectors x classes
        self.L = faults.observable[1:]
        self.priors = np.full(len(self.L), 1e-3) if prior is None else np.minimum(faults.rate[1:] * prior, 0.45)

    def dem(self, faults: Faults) -> stim.DetectorErrorModel:
        """One independent error per class, with the detector coordinates of the circuit."""
        lines = [f"detector({', '.join(map(str, c))}) D{i}" for i, c in enumerate(faults.coordinates)]
        for column, observable, q in zip(self.H.T, self.L, self.priors):
            lines.append(f"error({float(q)!r}) " + " ".join(f"D{i}" for i in np.flatnonzero(column))
                         + (" L0" if observable else ""))
        return stim.DetectorErrorModel("\n".join(lines))

    def decode(self, bits: np.ndarray) -> np.ndarray:
        raise NotImplementedError


class BpOsd(Decoder):
    """The BP+OSD of experiments/memory: package ldpc 2.4.1, same defaults."""

    def __init__(self, faults, prior, max_iter=100, osd_order=10, bp_method="minimum_sum", osd_method="OSD_CS",
                 ms_scaling_factor=0.625):
        super().__init__(faults, prior)
        from ldpc import BpOsdDecoder
        self.decoder = BpOsdDecoder(scipy.sparse.csr_matrix(self.H), error_channel=list(self.priors), max_iter=max_iter,
                                    bp_method=bp_method, ms_scaling_factor=ms_scaling_factor, schedule="parallel",
                                    osd_method=osd_method, osd_order=osd_order)

    def decode(self, bits):
        return np.array([int(self.decoder.decode(s) @ self.L) & 1 if s.any() else 0 for s in bits], dtype=np.int8)


class Tesseract(Decoder):
    """tesseract-decoder.  A shot flagged ``low_confidence`` (search ended without a solution)
    counts as GIVE_UP.  beam None: no beam."""

    def __init__(self, faults, prior, beam=5, climbing=False, orders=0, order_method="DetBFS", pqlimit=200_000,
                 no_revisit=True, seed=1):
        super().__init__(faults, prior)
        import tesseract_decoder as td
        dem = self.dem(faults)
        det_orders = [] if orders == 0 else td.utils.build_det_orders(
            dem, orders, method=getattr(td.utils.DetOrder, order_method), seed=seed)
        config = td.tesseract.TesseractConfig(
            dem=dem, det_beam=td.tesseract.INF_DET_BEAM if beam is None else beam, beam_climbing=climbing,
            no_revisit_dets=no_revisit, merge_errors=True, pqlimit=pqlimit, det_orders=det_orders)
        self.decoder = td.tesseract.TesseractDecoder(config)

    def decode(self, bits):
        out = np.zeros(len(bits), dtype=np.int8)
        self.n_errors = np.zeros(len(bits), dtype=np.int64)
        for i, s in enumerate(bits.astype(bool)):
            errors = self.decoder.decode_to_errors(s)
            if self.decoder.low_confidence_flag:
                out[i] = GIVE_UP
                continue
            out[i] = int(self.L[errors].sum()) & 1
            self.n_errors[i] = len(errors)
        return out


class RelayBp(Decoder):
    """relay-bp, 64-bit floats.  A shot without a converged solution counts as GIVE_UP."""

    def __init__(self, faults, prior, gamma0=0.1, pre_iter=60, num_sets=60, set_max_iter=60,
                 gamma=(-0.24, 0.66), stop_nconv=5, alpha=None):
        super().__init__(faults, prior)
        import relay_bp
        self.decoder = relay_bp.RelayDecoderF64(
            scipy.sparse.csr_matrix(self.H), error_priors=self.priors.astype(np.float64), gamma0=gamma0, alpha=alpha,
            pre_iter=pre_iter, num_sets=num_sets, set_max_iter=set_max_iter, gamma_dist_interval=tuple(gamma),
            stop_nconv=stop_nconv, stopping_criterion="nconv")

    def decode(self, bits):
        errors = np.asarray(self.decoder.decode_batch(bits.astype(np.uint8)))
        solved = np.all(((errors @ self.H.T) & 1) == bits, axis=1)
        return np.where(solved, (errors @ self.L) & 1, GIVE_UP).astype(np.int8)


class Frontier(Decoder):
    """guided-frontier 1.1.2.  beta = 0: the pruning score uses the priors only (Frontier);
    beta > 0: it is corrected by belief propagation (Guided Frontier; the package default is
    beta = 0.75).  screen: the acceptance threshold of the initial BP stage, None = no such stage.
    two_sector (circuits with all detectors, basis Z): the detectors that see X errors are the
    target sector and the others only update its priors, the normal use of the package for CSS
    codes; otherwise all detectors form one sector.
    A shot that does not converge counts as GIVE_UP."""

    def __init__(self, faults, prior, beta=0.75, screen=1.5, K=8192, deltas=(13.0, 22.0), block_size=4,
                 two_sector=False):
        super().__init__(faults, prior)
        from guided_frontier import FrontierDecoder
        settings = dict(m_screen=screen, K=K, deltas=tuple(deltas), beta=beta, block_size=block_size)
        kinds = np.array([c[0] for c in faults.coordinates])
        self.two_sector = two_sector
        if two_sector:
            target = (kinds == tfc.DET_Z_SYNDROME) | (kinds == tfc.DET_X_GADGET_FLAG)
            self.decoder = FrontierDecoder.from_dem(self.dem(faults), target, **settings)
        else:
            self.decoder = FrontierDecoder.from_parity_check(
                scipy.sparse.csr_matrix(self.H), scipy.sparse.csr_matrix(self.L[None, :]), self.priors, **settings)

    def decode(self, bits):
        predictions, converged, _ = self.decoder.decode_batch(bits.astype(np.uint8), use_complementary=self.two_sector)
        return np.where(converged, predictions[:, 0], GIVE_UP).astype(np.int8)


class LookupTable(Decoder):
    """Exact minimum-weight decoder for syndromes of at most ``max_weight`` faults, for circuits
    with any number of detectors.  Among the minimum-weight explanations it takes the
    observable with the larger summed product of rates, ties 0, like memlib.MinWeightDecoder."""

    def __init__(self, faults, max_weight=2, sets: FaultSets | None = None):
        super().__init__(faults, None)
        sets = sets or FaultSets(faults, max_weight)
        rate = faults.rate
        n = len(sets.unique)
        table, weight = np.zeros((n, 2)), np.full(n, 99, dtype=np.int64)
        zero = ~sets.unique.any(axis=1)
        table[zero, 0], weight[zero] = 1.0, 0
        for w in range(1, max_weight + 1):
            members = sets.members[w]
            proper = (members[:, 0] > 0) & np.all(members[:, 1:] > members[:, :-1], axis=1)
            ids = sets.syndrome_id[w]
            use = proper & (weight[ids] > w)
            np.add.at(table, (ids[use], sets.obs[w][use]), np.prod(rate[members[use]], axis=1))
            weight[ids[use]] = w
        self.keys = {row.tobytes(): i for i, row in enumerate(sets.unique)}
        self.table, self.weight = table, weight

    def decode(self, bits):
        ids = [self.keys.get(row.tobytes(), -1) for row in pack(bits)]
        return np.array([GIVE_UP if i < 0 else int(self.table[i, 1] > self.table[i, 0]) for i in ids], dtype=np.int8)


class MemlibTable(Decoder):
    """memlib.MinWeightDecoder behind this interface: exact minimum-weight decoder,
    at most 63 detectors.  Syndromes that need more than 6 faults are GIVE_UP."""

    def __init__(self, faults, max_table_weight=3):
        import memlib as ml
        words = pack(faults.detectors)[:, 0]
        effect = words | (faults.observable.astype(np.uint64) << np.uint64(63))
        model = ml.FaultModel(faults.n_locations, None, None, faults.k, [], effect, faults.rate, faults.n_detectors)
        self.decoder = ml.MinWeightDecoder(model, max_table_weight)

    def decode(self, bits):
        return self.decoder.decode(pack(bits)[:, 0])


DECODERS = {"bposd": BpOsd, "tesseract": Tesseract, "relay": RelayBp, "frontier": Frontier}


def make(name: str, faults: Faults, prior: float | None, **settings) -> Decoder:
    return DECODERS[name](faults, prior, **settings)


def test(decoder: Decoder, sets: FaultSets, chunk: int = 20000) -> dict:
    """Decode every distinct syndrome once and count the failing fault sets."""
    bits = sets.syndromes()
    start = time.process_time()
    prediction = np.concatenate([decoder.decode(bits[i: i + chunk]) for i in range(0, len(bits), chunk)])
    seconds = time.process_time() - start
    return dict(by_weight=sets.count_failures(prediction), n_syndromes=len(bits),
                ms_per_syndrome=1000 * seconds / len(bits), prediction=prediction)
