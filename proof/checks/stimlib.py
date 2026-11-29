"""Stim circuits for the machine checks (a helper module, not a check).

The circuits are built directly from the text of the assumptions
(as:xgadget, as:flags, as:zgadget, as:rounds, as:aligned, as:memory) and of
Definition (placements and schedules); nothing here uses the column model of
``common.py`` (``events``, ``suffix_columns``, ``column_list``).  Only the
code supports (Assumption as:code) are shared with the rest of the checks.

Conventions taken from the text:
  * X-check gadget of row j: ancilla RX, flags R, CNOT(ancilla -> target) for
    its events in event order, ancilla MX, flags M;
  * Z-check gadget: the Hadamard dual (ancilla R, flags RX,
    CNOT(target -> ancilla), ancilla M, flags MX), optionally with the
    reversed event order, optionally without flags;
  * the g-th letter D of a placement string is a CNOT to the support qubit
    with local index pi[g]; '1', '2' are the two flags; the weight-4 event
    order is D F D D F D in listed support order.

Noise ("dep"): DEPOLARIZE1 after every reset (data included), DEPOLARIZE2
after every CNOT, a flip before every noisy measurement (X_ERROR before M,
Z_ERROR before MX), optionally DEPOLARIZE1 on the data at the start of every
round and on every idle qubit after every CNOT step.  The detector error
model is taken with ``decompose_errors=False``: every Pauli component of
every channel is one mechanism, so a minimum set of mechanisms with empty
symptom and odd observable parity is a minimum undetectable logical fault set
(every location's fault set together with the identity is a group).

Stim raises ``ValueError`` when a detector or observable is not
deterministic in the noiseless circuit; :func:`is_deterministic` reports it.
"""
from __future__ import annotations

import random

import numpy as np
import stim

from common import SUPPORTS, mitm_min_bad

W4_STRING = "DFDDFD"
P_NOISE = 1e-3


def gadget_targets(sup, pi, seq) -> list:
    """Targets of a gadget in event order: ('d', qubit) or ('f', flag number)."""
    s = W4_STRING if len(sup) == 4 else seq
    order = (0, 1, 2, 3) if len(sup) == 4 else pi
    out, g = [], 0
    for ch in s:
        if ch == "D":
            out.append(("d", sup[order[g]]))
            g += 1
        elif ch == "F":
            out.append(("f", 0))
        else:
            out.append(("f", int(ch) - 1))
    return out


class RoundSpec:
    """The gadgets of one round with fresh ancillas and flags."""

    def __init__(self, d, pi, seq, new_qubit, *, z_flags=True, zrev=False, x_flags=True):
        n, rows = SUPPORTS[d]
        self.d, self.n, self.rows = d, n, rows
        self.gadgets = []
        for kind in "XZ":
            for j, sup in enumerate(rows):
                nf = 1 if len(sup) == 4 else 2
                has_flags = x_flags if kind == "X" else z_flags
                anc = new_qubit()
                fl = [new_qubit() for _ in range(nf)] if has_flags else []
                tg = gadget_targets(sup, pi, seq)
                if kind == "Z" and zrev:
                    tg = tg[::-1]
                cnots = []
                for t, x in tg:
                    if t == "f" and not has_flags:
                        continue
                    q = x if t == "d" else fl[x]
                    cnots.append((anc, q) if kind == "X" else (q, anc))
                self.gadgets.append(dict(kind=kind, row=j, anc=anc, flags=fl, cnots=cnots))

    def index(self, kind, row):
        return next(i for i, g in enumerate(self.gadgets) if g["kind"] == kind and g["row"] == row)

    def sequence(self, order, seed=0, pair=None):
        """CNOTs of the round in time order as (gadget index, (control, target)).

        order: 'XZ' | 'ZX' (sub-rounds); 'alt' (X_0 Z_0 X_1 Z_1 ...); 'perm'
        (a random order of whole gadgets); 'pair' (sub-rounds, except that the
        Z-check gadget of row pair[1] runs at CNOT level inside the X-check
        gadget of row pair[0], after its first pair[2] CNOTs); 'random' (a
        random CNOT-level interleaving of all gadgets)."""
        G = self.gadgets
        r = len(self.rows)
        X = [self.index("X", j) for j in range(r)]
        Z = [self.index("Z", j) for j in range(r)]
        rng = random.Random(seed)
        whole = None
        if order == "XZ":
            whole = X + Z
        elif order == "ZX":
            whole = Z + X
        elif order == "alt":
            whole = [i for j in range(r) for i in (X[j], Z[j])]
        elif order == "perm":
            whole = X + Z
            rng.shuffle(whole)
        if whole is not None:
            return [(i, c) for i in whole for c in G[i]["cnots"]]
        if order == "pair":
            jx, kz, cut = pair
            gx, gz = X[jx], Z[kz]
            out = []
            for i in X:
                cs = G[i]["cnots"]
                if i == gx:
                    out += [(i, c) for c in cs[:cut]] + [(gz, c) for c in G[gz]["cnots"]] + [(i, c) for c in cs[cut:]]
                else:
                    out += [(i, c) for c in cs]
            for i in Z:
                if i != gz:
                    out += [(i, c) for c in G[i]["cnots"]]
            return out
        if order == "random":
            ptr = [0] * len(G)
            out = []
            live = [i for i in range(len(G)) if G[i]["cnots"]]
            while live:
                i = rng.choice(live)
                out.append((i, G[i]["cnots"][ptr[i]]))
                ptr[i] += 1
                if ptr[i] == len(G[i]["cnots"]):
                    live.remove(i)
            return out
        raise ValueError(order)

    def crossing_counts(self, seq_cnots):
        """{(j, k): number of q in supp h_j & supp h_k whose Z-check CNOT (row k)
        precedes the X-check CNOT (row j)} for the given CNOT time order."""
        when = {}
        for t, (i, (c, tg)) in enumerate(seq_cnots):
            g = self.gadgets[i]
            if g["kind"] == "X" and tg < self.n:
                when[("X", g["row"], tg)] = t
            elif g["kind"] == "Z" and c < self.n:
                when[("Z", g["row"], c)] = t
        out = {}
        for j, sj in enumerate(self.rows):
            for k, sk in enumerate(self.rows):
                shared = set(sj) & set(sk)
                out[(j, k)] = sum(when[("Z", k, q)] < when[("X", j, q)] for q in shared)
        return out


def crossing_ok(spec, seq_cnots) -> bool:
    return all(v % 2 == 0 for v in spec.crossing_counts(seq_cnots).values())


class Builder:
    """Accumulates a stim circuit with a measurement-record bookkeeping."""

    def __init__(self, n_data):
        self.c = stim.Circuit()
        self.nq = n_data
        self.meas = []

    def new_qubit(self):
        self.nq += 1
        return self.nq - 1

    def measure(self, basis, qubits, tags, p):
        for q, tag in zip(qubits, tags):
            if p:
                self.c.append("X_ERROR" if basis == "Z" else "Z_ERROR", [q], p)
            self.c.append("M" if basis == "Z" else "MX", [q])
            self.meas.append(tag)

    def rec(self, i):
        return stim.target_rec(i - len(self.meas))


def emit_round(b: Builder, spec: RoundSpec, seq_cnots, t, *, p=P_NOISE, idle=False):
    """Preparations, CNOTs (with noise) and measurements of one round."""
    G = spec.gadgets
    alive = list(range(spec.n))
    for g in G:
        anc_reset, flag_reset = ("RX", "R") if g["kind"] == "X" else ("R", "RX")
        b.c.append(anc_reset, [g["anc"]])
        if g["flags"]:
            b.c.append(flag_reset, g["flags"])
        qs = [g["anc"]] + g["flags"]
        if p:
            b.c.append("DEPOLARIZE1", qs, p)
        alive += qs
    for _, (c, tg) in seq_cnots:
        b.c.append("CX", [c, tg])
        if p:
            b.c.append("DEPOLARIZE2", [c, tg], p)
            if idle:
                rest = [q for q in alive if q != c and q != tg]
                b.c.append("DEPOLARIZE1", rest, p)
    for g in G:
        if g["kind"] == "X":
            b.measure("X", [g["anc"]], [("xanc", t, g["row"])], p)
            b.measure("Z", g["flags"], [("xflag", t, g["row"], f) for f in range(len(g["flags"]))], p)
        else:
            b.measure("Z", [g["anc"]], [("zanc", t, g["row"])], p)
            b.measure("X", g["flags"], [("zflag", t, g["row"], f) for f in range(len(g["flags"]))], p)


def one_round_circuit(d, pi, seq, *, sector="X", order="XZ", seed=0, pair=None, data_noise=True,
                      idle=False, zrev=False, z_flags=True, x_gadgets_only=False, p=P_NOISE):
    """The one-round ("aligned syndromes") model as a stim circuit.

    sector 'X': data in |0>, one noisy round, perfect Z readout; detectors are
    the X-check flag outcomes and the rows of H on the readout, the observable
    is the readout parity.  sector 'Z': the dual (data |+>, perfect X readout,
    Z-check flags).  The ancilla outcomes of the noisy round are not used."""
    n, rows = SUPPORTS[d]
    b = Builder(n)
    data = list(range(n))
    b.c.append("R" if sector == "X" else "RX", data)
    if data_noise and p:
        b.c.append("DEPOLARIZE1", data, p)
    spec = RoundSpec(d, pi, seq, b.new_qubit, z_flags=z_flags, zrev=zrev)
    if x_gadgets_only:
        spec.gadgets = [g for g in spec.gadgets if g["kind"] == "X"]
        sc = [(i, c) for i, g in enumerate(spec.gadgets) for c in g["cnots"]]
    else:
        sc = spec.sequence(order, seed=seed, pair=pair)
    emit_round(b, spec, sc, 0, p=p, idle=idle)
    b.measure("Z" if sector == "X" else "X", data, [("read", q) for q in data], 0)
    idx = {tag: i for i, tag in enumerate(b.meas)}
    flag_kind = "xflag" if sector == "X" else "zflag"
    for tag, i in idx.items():
        if tag[0] == flag_kind:
            b.c.append("DETECTOR", [b.rec(i)])
    for sup in rows:
        b.c.append("DETECTOR", [b.rec(idx[("read", q)]) for q in sup])
    b.c.append("OBSERVABLE_INCLUDE", [b.rec(idx[("read", q)]) for q in data], 0)
    return b.c


def memory_circuit(d, pi, seq, R, *, order="XZ", seed=0, pair=None, idle=False, zrev=False, z_flags=True,
                   round_data_noise=True, p=P_NOISE):
    """The R-round Z-memory experiment of Assumption as:memory (X sector).

    Detectors: D_{t,k} = m_{t,k} + m_{t-1,k} (m_0 = 0), every X-check flag
    outcome, D_fin,k = (H r)_k + m_{R,k}; observable: parity of the readout r.
    Noisy data preparation, noisy rounds (the same interleaving in every
    round) and a noisy readout."""
    n, rows = SUPPORTS[d]
    b = Builder(n)
    data = list(range(n))
    b.c.append("R", data)
    if p:
        b.c.append("DEPOLARIZE1", data, p)
    specs = []
    for t in range(R):
        if round_data_noise and t > 0 and p:
            b.c.append("DEPOLARIZE1", data, p)
        spec = RoundSpec(d, pi, seq, b.new_qubit, z_flags=z_flags, zrev=zrev)
        sc = spec.sequence(order, seed=seed, pair=pair)
        specs.append((spec, sc))
        emit_round(b, spec, sc, t, p=p, idle=idle)
    b.measure("Z", data, [("read", q) for q in data], p)
    idx = {tag: i for i, tag in enumerate(b.meas)}
    for t in range(R):
        for k in range(len(rows)):
            tg = [b.rec(idx[("zanc", t, k)])]
            if t > 0:
                tg.append(b.rec(idx[("zanc", t - 1, k)]))
            b.c.append("DETECTOR", tg)
        for tag, i in idx.items():
            if tag[0] == "xflag" and tag[1] == t:
                b.c.append("DETECTOR", [b.rec(i)])
    for k, sup in enumerate(rows):
        b.c.append("DETECTOR", [b.rec(idx[("read", q)]) for q in sup] + [b.rec(idx[("zanc", R - 1, k)])])
    b.c.append("OBSERVABLE_INCLUDE", [b.rec(idx[("read", q)]) for q in data], 0)
    return b.c, specs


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
    for inst in dem.flattened():
        if inst.type != "error":
            continue
        k = 0
        for t in inst.targets_copy():
            if t.is_relative_detector_id():
                k ^= 1 << (1 + t.val)
            elif t.is_logical_observable_id():
                k ^= 1
        if k:
            keys.add(k)
    if keys and max(keys).bit_length() > 64:
        raise ValueError("more than 63 detectors: keys do not fit in 64 bits")
    return sorted(keys)


def min_weight(keys, bound) -> int:
    """Exact minimum number of mechanisms with empty symptom and odd parity,
    if it is <= bound; otherwise bound + 1 (meet in the middle)."""
    return mitm_min_bad(keys, bound)


def xor_levels_upto(keys, h):
    """Sorted unique arrays L_{<=a} of XORs of at most a distinct keys, a <= h."""
    U = np.array(sorted(set(int(k) for k in keys)), dtype=np.uint64)
    out = [np.zeros(1, dtype=np.uint64)]
    cur_v = np.zeros(1, dtype=np.uint64)
    cur_l = np.full(1, -1, dtype=np.int32)
    acc = out[0]
    for level in range(1, h + 1):
        last = level == h
        vs, ls, uniq, pending = [], [], [], 0
        for j in range(len(U)):
            sel = cur_l < j
            if sel.any():
                vs.append(cur_v[sel] ^ U[j])
                pending += vs[-1].size
                if not last:
                    ls.append(np.full(vs[-1].size, j, dtype=np.int32))
                elif pending > (1 << 25):          # last level: deduplicate in chunks (memory)
                    uniq.append(np.unique(np.concatenate(vs)))
                    vs, pending = [], 0
        if last:
            if vs:
                uniq.append(np.unique(np.concatenate(vs)))
            acc = np.unique(np.concatenate(uniq + [acc]))
        else:
            cur_v = np.concatenate(vs)
            cur_l = np.concatenate(ls)
            acc = np.union1d(acc, np.unique(cur_v))
        out.append(acc)
    return out


def bad_set_exists(L_small, L_big) -> bool:
    """Is there u in L_small with u ^ 1 in L_big (both sorted unique uint64)?"""
    q = L_small ^ np.uint64(1)
    pos = np.searchsorted(L_big, q)
    pos[pos == len(L_big)] = 0
    return bool(np.any(L_big[pos] == q))
