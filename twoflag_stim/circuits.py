"""Physical Stim circuits for the 4.8.8 color code with flagged syndrome extraction.

The circuits are built from the physical description; nothing is imported from the
``twoflag`` package.

Code
    Self-dual CSS 4.8.8 color code, k = 1, supports listed in ``CODES``.  Every check
    has even weight and n is odd, so X^n and Z^n are logical operators.

Gadgets (one per check and sector; both sectors use the *same* event sequence)
    A gadget schedule is a token sequence over {'d', 'f1s', 'f1e', 'f2s', 'f2e'}.  The
    i-th 'd' is a CNOT between the ancilla and data qubit ``support[pi[i]]``; 'fks' /
    'fke' are the two CNOTs of flag k.  Weight-4 checks use ``W4_SCHEDULE`` with
    pi = identity; all weight-8 checks use the same (pi, placement).

    * X-check gadget: ancilla RX (|+>), CNOT ancilla->data, flags R (|0>) with CNOT
      ancilla->flag, ancilla MX, flags M.  Detects ancilla X faults (X hooks on data).
    * Z-check gadget (the exact Hadamard dual): ancilla R (|0>), CNOT data->ancilla,
      flags RX (|+>) with CNOT flag->ancilla, ancilla M, flags MX.  Detects ancilla Z
      faults (Z hooks on data).
    A gadget type listed in ``flagged`` keeps its flag CNOTs; otherwise its flag tokens
    are dropped (same data order, no flags).

Rounds
    A round is the X sub-round followed by the Z sub-round (``order='ZX'`` swaps
    them).  CNOTs are packed greedily into layers that respect each gadget's order.
    Ancillas and flags are reset every round.

Memory experiments (``basis``)
    * 'Z': data |0>, observable Z^n (detects X-type logicals: the X sector).
    * 'X': data |+>, observable X^n (detects Z-type logicals: the Z sector).
    * 'both': data |0>^n and a noiseless reference qubit r in |+> are entangled by
      noiseless CNOTs r->data into a state stabilized by Z^n Z_r and X^n X_r; the
      first round must be noiseless (it fixes the X-check frame), and the experiment
      ends with a noiseless round and noiseless MPP measurements of Z^n Z_r
      (observable 0) and X^n X_r (observable 1).  This tests both sectors at once
      under full depolarizing noise.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

import stim

from .placements import parse_schedule

# --------------------------------------------------------------------------- codes
# distance -> (number of data qubits, check supports).  Written out here independently of
# ``twoflag.codes`` (a test compares the two).  The order of the qubits inside a weight-8
# support matters: pi refers to it.  D3 is the Steane code as a 4.8.8 triangle.
_D7_D9_SHARED_CHECKS = [
    [0, 1, 2, 3], [0, 2, 4, 5], [2, 3, 5, 6, 9, 10, 14, 15], [4, 5, 8, 9],
    [8, 9, 13, 14, 19, 20, 26, 27], [6, 7, 10, 11], [10, 11, 15, 16, 21, 22, 28, 29],
    [7, 11, 16, 17], [14, 15, 20, 21], [12, 13, 18, 19], [12, 18, 24, 25], [16, 17, 22, 23],
]
CODES: dict[int, tuple[int, list[list[int]]]] = {
    3: (7, [[0, 1, 2, 3], [0, 2, 4, 5], [2, 3, 5, 6]]),
    5: (17, [[0, 1, 2, 3], [0, 2, 4, 5], [4, 5, 8, 9], [8, 9, 12, 13], [7, 11, 15, 16],
             [6, 7, 10, 11], [10, 11, 14, 15], [2, 3, 5, 6, 9, 10, 13, 14]]),
    7: (31, _D7_D9_SHARED_CHECKS + [[18, 19, 25, 26], [20, 21, 27, 28], [22, 23, 29, 30]]),
    9: (49, _D7_D9_SHARED_CHECKS + [
        [18, 19, 25, 26, 33, 34, 41, 42], [20, 21, 27, 28, 35, 36, 43, 44],
        [22, 23, 29, 30, 37, 38, 45, 46], [24, 25, 32, 33], [28, 29, 36, 37],
        [26, 27, 34, 35], [30, 31, 38, 39], [32, 33, 40, 41], [36, 37, 44, 45],
        [34, 35, 42, 43], [38, 39, 46, 47], [31, 39, 47, 48]]),
}

W4_SCHEDULE = "d f1s d d f1e d"
UNFLAGGED_W8_SCHEDULE = "d d d d d d d d"

# First detector coordinate: what the detector compares.  The other two coordinates are
# the check (or flag) index within the round and the round number.
DET_Z_SYNDROME, DET_X_GADGET_FLAG, DET_X_SYNDROME, DET_Z_GADGET_FLAG = 0, 1, 2, 3

# Default noise kind and flagged gadget types per memory basis.
_DEFAULT_NOISE = {"Z": "x", "X": "z", "both": "depolarize"}
_DEFAULT_FLAGGED = {"Z": "X", "X": "Z", "both": "XZ"}

_RESET_GATE = {"Z": "R", "X": "RX"}
_MEASURE_GATE = {"Z": "M", "X": "MX"}


def validate_schedule(tokens: Sequence[str], weight: int) -> None:
    """Check the data-CNOT count and that each flag used has one start before one end,
    with at least one data CNOT in between."""
    if tokens.count("d") != weight:
        raise ValueError(f"schedule has {tokens.count('d')} data CNOTs, expected {weight}")
    for flag in ("1", "2"):
        start, end = f"f{flag}s", f"f{flag}e"
        if tokens.count(start) != tokens.count(end) or tokens.count(start) > 1:
            raise ValueError(f"flag {flag} must have exactly one start and one end (or none)")
        if tokens.count(start):
            i, j = tokens.index(start), tokens.index(end)
            if i > j:
                raise ValueError(f"flag {flag} ends before it starts")
            if "d" not in tokens[i:j]:
                raise ValueError(f"flag {flag} window encloses no data CNOT")


# ------------------------------------------------------------------ noise
_PAULI_CHANNEL_2_ORDER = "IX IY IZ XI XX XY XZ YI YX YY YZ ZI ZX ZY ZZ".split()
_ONE_QUBIT_CHANNEL = {"x": "X_ERROR", "z": "Z_ERROR", "depolarize": "DEPOLARIZE1"}
_PROJECTED_TWO_QUBIT_FAULTS = {"x": ("IX", "XI", "XX"), "z": ("IZ", "ZI", "ZZ")}


@dataclass(frozen=True)
class Noise:
    """Noise of a noisy round.

    kind = 'depolarize': DEPOLARIZE2 after every CNOT, DEPOLARIZE1 on idle qubits in
    every CNOT layer and on data at the start of the round, flips after resets and on
    measurement results in both bases.
    kind = 'x': the X projection of that model (PAULI_CHANNEL_2 with IX, XI, XX;
    X_ERROR; only Z-basis preparation and measurement flips).  It suffices for the Z^n
    observable: the X part of a depolarizing fault is itself a fault of the model, and
    the X-sector detectors and Z^n see only X components.
    kind = 'z': the Z projection (IZ, ZI, ZZ; Z_ERROR; X-basis flips only), the dual
    statement for the X^n observable.

    The fault distance does not depend on ``p``; it only has to be nonzero.
    """
    kind: str = "x"
    p: float = 1e-3

    def __post_init__(self):
        if self.kind not in _ONE_QUBIT_CHANNEL:
            raise ValueError(f"unknown noise kind {self.kind!r}")

    def flips(self, basis: str) -> bool:
        """Whether preparations and measurements in ``basis`` ('Z' or 'X') can flip:
        Z-basis ones are sensitive to X errors, X-basis ones to Z errors."""
        return self.kind == "depolarize" or self.kind == {"Z": "x", "X": "z"}[basis]


# ------------------------------------------------------------------ layout
@dataclass
class Gadget:
    """Syndrome-extraction gadget of one check in one sector."""
    ancilla: int
    flags: list[int]                # flag qubits, by flag index
    events: list[tuple[str, int]]   # ('d', data qubit) or ('f', flag index), in time order


@dataclass
class Layout:
    """Qubit assignment: data 0..n-1, then per gadget its ancilla and flags (X-check
    gadgets first, then Z-check gadgets), then the reference qubit if there is one."""
    n: int
    supports: list[list[int]]
    gadgets: dict[str, list[Gadget]]   # sector 'X' or 'Z' -> one gadget per check
    reference: int | None              # basis 'both' only


def gadget_events(support: Sequence[int], pi: Sequence[int], tokens: Sequence[str],
                  keep_flags: bool = True) -> list[tuple[str, int]]:
    """Return [('d', data_qubit) | ('f', flag_index)] in time order."""
    events, n_data_cnots = [], 0
    for token in tokens:
        if token == "d":
            events.append(("d", support[pi[n_data_cnots]]))
            n_data_cnots += 1
        elif keep_flags:
            events.append(("f", int(token[1]) - 1))
    return events


def make_layout(d: int, pi: Sequence[int] | None, placement: str | None,
                w4_schedule: str = W4_SCHEDULE, flagged: str = "X", reference: bool = False) -> Layout:
    """Assign qubits and per-check event lists.  ``flagged`` is a subset of 'XZ'."""
    if set(flagged) - set("XZ"):
        raise ValueError(f"flagged must be a subset of 'XZ', got {flagged!r}")
    n, supports = CODES[d]
    w4_tokens = parse_schedule(w4_schedule)
    validate_schedule(w4_tokens, 4)
    w8_tokens, w8_pi = None, None
    if any(len(support) == 8 for support in supports):
        w8_tokens = parse_schedule(placement if placement is not None else UNFLAGGED_W8_SCHEDULE)
        validate_schedule(w8_tokens, 8)
        w8_pi = list(pi) if pi is not None else list(range(8))
        if sorted(w8_pi) != list(range(8)):
            raise ValueError("pi must be a permutation of 0..7")
    next_qubit = n
    gadgets: dict[str, list[Gadget]] = {"X": [], "Z": []}
    for sector in "XZ":
        keep_flags = sector in flagged
        for support in supports:
            tokens, order = (w4_tokens, [0, 1, 2, 3]) if len(support) == 4 else (w8_tokens, w8_pi)
            n_flags = len({token[:2] for token in tokens if token != "d"}) if keep_flags else 0
            ancilla = next_qubit
            flags = list(range(ancilla + 1, ancilla + 1 + n_flags))
            next_qubit = ancilla + 1 + n_flags
            gadgets[sector].append(Gadget(ancilla, flags, gadget_events(support, order, tokens, keep_flags)))
    return Layout(n, supports, gadgets, reference=next_qubit if reference else None)


def _gadget_cnots(gadget: Gadget, sector: str) -> list[tuple[int, int]]:
    """(control, target) of the gadget's CNOTs in time order: the ancilla is the control
    in an X-check gadget and the target in a Z-check gadget."""
    partners = [qubit if kind == "d" else gadget.flags[qubit] for kind, qubit in gadget.events]
    if sector == "X":
        return [(gadget.ancilla, partner) for partner in partners]
    return [(partner, gadget.ancilla) for partner in partners]


def _layers(gadgets: list[list[tuple[int, int]]]) -> list[list[tuple[int, int]]]:
    """Greedy as-soon-as-possible packing of CNOT lists (control, target), preserving the
    order inside each gadget and never using a qubit twice in a layer."""
    done = [0] * len(gadgets)
    layers = []
    while any(k < len(cnots) for k, cnots in zip(done, gadgets)):
        busy, layer = set(), []
        for g, cnots in enumerate(gadgets):
            if done[g] < len(cnots):
                control, target = cnots[done[g]]
                if control not in busy and target not in busy:
                    layer.append((control, target))
                    busy |= {control, target}
                    done[g] += 1
        layers.append(layer)
    return layers


# ------------------------------------------------------------------ builder
class _Builder:
    """Accumulates the circuit as Stim text (one ``stim.Circuit`` parse at the end is
    much faster than thousands of ``Circuit.append`` calls)."""

    def __init__(self, layout: Layout, basis: str):
        self.layout = layout
        self.basis = basis
        self.data = list(range(layout.n))
        self.lines: list[str] = []
        self.n_measurements = 0
        # measurement indices of the previous round's syndromes, per sector
        self.previous_syndrome: dict[str, list[int] | None] = {"X": None, "Z": None}

    def emit(self, name: str, targets: Iterable = (), args: Iterable[float] = ()):
        """Append the instruction ``name(args) targets``."""
        arg_text = ",".join(repr(float(x)) for x in args)
        if arg_text:
            name = f"{name}({arg_text})"
        self.lines.append(f"{name} {' '.join(map(str, targets))}".rstrip())

    def circuit(self) -> stim.Circuit:
        return stim.Circuit("\n".join(self.lines))

    # noise ------------------------------------------------------------------
    def noise_1q(self, qubits, noise: Noise | None):
        if noise is None or not qubits:
            return
        self.emit(_ONE_QUBIT_CHANNEL[noise.kind], qubits, [noise.p])

    def _noise_2q(self, pairs, noise: Noise | None):
        if noise is None or not pairs:
            return
        qubits = [q for pair in pairs for q in pair]
        if noise.kind == "depolarize":
            self.emit("DEPOLARIZE2", qubits, [noise.p])
        else:
            faults = _PROJECTED_TWO_QUBIT_FAULTS[noise.kind]
            self.emit("PAULI_CHANNEL_2", qubits,
                      [noise.p if pauli in faults else 0.0 for pauli in _PAULI_CHANNEL_2_ORDER])

    # gates ------------------------------------------------------------------
    def reset(self, basis: str, qubits, noise: Noise | None):
        """Reset to |0> (basis 'Z') or |+> (basis 'X'), followed by the preparation flip."""
        if not qubits:
            return
        self.emit(_RESET_GATE[basis], qubits)
        if noise is not None and noise.flips(basis):
            self.emit("X_ERROR" if basis == "Z" else "Z_ERROR", qubits, [noise.p])

    def _measure(self, basis: str, qubits, noise: Noise | None) -> list[int]:
        """Measure in ``basis`` with a result flip; returns the measurement indices."""
        if not qubits:
            return []
        flips = noise is not None and noise.flips(basis)
        self.emit(_MEASURE_GATE[basis], qubits, [noise.p] if flips else [])
        indices = list(range(self.n_measurements, self.n_measurements + len(qubits)))
        self.n_measurements += len(qubits)
        return indices

    def _cnot_layers(self, gadget_cnots, live_qubits, noise: Noise | None):
        """One CX instruction per layer, then two-qubit noise on its pairs and idle noise
        on the live qubits it does not touch."""
        for layer in _layers(gadget_cnots):
            self.emit("CX", [q for pair in layer for q in pair])
            touched = {q for pair in layer for q in pair}
            self._noise_2q(layer, noise)
            self.noise_1q([q for q in live_qubits if q not in touched], noise)
            self.emit("TICK")

    # detectors --------------------------------------------------------------
    def _rec(self, measurement_index: int) -> str:
        return f"rec[{measurement_index - self.n_measurements}]"

    def _detector(self, measurement_indices: Iterable[int], coords):
        self.emit("DETECTOR", [self._rec(i) for i in measurement_indices], coords)

    def _syndrome_detectors(self, sector: str, syndrome: list[int], kind: int, round_index: int,
                            deterministic_in_first_round: bool):
        """Compare each syndrome bit with the previous round; in the first round it is a
        detector on its own if the initial state fixes its value."""
        previous = self.previous_syndrome[sector]
        for check, measurement in enumerate(syndrome):
            if previous is not None:
                self._detector([measurement, previous[check]], (kind, check, round_index))
            elif deterministic_in_first_round:
                self._detector([measurement], (kind, check, round_index))

    def _flag_detectors(self, flag_results: list[int], kind: int, round_index: int):
        for flag, measurement in enumerate(flag_results):
            self._detector([measurement], (kind, flag, round_index))

    # rounds -----------------------------------------------------------------
    def _subround(self, sector: str, noise: Noise | None) -> tuple[list[int], list[int]]:
        """Measure all checks of one sector; returns (syndrome, flag) measurement indices."""
        gadgets = self.layout.gadgets[sector]
        ancilla_basis, flag_basis = ("X", "Z") if sector == "X" else ("Z", "X")
        ancillas = [gadget.ancilla for gadget in gadgets]
        flags = [flag for gadget in gadgets for flag in gadget.flags]
        self.reset(ancilla_basis, ancillas, noise)
        self.reset(flag_basis, flags, noise)
        self.emit("TICK")
        self._cnot_layers([_gadget_cnots(gadget, sector) for gadget in gadgets],
                          self.data + ancillas + flags, noise)
        syndrome = self._measure(ancilla_basis, ancillas, noise)
        flag_results = self._measure(flag_basis, flags, noise)
        self.emit("TICK")
        return syndrome, flag_results

    def round(self, noise: Noise | None, round_index: int, order: str = "XZ"):
        self.noise_1q(self.data, noise)
        results = {sector: self._subround(sector, noise) for sector in order}
        x_syndrome, x_gadget_flags = results["X"]
        z_syndrome, z_gadget_flags = results["Z"]
        # Z syndromes are deterministic from round 0 when the data starts in a Z
        # eigenstate (basis 'Z' or 'both'); X syndromes when it starts in |+>^n.
        z_first = self.basis in ("Z", "both")
        self._syndrome_detectors("Z", z_syndrome, DET_Z_SYNDROME, round_index, z_first)
        self._flag_detectors(x_gadget_flags, DET_X_GADGET_FLAG, round_index)
        self._syndrome_detectors("X", x_syndrome, DET_X_SYNDROME, round_index, not z_first)
        self._flag_detectors(z_gadget_flags, DET_Z_GADGET_FLAG, round_index)
        self.previous_syndrome = {"X": x_syndrome, "Z": z_syndrome}

    def final_readout(self, noise: Noise | None, round_index: int):
        if self.basis == "both":
            self._noiseless_readout_against_reference()
            return
        self.noise_1q(self.data, noise)
        kind = DET_Z_SYNDROME if self.basis == "Z" else DET_X_SYNDROME
        data_results = self._measure(self.basis, self.data, noise)
        previous = self.previous_syndrome[self.basis]
        for check, support in enumerate(self.layout.supports):
            self._detector([data_results[q] for q in support] + [previous[check]], (kind, check, round_index))
        self.emit("OBSERVABLE_INCLUDE", [self._rec(m) for m in data_results], [0])

    def _noiseless_readout_against_reference(self):
        """MPP of Z^n Z_r (observable 0) and X^n X_r (observable 1)."""
        for observable, pauli in enumerate(("Z", "X")):
            self.emit("MPP", ["*".join(f"{pauli}{q}" for q in self.data + [self.layout.reference])])
            self.n_measurements += 1
            self.emit("OBSERVABLE_INCLUDE", [self._rec(self.n_measurements - 1)], [observable])


def build_circuit(d: int, pi: Sequence[int] | None = None, placement: str | None = None,
                  rounds: Sequence[bool] = (False, True, False), noise: Noise | None = None,
                  final_noisy: bool = False, w4_schedule: str = W4_SCHEDULE,
                  code_capacity: bool = False, basis: str = "Z", flagged: str | None = None,
                  order: str = "XZ") -> stim.Circuit:
    """Build a memory experiment.

    rounds: one bool per round, True = noisy.  Experiment A = (False, True, False)
    with a noiseless final readout; experiment B = (True,)*R with final_noisy=True.
    basis: 'Z', 'X' or 'both' (see module docstring).
    flagged: which gadget types carry flags; default 'X' for basis 'Z', 'Z' for basis
    'X' and 'XZ' for 'both'.
    code_capacity: no circuit noise at all, only data errors before a single
    noiseless round (sanity check: distance = code distance).
    """
    if basis not in _DEFAULT_NOISE:
        raise ValueError(f"basis must be 'Z', 'X' or 'both', got {basis!r}")
    if sorted(order) != ["X", "Z"]:
        raise ValueError("order must be 'XZ' or 'ZX'")
    noise = noise or Noise(kind=_DEFAULT_NOISE[basis])
    flagged = _DEFAULT_FLAGGED[basis] if flagged is None else flagged
    layout = make_layout(d, pi, placement, w4_schedule, flagged, reference=(basis == "both"))
    builder = _Builder(layout, basis)
    if basis == "both":
        if final_noisy or (rounds and rounds[0]) or code_capacity:
            raise ValueError("basis='both' needs a noiseless first round and readout")
        builder.emit("R", builder.data)
        builder.emit("RX", [layout.reference])
        builder.emit("CX", [q for data_qubit in builder.data for q in (layout.reference, data_qubit)])
        builder.emit("TICK")
        if not rounds or rounds[-1]:
            rounds = tuple(rounds) + (False,)  # the readout needs a noiseless last round
    else:
        builder.reset(basis, builder.data, noise if final_noisy else None)
        builder.emit("TICK")
    if code_capacity:
        builder.noise_1q(builder.data, noise)
        builder.round(None, 0, order)
        builder.final_readout(None, 1)
        return builder.circuit()
    for round_index, noisy in enumerate(rounds):
        builder.round(noise if noisy else None, round_index, order)
    builder.final_readout(noise if final_noisy else None, len(rounds))
    return builder.circuit()


def experiment_a(d, pi=None, placement=None, noise_kind=None, basis="Z", **kw) -> stim.Circuit:
    """Noiseless round, one noisy round, noiseless round, noiseless readout."""
    noise = Noise(kind=noise_kind or _DEFAULT_NOISE[basis])
    return build_circuit(d, pi, placement, rounds=(False, True, False), noise=noise,
                         final_noisy=False, basis=basis, **kw)


def experiment_b(d, pi=None, placement=None, R=2, noise_kind=None, basis="Z", **kw) -> stim.Circuit:
    """R noisy rounds followed by a noisy transversal readout (basis 'Z' or 'X')."""
    noise = Noise(kind=noise_kind or _DEFAULT_NOISE[basis])
    return build_circuit(d, pi, placement, rounds=(True,) * R, noise=noise,
                         final_noisy=True, basis=basis, **kw)


def experiment_both(d, pi=None, placement=None, R=1, noise_kind="depolarize", **kw) -> stim.Circuit:
    """Both sectors at once: noiseless round, R noisy rounds, noiseless round, then
    noiseless readout of Z^n Z_r (observable 0) and X^n X_r (observable 1)."""
    return build_circuit(d, pi, placement, rounds=(False,) + (True,) * R + (False,),
                         noise=Noise(kind=noise_kind), final_noisy=False, basis="both", **kw)
