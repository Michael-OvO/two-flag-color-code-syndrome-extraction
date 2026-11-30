"""Stim circuits for the machine checks (a helper module, not a check).

The circuits are built directly from the text of the assumptions
(as:xgadget, as:flags, as:zgadget, as:rounds, as:aligned, as:memory) and of
Definition (placements and schedules); nothing here uses the column model of
``common.py`` (``events``, ``suffix_columns``, ``column_list``).  The only
thing this module takes from the rest of the checks is the table of code
supports (Assumption as:code).

In particular the exact search over the symptoms of a detector error model,
:func:`min_weight`, is written here and does not call ``mitm_min_bad`` of
``lib/bruteforce.py``, which the column-side checks use.  The two searches
rest on the same principle (a minimum set splits into two halves that meet
in the middle) and share no code: they enumerate subsets in a different way,
keep different tables (here: all XORs of *at most* a symptoms; there: the
distinct XORs of *exactly* s keys) and are tested against each other and
against plain enumeration in ``proof/tests/test_meet_in_the_middle.py``.

Conventions taken from the text:
  * X-check gadget of row j: ancilla RX, flags R, CNOT(ancilla -> target) for
    its events in event order, ancilla MX, flags M;
  * Z-check gadget: the Hadamard dual (ancilla R, flags RX,
    CNOT(target -> ancilla), ancilla M, flags MX), optionally with the
    reversed event order, optionally without flags;
  * the g-th letter D of a placement string is a CNOT to the support qubit
    with local index pi[g]; '1', '2' are the two flags; the weight-4 event
    order is D F D D F D in listed support order.

Noise: DEPOLARIZE1 after every reset (data included), DEPOLARIZE2 after every
CNOT, a flip before every noisy measurement (X_ERROR before M, Z_ERROR before
MX), optionally DEPOLARIZE1 on the data at the start of every round and on
every idle qubit after every CNOT.  The detector error model is taken with
``decompose_errors=False``: every Pauli component of every channel is one
mechanism, so a minimum set of mechanisms with empty symptom and odd
observable parity is a minimum undetectable logical fault set (every
location's fault set together with the identity is a group).

Stim raises ``ValueError`` when a detector or observable is not
deterministic in the noiseless circuit; :func:`is_deterministic` reports it.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from math import comb

import numpy as np
import stim

from common import SUPPORTS

W4_STRING = "DFDDFD"
P_NOISE = 1e-3


def gadget_targets(support, pi, seq) -> list:
    """Targets of a gadget in event order: ('d', qubit) or ('f', flag number)."""
    string = W4_STRING if len(support) == 4 else seq
    order = (0, 1, 2, 3) if len(support) == 4 else pi
    out, n_data = [], 0
    for ch in string:
        if ch == "D":
            out.append(("d", support[order[n_data]]))
            n_data += 1
        elif ch == "F":
            out.append(("f", 0))
        else:
            out.append(("f", int(ch) - 1))
    return out


@dataclass
class Gadget:
    kind: str                       # 'X' or 'Z'
    row: int
    ancilla: int
    flags: list[int]
    cnots: list[tuple[int, int]]    # (control, target) in event order


class RoundSpec:
    """The gadgets of one round: every X-check gadget, then every Z-check
    gadget, on fresh ancillas and flags numbered from ``first_qubit``."""

    def __init__(self, d, pi, seq, first_qubit, *, z_flags=True, zrev=False):
        self.n, self.rows = SUPPORTS[d]
        self.gadgets: list[Gadget] = []
        self.next_qubit = first_qubit
        for kind in "XZ":
            for row, support in enumerate(self.rows):
                has_flags = kind == "X" or z_flags
                ancilla = self._new_qubit()
                flags = [self._new_qubit() for _ in range(1 if len(support) == 4 else 2)] if has_flags else []
                targets = gadget_targets(support, pi, seq)
                if kind == "Z" and zrev:
                    targets = targets[::-1]
                cnots = []
                for target_kind, x in targets:
                    if target_kind == "f" and not has_flags:
                        continue
                    other = x if target_kind == "d" else flags[x]
                    cnots.append((ancilla, other) if kind == "X" else (other, ancilla))
                self.gadgets.append(Gadget(kind, row, ancilla, flags, cnots))

    def _new_qubit(self) -> int:
        self.next_qubit += 1
        return self.next_qubit - 1

    def index(self, kind, row) -> int:
        return next(i for i, g in enumerate(self.gadgets) if g.kind == kind and g.row == row)

    def sequence(self, order, seed=0, pair=None):
        """CNOTs of the round in time order as (gadget index, (control, target)).

        order: 'XZ' | 'ZX' (sub-rounds); 'alt' (X_0 Z_0 X_1 Z_1 ...); 'perm'
        (a random order of whole gadgets); 'pair' (sub-rounds, except that the
        Z-check gadget of row pair[1] runs at CNOT level inside the X-check
        gadget of row pair[0], after its first pair[2] CNOTs); 'random' (a
        random CNOT-level interleaving of all gadgets)."""
        gadgets = self.gadgets
        X = [self.index("X", row) for row in range(len(self.rows))]
        Z = [self.index("Z", row) for row in range(len(self.rows))]
        rng = random.Random(seed)

        def whole(i):
            return [(i, cnot) for cnot in gadgets[i].cnots]

        if order in ("XZ", "ZX", "alt", "perm"):
            if order == "XZ":
                gadget_order = X + Z
            elif order == "ZX":
                gadget_order = Z + X
            elif order == "alt":
                gadget_order = [i for pair_of_gadgets in zip(X, Z) for i in pair_of_gadgets]
            else:
                gadget_order = X + Z
                rng.shuffle(gadget_order)
            return [step for i in gadget_order for step in whole(i)]
        if order == "pair":
            host_row, guest_row, cut = pair
            host, guest = X[host_row], Z[guest_row]
            out = []
            for i in X:
                if i == host:
                    out += whole(host)[:cut] + whole(guest) + whole(host)[cut:]
                else:
                    out += whole(i)
            for i in Z:
                if i != guest:
                    out += whole(i)
            return out
        if order == "random":
            done = [0] * len(gadgets)
            unfinished = [i for i in range(len(gadgets)) if gadgets[i].cnots]
            out = []
            while unfinished:
                i = rng.choice(unfinished)
                out.append((i, gadgets[i].cnots[done[i]]))
                done[i] += 1
                if done[i] == len(gadgets[i].cnots):
                    unfinished.remove(i)
            return out
        raise ValueError(order)

    def crossing_counts(self, seq_cnots):
        """{(j, k): number of q in supp h_j & supp h_k whose Z-check CNOT (row k)
        precedes the X-check CNOT (row j)} for the given CNOT time order."""
        when = {}
        for t, (i, (control, target)) in enumerate(seq_cnots):
            gadget = self.gadgets[i]
            if gadget.kind == "X" and target < self.n:
                when[("X", gadget.row, target)] = t
            elif gadget.kind == "Z" and control < self.n:
                when[("Z", gadget.row, control)] = t
        out = {}
        for j, support_j in enumerate(self.rows):
            for k, support_k in enumerate(self.rows):
                shared = set(support_j) & set(support_k)
                out[(j, k)] = sum(when[("Z", k, q)] < when[("X", j, q)] for q in shared)
        return out


def crossing_ok(spec: RoundSpec, seq_cnots) -> bool:
    """The crossing condition of Assumption as:rounds: every count is even."""
    return all(count % 2 == 0 for count in spec.crossing_counts(seq_cnots).values())


def round_layout(d, pi, seq, order, *, seed=0, pair=None):
    """(RoundSpec, CNOT time order) of the round that the circuit builders
    below use, without building a circuit."""
    spec = RoundSpec(d, pi, seq, first_qubit=SUPPORTS[d][0])
    return spec, spec.sequence(order, seed=seed, pair=pair)


class Builder:
    """Collects a circuit as lines of Stim text, and the tag of every
    measurement in record order.

    Parsing the text once is far faster than one ``stim.Circuit.append`` per
    instruction and gives the same circuit."""

    def __init__(self):
        self.lines: list[str] = []
        self.meas: list[tuple] = []

    def gate(self, name, qubits, p=None) -> None:
        argument = "" if p is None else f"({p!r})"
        self.lines.append(f"{name}{argument} " + " ".join(map(str, qubits)))

    def measure(self, basis, qubits, tags, p) -> None:
        for q, tag in zip(qubits, tags):
            if p:
                self.gate("X_ERROR" if basis == "Z" else "Z_ERROR", [q], p)
            self.gate("M" if basis == "Z" else "MX", [q])
            self.meas.append(tag)

    def index_of_tag(self) -> dict:
        return {tag: i for i, tag in enumerate(self.meas)}

    def detector(self, measurement_indices) -> None:
        self.lines.append("DETECTOR " + " ".join(self._rec(i) for i in measurement_indices))

    def observable(self, measurement_indices) -> None:
        self.lines.append("OBSERVABLE_INCLUDE(0) " + " ".join(self._rec(i) for i in measurement_indices))

    def _rec(self, i) -> str:
        """Stim addresses measurement i relative to the end of the record."""
        return f"rec[{i - len(self.meas)}]"

    def circuit(self) -> stim.Circuit:
        return stim.Circuit("\n".join(self.lines))


def emit_round(b: Builder, spec: RoundSpec, seq_cnots, t, *, p=P_NOISE, idle=False):
    """Preparations, CNOTs (with noise) and measurements of round t."""
    alive = list(range(spec.n))
    for g in spec.gadgets:
        ancilla_reset, flag_reset = ("RX", "R") if g.kind == "X" else ("R", "RX")
        b.gate(ancilla_reset, [g.ancilla])
        if g.flags:
            b.gate(flag_reset, g.flags)
        qubits = [g.ancilla] + g.flags
        if p:
            b.gate("DEPOLARIZE1", qubits, p)
        alive += qubits
    for _, (control, target) in seq_cnots:
        b.gate("CX", [control, target])
        if p:
            b.gate("DEPOLARIZE2", [control, target], p)
            if idle:
                b.gate("DEPOLARIZE1", [q for q in alive if q != control and q != target], p)
    for g in spec.gadgets:
        flag_range = range(len(g.flags))
        if g.kind == "X":
            b.measure("X", [g.ancilla], [("xanc", t, g.row)], p)
            b.measure("Z", g.flags, [("xflag", t, g.row, f) for f in flag_range], p)
        else:
            b.measure("Z", [g.ancilla], [("zanc", t, g.row)], p)
            b.measure("X", g.flags, [("zflag", t, g.row, f) for f in flag_range], p)


def one_round_circuit(d, pi, seq, *, sector="X", order="XZ", seed=0, pair=None, data_noise=True,
                      idle=False, zrev=False, z_flags=True, x_gadgets_only=False, p=P_NOISE):
    """The one-round ("aligned syndromes") model as a stim circuit.

    sector 'X': data in |0>, one noisy round, perfect Z readout; detectors are
    the X-check flag outcomes and the rows of H on the readout, the observable
    is the readout parity.  sector 'Z': the dual (data |+>, perfect X readout,
    Z-check flags).  The ancilla outcomes of the noisy round are not used."""
    n, rows = SUPPORTS[d]
    b = Builder()
    data = list(range(n))
    b.gate("R" if sector == "X" else "RX", data)
    if data_noise and p:
        b.gate("DEPOLARIZE1", data, p)
    spec = RoundSpec(d, pi, seq, first_qubit=n, z_flags=z_flags, zrev=zrev)
    if x_gadgets_only:
        spec.gadgets = [g for g in spec.gadgets if g.kind == "X"]
        seq_cnots = [(i, cnot) for i, g in enumerate(spec.gadgets) for cnot in g.cnots]
    else:
        seq_cnots = spec.sequence(order, seed=seed, pair=pair)
    emit_round(b, spec, seq_cnots, 0, p=p, idle=idle)
    b.measure("Z" if sector == "X" else "X", data, [("read", q) for q in data], 0)
    index = b.index_of_tag()
    flag_kind = "xflag" if sector == "X" else "zflag"
    for tag, i in index.items():
        if tag[0] == flag_kind:
            b.detector([i])
    for support in rows:
        b.detector([index[("read", q)] for q in support])
    b.observable([index[("read", q)] for q in data])
    return b.circuit()


def memory_circuit(d, pi, seq, R, *, order="XZ", seed=0, pair=None, idle=False, zrev=False, z_flags=True,
                   round_data_noise=True, p=P_NOISE):
    """The R-round Z-memory experiment of Assumption as:memory (X sector).

    Detectors: D_{t,k} = m_{t,k} + m_{t-1,k} (m_0 = 0), every X-check flag
    outcome, D_fin,k = (H r)_k + m_{R,k}; observable: parity of the readout r.
    Noisy data preparation, noisy rounds (the same interleaving in every
    round) and a noisy readout.  Returns (circuit, [(RoundSpec, CNOT order) per round])."""
    n, rows = SUPPORTS[d]
    b = Builder()
    data = list(range(n))
    b.gate("R", data)
    if p:
        b.gate("DEPOLARIZE1", data, p)
    specs = []
    next_qubit = n
    for t in range(R):
        if round_data_noise and t > 0 and p:
            b.gate("DEPOLARIZE1", data, p)
        spec = RoundSpec(d, pi, seq, first_qubit=next_qubit, z_flags=z_flags, zrev=zrev)
        next_qubit = spec.next_qubit
        seq_cnots = spec.sequence(order, seed=seed, pair=pair)
        specs.append((spec, seq_cnots))
        emit_round(b, spec, seq_cnots, t, p=p, idle=idle)
    b.measure("Z", data, [("read", q) for q in data], p)
    index = b.index_of_tag()
    for t in range(R):
        for k in range(len(rows)):
            b.detector([index[("zanc", t, k)]] + ([index[("zanc", t - 1, k)]] if t > 0 else []))
        for tag, i in index.items():
            if tag[0] == "xflag" and tag[1] == t:
                b.detector([i])
    for k, support in enumerate(rows):
        b.detector([index[("read", q)] for q in support] + [index[("zanc", R - 1, k)]])
    b.observable([index[("read", q)] for q in data])
    return b.circuit(), specs


def is_deterministic(circuit) -> bool:
    try:
        circuit.detector_error_model(decompose_errors=False)
        return True
    except ValueError:
        return False


def dem_keys(circuit) -> list[int]:
    """Distinct nonzero symptoms of the DEM mechanisms: bit 0 = observable 0,
    bit 1 + i = detector i."""
    dem = circuit.detector_error_model(decompose_errors=False)
    keys = set()
    for instruction in dem.flattened():
        if instruction.type != "error":
            continue
        key = 0
        for target in instruction.targets_copy():
            if target.is_relative_detector_id():
                key ^= 1 << (1 + target.val)
            elif target.is_logical_observable_id():
                key ^= 1
        if key:
            keys.add(key)
    if keys and max(keys).bit_length() > 64:
        raise ValueError("more than 63 detectors: keys do not fit in 64 bits")
    return sorted(keys)


# ------------------------------------------------------------------ exact search over symptoms
OBSERVABLE_BIT = np.uint64(1)       # bit 0 of a symptom key (see dem_keys)


class SymptomXors:
    """The XORs of at most a distinct symptoms, a = 0, 1, 2, ..., built on demand.

    ``within(a)`` is the sorted array of the XOR of every set of at most a
    distinct symptoms, one entry per set (equal XORs are not merged)."""

    def __init__(self, symptoms):
        self.symptoms = np.array(sorted({int(key) for key in symptoms if key}), dtype=np.uint64)
        # The XOR of every set of exactly len(_within) - 1 symptoms, one entry per set, in
        # colexicographic order: sets are ordered by their largest symptom index, then by the rest.
        self._exactly = np.zeros(1, dtype=np.uint64)
        self._within = [np.zeros(1, dtype=np.uint64)]

    def within(self, size: int) -> np.ndarray:
        while len(self._within) <= size:
            self._exactly = self._one_more_symptom(self._exactly, len(self._within))
            merged = np.concatenate([self._within[-1], self._exactly])
            merged.sort()
            self._within.append(merged)
        return self._within[size]

    def _one_more_symptom(self, smaller: np.ndarray, size: int) -> np.ndarray:
        """The XORs of all ``size``-element sets from those of all (size - 1)-element sets.

        A set whose largest index is j is {j} plus a (size - 1)-element set of
        indices below j.  In colexicographic order those are the first
        C(j, size - 1) entries of ``smaller``, so the new array is again in
        colexicographic order."""
        n = len(self.symptoms)
        out = np.empty(comb(n, size), dtype=np.uint64)
        filled = 0
        for j in range(size - 1, n):
            count = comb(j, size - 1)
            np.bitwise_xor(smaller[:count], self.symptoms[j], out=out[filled:filled + count])
            filled += count
        assert filled == len(out)
        return out


def _meet(fewer: np.ndarray, more: np.ndarray) -> bool:
    """Is there u in ``fewer`` with u ^ OBSERVABLE_BIT in ``more``?  Both arrays are sorted."""
    if fewer is more:
        # u and u ^ 1 differ only in the lowest bit, so no other value lies between them
        return bool(np.any(more[1:] ^ more[:-1] == OBSERVABLE_BIT))
    partners = fewer ^ OBSERVABLE_BIT
    position = np.minimum(np.searchsorted(more, partners), len(more) - 1)
    return bool(np.any(more[position] == partners))


def min_weight(keys, bound) -> int:
    """Exact minimum number of mechanisms with empty symptom and odd observable
    parity, if it is <= bound; otherwise bound + 1.

    ``keys`` are symptom keys as returned by :func:`dem_keys`.  A set of
    mechanisms is an undetectable logical fault set iff the XOR of its keys
    is 1 (only the observable bit).

    Claim: such a set of at most w mechanisms exists iff some u is the XOR of
    at most floor(w/2) keys while u ^ 1 is the XOR of at most ceil(w/2) keys.
    "Only if": split the set into two parts of at most floor(w/2) and at most
    ceil(w/2) keys; their XORs differ exactly in bit 0.  "If": the symmetric
    difference of the two key sets has XOR 1 and at most w elements, and it
    is not empty because its XOR is not 0.  The loop below therefore returns
    the first w for which a set exists, i.e. the minimum."""
    xors = SymptomXors(keys)
    for weight in range(1, bound + 1):
        if _meet(xors.within(weight // 2), xors.within(weight - weight // 2)):
            return weight
    return bound + 1
