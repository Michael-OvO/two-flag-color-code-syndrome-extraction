"""Physical Stim circuits for the 4.8.8 color code with flagged syndrome extraction.

This module is deliberately independent of the legacy ``stim_analysis`` code (removed; see git tag
``archive/pre-cleanup``) and of
the ``twoflag`` package: it builds the circuits from the physical description.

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

from dataclasses import dataclass, field
from typing import Iterable, Sequence

import stim

from .placements import (all_placements, canonical_placement, legacy_placement,  # noqa: F401
                         parse_schedule, placement_by_id, placement_id)

# --------------------------------------------------------------------------- codes
# D5/D7/D9 supports are copied from the legacy spec report (row order = legacy
# syndrome-row order).  D3 is the Steane code as a 4.8.8 triangle (3 weight-4 checks).
_D7_BASE = [
    [0, 1, 2, 3], [0, 2, 4, 5], [2, 3, 5, 6, 9, 10, 14, 15], [4, 5, 8, 9],
    [8, 9, 13, 14, 19, 20, 26, 27], [6, 7, 10, 11], [10, 11, 15, 16, 21, 22, 28, 29],
    [7, 11, 16, 17], [14, 15, 20, 21], [12, 13, 18, 19], [12, 18, 24, 25], [16, 17, 22, 23],
]
CODES: dict[int, tuple[int, list[list[int]]]] = {
    3: (7, [[0, 1, 2, 3], [0, 2, 4, 5], [2, 3, 5, 6]]),
    5: (17, [[0, 1, 2, 3], [0, 2, 4, 5], [4, 5, 8, 9], [8, 9, 12, 13], [7, 11, 15, 16],
             [6, 7, 10, 11], [10, 11, 14, 15], [2, 3, 5, 6, 9, 10, 13, 14]]),
    7: (31, _D7_BASE + [[18, 19, 25, 26], [20, 21, 27, 28], [22, 23, 29, 30]]),
    9: (49, _D7_BASE + [
        [18, 19, 25, 26, 33, 34, 41, 42], [20, 21, 27, 28, 35, 36, 43, 44],
        [22, 23, 29, 30, 37, 38, 45, 46], [24, 25, 32, 33], [28, 29, 36, 37],
        [26, 27, 34, 35], [30, 31, 38, 39], [32, 33, 40, 41], [36, 37, 44, 45],
        [34, 35, 42, 43], [38, 39, 46, 47], [31, 39, 47, 48]]),
}

W4_SCHEDULE = "d f1s d d f1e d"
BARE8 = "d d d d d d d d"

# Detector coordinate kinds: (kind, check or flag index, round)
DET_Z_SYN, DET_X_FLAG, DET_X_SYN, DET_Z_FLAG = 0, 1, 2, 3

# Default noise kind and flagged gadget types per memory basis.
_DEFAULT_NOISE = {"Z": "x", "X": "z", "both": "depolarize"}
_DEFAULT_FLAGGED = {"Z": "X", "X": "Z", "both": "XZ"}


def validate_schedule(toks: Sequence[str], weight: int, require_enclosing: bool = True) -> None:
    """Check data-CNOT count and that each flag has one start before one end."""
    if toks.count("d") != weight:
        raise ValueError(f"schedule has {toks.count('d')} data CNOTs, expected {weight}")
    for k in ("1", "2"):
        s, e = f"f{k}s", f"f{k}e"
        if toks.count(s) != toks.count(e) or toks.count(s) > 1:
            raise ValueError(f"flag {k} must have exactly one start and one end (or none)")
        if toks.count(s):
            i, j = toks.index(s), toks.index(e)
            if i > j:
                raise ValueError(f"flag {k} ends before it starts")
            if require_enclosing and "d" not in toks[i:j]:
                raise ValueError(f"flag {k} window encloses no data CNOT")


# ------------------------------------------------------------------ noise
@dataclass
class Noise:
    """Noise parameters of a noisy round.

    kind = 'depolarize': DEPOLARIZE2 after every CNOT, DEPOLARIZE1 on idle qubits in
    every CNOT layer and on data at the start of the round, flips after resets and on
    measurement results in both bases.
    kind = 'x': the X projection of that model (PAULI_CHANNEL_2 with IX, XI, XX;
    X_ERROR; only Z-basis prep/measurement flips).  It suffices for the Z^n
    observable: the X part of a depolarizing fault is itself a fault of the model, and
    the X-sector detectors and Z^n see only X components.
    kind = 'z': the Z projection (IZ, ZI, ZZ; Z_ERROR; X-basis flips only), the dual
    statement for the X^n observable.
    """
    kind: str = "x"
    p: float = 1e-3
    idle: bool = True
    data_round_start: bool = True
    measure: bool = True
    reset: bool = True

    def __post_init__(self):
        if self.kind not in ("x", "z", "depolarize"):
            raise ValueError(f"unknown noise kind {self.kind!r}")

    def flips_z_basis(self) -> bool:  # R/M outcomes are sensitive to X errors
        return self.kind in ("x", "depolarize")

    def flips_x_basis(self) -> bool:  # RX/MX outcomes are sensitive to Z errors
        return self.kind in ("z", "depolarize")


# ------------------------------------------------------------------ layout
@dataclass
class Layout:
    d: int
    n: int
    supports: list[list[int]]
    xanc: list[int] = field(default_factory=list)
    xflags: list[list[int]] = field(default_factory=list)
    zanc: list[int] = field(default_factory=list)
    zflags: list[list[int]] = field(default_factory=list)
    xevents: list[list[tuple[str, int]]] = field(default_factory=list)  # per check
    zevents: list[list[tuple[str, int]]] = field(default_factory=list)
    ref: int | None = None  # reference qubit (basis='both')
    num_qubits: int = 0

    @property
    def schedules(self):  # backward-compatible name for the X-check events
        return self.xevents


def gadget_events(support: Sequence[int], pi: Sequence[int], toks: Sequence[str],
                  keep_flags: bool = True) -> list[tuple[str, int]]:
    """Return [('d', data_qubit) | ('f', flag_index)] in time order."""
    ev, i = [], 0
    for t in toks:
        if t == "d":
            ev.append(("d", support[pi[i]]))
            i += 1
        elif keep_flags:
            ev.append(("f", int(t[1]) - 1))
    return ev


def make_layout(d: int, pi: Sequence[int] | None, placement: str | None,
                w4_schedule: str = W4_SCHEDULE, require_enclosing: bool = True,
                flagged: str = "X", reference: bool = False) -> Layout:
    """Assign qubits and per-check event lists.  ``flagged`` is a subset of 'XZ'."""
    if set(flagged) - set("XZ"):
        raise ValueError(f"flagged must be a subset of 'XZ', got {flagged!r}")
    n, sups = CODES[d]
    lay = Layout(d=d, n=n, supports=sups)
    w4_toks = parse_schedule(w4_schedule)
    validate_schedule(w4_toks, 4, require_enclosing)
    p8, pi8 = None, None
    if any(len(s) == 8 for s in sups):
        p8 = parse_schedule(placement if placement is not None else BARE8)
        validate_schedule(p8, 8, require_enclosing)
        pi8 = list(pi) if pi is not None else list(range(8))
        if sorted(pi8) != list(range(8)):
            raise ValueError("pi must be a permutation of 0..7")
    q = n
    for kind, anc, flags, events in (("X", lay.xanc, lay.xflags, lay.xevents),
                                     ("Z", lay.zanc, lay.zflags, lay.zevents)):
        keep = kind in flagged
        for s in sups:
            toks, perm = (w4_toks, [0, 1, 2, 3]) if len(s) == 4 else (p8, pi8)
            nf = len({t[:2] for t in toks if t != "d"}) if keep else 0
            anc.append(q); q += 1
            flags.append(list(range(q, q + nf))); q += nf
            events.append(gadget_events(s, perm, toks, keep))
    if reference:
        lay.ref = q; q += 1
    lay.num_qubits = q
    return lay


def _layers(gadgets: list[list[tuple[int, int]]]) -> list[list[tuple[int, int]]]:
    """Greedy ASAP packing of CNOT lists (control, target), preserving the order
    inside each gadget and never using a qubit twice in a layer."""
    ptr = [0] * len(gadgets)
    layers = []
    while any(p < len(g) for p, g in zip(ptr, gadgets)):
        used, layer = set(), []
        for gi, g in enumerate(gadgets):
            if ptr[gi] < len(g):
                c, t = g[ptr[gi]]
                if c not in used and t not in used:
                    layer.append((c, t)); used |= {c, t}; ptr[gi] += 1
        layers.append(layer)
    return layers


# ------------------------------------------------------------------ builder
class _Builder:
    """Accumulates the circuit as Stim text (one ``stim.Circuit`` parse at the end is
    much faster than thousands of ``Circuit.append`` calls)."""

    def __init__(self, lay: Layout, basis: str):
        self.lay = lay
        self.basis = basis
        self.lines: list[str] = []
        self.nmeas = 0
        self.prev_x: list[int] | None = None  # meas indices of last X-check ancillas
        self.prev_z: list[int] | None = None

    def op(self, name: str, targets: Iterable = (), args: Iterable[float] = ()):
        a = ",".join(repr(float(x)) for x in args)
        self.lines.append(f"{name}{'(' + a + ')' if a else ''} {' '.join(map(str, targets))}".rstrip())

    def circuit(self) -> stim.Circuit:
        return stim.Circuit("\n".join(self.lines))

    # noise helpers --------------------------------------------------------
    def _n1(self, qs, noise: Noise | None):
        if noise is None or not qs:
            return
        gate = {"x": "X_ERROR", "z": "Z_ERROR", "depolarize": "DEPOLARIZE1"}[noise.kind]
        self.op(gate, qs, [noise.p])

    def _n2(self, pairs, noise: Noise | None):
        if noise is None or not pairs:
            return
        flat = [x for pr in pairs for x in pr]
        p = noise.p
        # PAULI_CHANNEL_2 argument order: IX IY IZ XI XX XY XZ YI YX YY YZ ZI ZX ZY ZZ
        if noise.kind == "x":
            self.op("PAULI_CHANNEL_2", flat, [p, 0, 0, p, p] + [0] * 10)
        elif noise.kind == "z":
            args = [0.0] * 15
            args[2] = args[11] = args[14] = p
            self.op("PAULI_CHANNEL_2", flat, args)
        else:
            self.op("DEPOLARIZE2", flat, [p])

    def _reset(self, gate: str, qs, noise: Noise | None):
        """R (|0>) or RX (|+>) followed by the matching preparation flip."""
        if not qs:
            return
        self.op(gate, qs)
        if noise is not None and noise.reset:
            if gate == "R" and noise.flips_z_basis():
                self.op("X_ERROR", qs, [noise.p])
            if gate == "RX" and noise.flips_x_basis():
                self.op("Z_ERROR", qs, [noise.p])

    def _meas(self, gate: str, qs, noise: Noise | None) -> list[int]:
        if not qs:
            return []
        flip = 0.0
        if noise is not None and noise.measure:
            if (gate == "M" and noise.flips_z_basis()) or (gate == "MX" and noise.flips_x_basis()):
                flip = noise.p
        self.op(gate, qs, [flip] if flip else [])
        idx = list(range(self.nmeas, self.nmeas + len(qs)))
        self.nmeas += len(qs)
        return idx

    def _rec(self, idx: int) -> str:
        return f"rec[{idx - self.nmeas}]"

    def detector(self, idxs: Iterable[int], coords=()):
        self.op("DETECTOR", [self._rec(i) for i in idxs], coords)

    def _cnot_layers(self, gadgets, alive, noise):
        for layer in _layers(gadgets):
            pairs = [x for pr in layer for x in pr]
            self.op("CX", pairs)
            self._n2(layer, noise)
            if noise is not None and noise.idle:
                busy = set(pairs)
                self._n1([q for q in alive if q not in busy], noise)
            self.op("TICK")

    # sub-rounds -------------------------------------------------------------
    def _x_subround(self, noise):
        lay = self.lay
        flags = [f for fl in lay.xflags for f in fl]
        self._reset("RX", lay.xanc, noise)
        self._reset("R", flags, noise)
        self.op("TICK")
        gadgets = [[(a, x if k == "d" else fl[x]) for k, x in ev]
                   for a, fl, ev in zip(lay.xanc, lay.xflags, lay.xevents)]
        self._cnot_layers(gadgets, list(range(lay.n)) + lay.xanc + flags, noise)
        ms = self._meas("MX", lay.xanc, noise)
        mf = self._meas("M", flags, noise)
        self.op("TICK")
        return ms, mf

    def _z_subround(self, noise):
        lay = self.lay
        flags = [f for fl in lay.zflags for f in fl]
        self._reset("R", lay.zanc, noise)
        self._reset("RX", flags, noise)
        self.op("TICK")
        gadgets = [[(x, a) if k == "d" else (fl[x], a) for k, x in ev]
                   for a, fl, ev in zip(lay.zanc, lay.zflags, lay.zevents)]
        self._cnot_layers(gadgets, list(range(lay.n)) + lay.zanc + flags, noise)
        ms = self._meas("M", lay.zanc, noise)
        mf = self._meas("MX", flags, noise)
        self.op("TICK")
        return ms, mf

    # round ------------------------------------------------------------------
    def round(self, noise: Noise | None, rnd: int, order: str = "XZ"):
        if noise is not None and noise.data_round_start:
            self._n1(list(range(self.lay.n)), noise)
        res = {}
        for sector in order:
            res[sector] = self._x_subround(noise) if sector == "X" else self._z_subround(noise)
        mx, mfx = res["X"]
        mz, mfz = res["Z"]
        # Z syndromes are deterministic from round 0 when the data starts in a Z
        # eigenstate (basis 'Z' or 'both'); X syndromes when it starts in |+>^n.
        z_first = self.basis in ("Z", "both")
        for i, m in enumerate(mz):
            if self.prev_z is not None:
                self.detector([m, self.prev_z[i]], (DET_Z_SYN, i, rnd))
            elif z_first:
                self.detector([m], (DET_Z_SYN, i, rnd))
        for j, m in enumerate(mfx):
            self.detector([m], (DET_X_FLAG, j, rnd))
        for i, m in enumerate(mx):
            if self.prev_x is not None:
                self.detector([m, self.prev_x[i]], (DET_X_SYN, i, rnd))
            elif not z_first:
                self.detector([m], (DET_X_SYN, i, rnd))
        for j, m in enumerate(mfz):
            self.detector([m], (DET_Z_FLAG, j, rnd))
        self.prev_x, self.prev_z = mx, mz

    def final_readout(self, noise: Noise | None, rnd: int):
        lay = self.lay
        data = list(range(lay.n))
        if self.basis == "both":
            # noiseless logical readout against the reference qubit
            for obs, pauli in enumerate(("Z", "X")):
                self.op("MPP", ["*".join(f"{pauli}{q}" for q in data + [lay.ref])])
                self.nmeas += 1
                self.op("OBSERVABLE_INCLUDE", [self._rec(self.nmeas - 1)], [obs])
            return
        if noise is not None and noise.data_round_start:
            self._n1(data, noise)
        gate, prev, kind = ("M", self.prev_z, DET_Z_SYN) if self.basis == "Z" else ("MX", self.prev_x, DET_X_SYN)
        md = self._meas(gate, data, noise)
        for i, s in enumerate(lay.supports):
            self.detector([md[q] for q in s] + [prev[i]], (kind, i, rnd))
        self.op("OBSERVABLE_INCLUDE", [self._rec(m) for m in md], [0])


def build_circuit(d: int, pi: Sequence[int] | None = None, placement: str | None = None,
                  rounds: Sequence[bool] = (False, True, False), noise: Noise | None = None,
                  final_noisy: bool = False, w4_schedule: str = W4_SCHEDULE,
                  code_capacity: bool = False, require_enclosing: bool = True,
                  basis: str = "Z", flagged: str | None = None, order: str = "XZ") -> stim.Circuit:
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
    lay = make_layout(d, pi, placement, w4_schedule, require_enclosing, flagged,
                      reference=(basis == "both"))
    b = _Builder(lay, basis)
    data = list(range(lay.n))
    if basis == "both":
        if final_noisy or (rounds and rounds[0]) or code_capacity:
            raise ValueError("basis='both' needs a noiseless first round and readout")
        b.op("R", data)
        b.op("RX", [lay.ref])
        b.op("CX", [x for q in data for x in (lay.ref, q)])
        b.op("TICK")
        rounds = tuple(rounds) + (() if rounds and not rounds[-1] else (False,))
    else:
        b._reset("R" if basis == "Z" else "RX", data, noise if final_noisy else None)
        b.op("TICK")
    if code_capacity:
        b._n1(data, noise)
        b.round(None, 0, order)
        b.final_readout(None, 1)
        return b.circuit()
    for r, noisy in enumerate(rounds):
        b.round(noise if noisy else None, r, order)
    b.final_readout(noise if final_noisy else None, len(rounds))
    return b.circuit()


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
