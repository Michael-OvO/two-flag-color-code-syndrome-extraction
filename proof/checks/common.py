"""Shared, self-contained helpers for the machine checks in ``proof/checks``.

Every lemma of ``report/proof/proof.tex`` names one script in this folder.
The scripts import only this module (plus numpy, and stim where stated), so
they do not depend on the ``twoflag`` package; a few of them additionally
cross-check against ``twoflag`` or its result files, read-only, and skip that
part if it is unavailable.

Conventions (identical to twoflag and to the proof):
  * a pattern / mask over qubits is a Python int, bit q = qubit q;
  * the state key of a data error x is ``(H x) << 1 | (|x| mod 2)``;
  * a weight-8 gadget is a 12-character placement string over 'D', '1', '2'
    (data CNOT, flag-1 CNOT, flag-2 CNOT) together with pi in S_8: the g-th
    data CNOT in time touches local index pi[g] (local index i = i-th listed
    support qubit of the check);
  * the location column k of a gadget is the suffix sum of its events k..m-1.

Each script reports through :class:`Report`, which prints one ``PASS``/
``FAIL`` line per sub-check, a final ``RESULT <name> PASS|FAIL`` line and a
``JSON {...}`` line that ``proof/run_all.py`` collects.
"""
from __future__ import annotations

import gzip
import itertools
import json
import math
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
TWOFLAG_RESULTS = REPO / "twoflag" / "results"

# ===================================================================== report


class Report:
    """Collects sub-check outcomes and prints a machine-readable summary."""

    def __init__(self, name: str):
        self.name = name
        self.t0 = time.time()
        self.items: list[dict] = []
        self.info: dict = {}

    def check(self, label: str, ok, detail="") -> bool:
        ok = bool(ok)
        self.items.append({"label": label, "pass": ok, "detail": str(detail)})
        print(f"{'PASS' if ok else 'FAIL'} [{label}] {detail}", flush=True)
        return ok

    def note(self, key: str, value) -> None:
        self.info[key] = value
        print(f"INFO {key} = {value}", flush=True)

    def finish(self) -> int:
        ok = bool(self.items) and all(i["pass"] for i in self.items)
        out = {"name": self.name, "pass": ok, "n_checks": len(self.items),
               "checks": self.items, "info": self.info,
               "elapsed_s": round(time.time() - self.t0, 2)}
        print(f"RESULT {self.name} {'PASS' if ok else 'FAIL'}", flush=True)
        print("JSON " + json.dumps(out, default=str), flush=True)
        return 0 if ok else 1


def rng(seed: int = 20261129) -> np.random.Generator:
    return np.random.default_rng(seed)


# ====================================================================== codes
# Supports, row order and the listed order inside each check are those of the
# legacy C++ (baseline/src/lib/flags.h) and of twoflag/codes.py.
_D7_ROWS = (
    (0, 1, 2, 3), (0, 2, 4, 5), (2, 3, 5, 6, 9, 10, 14, 15), (4, 5, 8, 9),
    (8, 9, 13, 14, 19, 20, 26, 27), (6, 7, 10, 11), (10, 11, 15, 16, 21, 22, 28, 29),
    (7, 11, 16, 17), (14, 15, 20, 21), (12, 13, 18, 19), (12, 18, 24, 25),
    (16, 17, 22, 23), (18, 19, 25, 26), (20, 21, 27, 28), (22, 23, 29, 30),
)
_D9_ROWS = _D7_ROWS[:12] + (
    (18, 19, 25, 26, 33, 34, 41, 42), (20, 21, 27, 28, 35, 36, 43, 44),
    (22, 23, 29, 30, 37, 38, 45, 46), (24, 25, 32, 33), (28, 29, 36, 37),
    (26, 27, 34, 35), (30, 31, 38, 39), (32, 33, 40, 41), (36, 37, 44, 45),
    (34, 35, 42, 43), (38, 39, 46, 47), (31, 39, 47, 48),
)
SUPPORTS = {
    3: (7, ((0, 1, 2, 3), (0, 2, 4, 5), (2, 3, 5, 6))),
    5: (17, ((0, 1, 2, 3), (0, 2, 4, 5), (4, 5, 8, 9), (8, 9, 12, 13), (7, 11, 15, 16),
             (6, 7, 10, 11), (10, 11, 14, 15), (2, 3, 5, 6, 9, 10, 13, 14))),
    7: (31, _D7_ROWS),
    9: (49, _D9_ROWS),
}


def popcount(x: int) -> int:
    return int(x).bit_count()


class Code:
    """Self-dual CSS 4.8.8 color code D_d given by its check supports."""

    def __init__(self, d: int):
        n, rows = SUPPORTS[d]
        self.d = d
        self.n = n
        self.checks = tuple(tuple(s) for s in rows)
        self.r = len(rows)
        self.masks = tuple(sum(1 << q for q in s) for s in rows)
        self.w8 = tuple(i for i, s in enumerate(rows) if len(s) == 8)
        self.w4 = tuple(i for i, s in enumerate(rows) if len(s) == 4)
        self.n_flags = len(self.w4) + 2 * len(self.w8)
        self._bk: dict[int, np.ndarray] = {}

    def syndrome(self, mask: int) -> int:
        s = 0
        for i, m in enumerate(self.masks):
            s |= ((mask & m).bit_count() & 1) << i
        return s

    def key(self, mask: int) -> int:
        """State key (H x) << 1 | parity of a data error x."""
        return (self.syndrome(mask) << 1) | (mask.bit_count() & 1)

    def embed(self, row: int, local: int) -> int:
        out = 0
        for i, q in enumerate(self.checks[row]):
            if local >> i & 1:
                out |= 1 << q
        return out

    def block_keys(self, row: int) -> np.ndarray:
        """key_b(E) for every local pattern E of check ``row``."""
        if row not in self._bk:
            w = len(self.checks[row])
            self._bk[row] = np.array([self.key(self.embed(row, E)) for E in range(1 << w)],
                                     dtype=np.int64)
        return self._bk[row]

    def H(self) -> np.ndarray:
        H = np.zeros((self.r, self.n), dtype=np.uint8)
        for i, s in enumerate(self.checks):
            H[i, list(s)] = 1
        return H


# ---------------------------------------------------------------- GF(2) tools
def gf2_rank(rows) -> int:
    basis: dict[int, int] = {}
    for v in rows:
        v = int(v)
        while v:
            h = v.bit_length() - 1
            if h in basis:
                v ^= basis[h]
            else:
                basis[h] = v
                break
    return len(basis)


def gf2_in_span(rows, v: int) -> bool:
    return gf2_rank(list(rows) + [v]) == gf2_rank(rows)


def gf2_nullspace(rows, n: int) -> list[int]:
    """Basis of {x in F_2^n : <row, x> = 0 for all rows} (rows as bitmasks)."""
    pivots: dict[int, int] = {}
    for v in rows:
        v = int(v)
        for c, rv in pivots.items():
            if v >> c & 1:
                v ^= rv
        if not v:
            continue
        c = (v & -v).bit_length() - 1
        for c2 in list(pivots):
            if pivots[c2] >> c & 1:
                pivots[c2] ^= v
        pivots[c] = v
    basis = []
    for f in range(n):
        if f in pivots:
            continue
        x = 1 << f
        for c, rv in pivots.items():
            if rv >> f & 1:
                x |= 1 << c
        basis.append(x)
    return basis


def span_array(vectors) -> np.ndarray:
    out = np.zeros(1, dtype=np.uint64)
    for v in vectors:
        out = np.concatenate([out, out ^ np.uint64(v)])
    return out


def exact_code_distance(code: Code) -> int:
    """Minimum weight of an odd-weight vector of ker H (exhaustive over ker H)."""
    ker = gf2_nullspace(code.masks, code.n)
    half = len(ker) // 2
    A = span_array(ker[:half])
    B = span_array(ker[half:])
    best = code.n + 1
    chunk = max(1, (1 << 21) // len(B))
    for i in range(0, len(A), chunk):
        w = np.bitwise_count(A[i:i + chunk, None] ^ B[None, :])
        odd = w[(w & 1) == 1]
        if odd.size:
            best = min(best, int(odd.min()))
    return best


# ================================================================ placements
N_EVENTS = 12


@lru_cache(maxsize=None)
def labelled_strings() -> tuple[str, ...]:
    """All 2970 event strings with 8 'D', two '1' and two '2'."""
    out = []
    labs = sorted(set(itertools.permutations("1122")))
    for pos in itertools.combinations(range(N_EVENTS), 4):
        for lab in labs:
            s = ["D"] * N_EVENTS
            for p, ch in zip(pos, lab):
                s[p] = ch
            out.append("".join(s))
    return tuple(out)


def flag_chars(seq: str) -> list[str]:
    return sorted(set(seq) - {"D"})


def window(seq: str, f: str) -> tuple[int, int]:
    a = seq.index(f)
    return a, seq.index(f, a + 1)


def window_has_data(seq: str, f: str) -> bool:
    a, b = window(seq, f)
    return "D" in seq[a:b]


def admissible(seq: str) -> bool:
    return all(window_has_data(seq, f) for f in flag_chars(seq))


def swap_flags(seq: str) -> str:
    return seq.translate(str.maketrans("12", "21"))


def canonical(seq: str) -> str:
    for ch in seq:
        if ch in "12":
            return seq if ch == "1" else swap_flags(seq)
    return seq


@lru_cache(maxsize=None)
def canonical_placements() -> tuple[str, ...]:
    """The 954 canonical admissible placements, ASCII-sorted (index = id)."""
    return tuple(sorted({canonical(s) for s in labelled_strings() if admissible(s)}))


def delete_flag(seq: str, f: str) -> str:
    return seq.replace(f, "")


def reverse_string(seq: str) -> str:
    return seq[::-1]


@lru_cache(maxsize=None)
def legacy_pairs():
    """The 714 legacy (flag-1 gaps, flag-2 gaps, twist) triples (spec of the C++ code)."""
    singles = [(a, b) for a in range(9) for b in range(a + 1, 9)]
    std = [(singles[i], singles[j], -1) for i in range(36) for j in range(i + 1, 36)]
    inter = [((a, b), (b, c), b) for a in range(9) for b in range(a + 1, 9) for c in range(b + 1, 9)]
    return tuple(std + inter)


def legacy_sequence(pair: int) -> str:
    """Event string of a legacy pair: flag CNOTs of gap g precede data CNOT g."""
    f1, f2, twist = legacy_pairs()[pair]
    out = []
    for g in range(9):
        if g == twist:
            order = ((f1[0], "1"), (f2[0], "2"), (f2[1], "2"), (f1[1], "1"))
        else:
            order = ((f1[0], "1"), (f1[1], "1"), (f2[0], "2"), (f2[1], "2"))
        out.extend(ch for gap, ch in order if gap == g)
        if g < 8:
            out.append("D")
    return "".join(out)


# ============================================================ gadget columns
W4_EVENTS = (("d", 0), ("f", 0), ("d", 1), ("d", 2), ("f", 0), ("d", 3))
IDENTITY = tuple(range(8))
REVERSAL = tuple(range(7, -1, -1))


def events(pi, seq: str):
    """Time-ordered events of a gadget: ('d', local index) or ('f', flag index).

    Flag characters '1', '2' map to flags 0, 1; a lone 'F' (single-flag
    strings) maps to flag 0."""
    ev, g = [], 0
    for ch in seq:
        if ch == "D":
            ev.append(("d", pi[g]))
            g += 1
        elif ch == "F":
            ev.append(("f", 0))
        else:
            ev.append(("f", int(ch) - 1))
    return tuple(ev)


def suffix_columns(evs):
    """Location columns: column k = sum of events k..m-1, as (data mask, flag mask)."""
    out = []
    data = flags = 0
    for kind, x in reversed(evs):
        if kind == "d":
            data ^= 1 << x
        else:
            flags ^= 1 << x
        out.append((data, flags))
    out.reverse()
    return out


BIG = 99


def kappa_from_columns(cols, nbits: int = 8, cap: int | None = None) -> np.ndarray:
    """kappa(E) = min_{Y: data(Y)=E} |Y| + wt(flags(Y)), by enumerating all subsets."""
    data = np.zeros(1, dtype=np.int64)
    flags = np.zeros(1, dtype=np.int64)
    size = np.zeros(1, dtype=np.int64)
    for dm, fm in cols:
        data = np.concatenate([data, data ^ dm])
        flags = np.concatenate([flags, flags ^ fm])
        size = np.concatenate([size, size + 1])
    cost = size + np.bitwise_count(flags.astype(np.uint64)).astype(np.int64)
    t = np.full(1 << nbits, BIG, dtype=np.int64)
    np.minimum.at(t, data, cost)
    if cap is not None:
        t = np.minimum(t, cap)
    return t


@lru_cache(maxsize=None)
def _base_kappa(seq: str) -> bytes:
    return kappa_from_columns(suffix_columns(events(IDENTITY, seq))).astype(np.int16).tobytes()


def base_kappa(seq: str) -> np.ndarray:
    """Uncapped kappa_{id,P} over time-position patterns."""
    return np.frombuffer(_base_kappa(seq), dtype=np.int16).astype(np.int64)


@lru_cache(maxsize=None)
def _time_index(pi: tuple) -> np.ndarray:
    E = np.arange(256)
    T = np.zeros(256, dtype=np.int64)
    for g, loc in enumerate(pi):
        T |= ((E >> loc) & 1) << g
    return T


def time_index(pi) -> np.ndarray:
    """T[E] = pi^{-1} E: time bit g of T is local bit pi[g] of E."""
    return _time_index(tuple(int(x) for x in pi))


def kappa(pi, seq: str, cap: int | None = None) -> np.ndarray:
    """kappa_{pi,P} via the relabelling lemma (base table read through pi)."""
    t = base_kappa(seq)[time_index(pi)]
    return np.minimum(t, cap) if cap is not None else t


def kappa_direct(pi, seq: str, cap: int | None = None) -> np.ndarray:
    return kappa_from_columns(suffix_columns(events(pi, seq)), 8, cap)


@lru_cache(maxsize=None)
def w4_kappa() -> np.ndarray:
    return kappa_from_columns(suffix_columns(W4_EVENTS), 4)


def all_perms() -> np.ndarray:
    return np.array(list(itertools.permutations(range(8))), dtype=np.int64)


def perm_pattern_matrix(perms: np.ndarray) -> np.ndarray:
    """P[i, E'] = Pi_i E' (time pattern E' -> local pattern), for every perm row."""
    Ep = np.arange(256)
    out = np.zeros((len(perms), 256), dtype=np.int64)
    for g in range(8):
        out |= ((Ep[None, :] >> g) & 1) << perms[:, g:g + 1]
    return out


# ================================================================ code tables
@lru_cache(maxsize=None)
def mu_table(d: int, cap: int) -> np.ndarray:
    """mu_d(sigma, ell) = min{|x| : Hx = sigma, |x| = ell mod 2}, capped at cap.

    Dense over all 2^(r+1) states (index = key), breadth-first search in the
    Cayley graph of F_2^(r+1) generated by the data columns (H e_q, 1)."""
    code = Code(d)
    size = 1 << (code.r + 1)
    dist = np.full(size, cap, dtype=np.uint8)
    dist[0] = 0
    gens = [code.key(1 << q) for q in range(code.n)]
    frontier = np.array([0], dtype=np.int64)
    for level in range(1, cap):
        for g in gens:
            cand = frontier ^ g
            new = cand[dist[cand] == cap]
            dist[new] = level
        frontier = np.flatnonzero(dist == level)
        if frontier.size == 0:
            break
    dist.setflags(write=False)
    return dist


def m_table_w4(code: Code, cap: int) -> np.ndarray:
    """M_d by Dijkstra/Dial in the Cayley graph whose generators are the data
    columns (cost 1) and, for every weight-4 gadget j and pattern E != 0, the
    move key_j(E) with cost kappa_w4(E).  Dense; use only for r <= 15."""
    size = 1 << (code.r + 1)
    gens: dict[int, int] = {}
    for q in range(code.n):
        k = code.key(1 << q)
        gens[k] = min(gens.get(k, cap), 1)
    k4 = w4_kappa()
    for row in code.w4:
        bk = code.block_keys(row)
        for E in range(1, 16):
            k = int(bk[E])
            c = int(k4[E])
            if k and c < gens.get(k, cap):
                gens[k] = c
    dist = np.full(size, cap, dtype=np.int64)
    dist[0] = 0
    idx = np.arange(size)
    for _ in range(cap):
        new = dist.copy()
        for g, c in gens.items():
            np.minimum(new, dist[idx ^ g] + c, out=new)
        new = np.minimum(new, cap)
        if np.array_equal(new, dist):
            break
        dist = new
    return dist


def m_table_explicit(code: Code, cap: int) -> dict[int, int]:
    """Literal M_d: BFS over (key, weight-4 flag bits) with every fixed column
    (data, weight-4 location, weight-4 flag measurement) as a cost-1 move.
    Returns {key: cost} for keys reachable with cost < cap and zero flags."""
    nf = len(code.w4)
    gens = set()
    for q in range(code.n):
        gens.add(code.key(1 << q) << nf)
    for j in range(nf):
        gens.add(1 << j)
    for j, row in enumerate(code.w4):
        for dm, fm in suffix_columns(W4_EVENTS):
            g = (code.key(code.embed(row, dm)) << nf) | ((fm & 1) << j)
            if g:
                gens.add(g)
    dist = {0: 0}
    frontier = [0]
    for level in range(1, cap):
        nxt = []
        for s in frontier:
            for g in gens:
                t = s ^ g
                if t not in dist:
                    dist[t] = level
                    nxt.append(t)
        frontier = nxt
    mask = (1 << nf) - 1
    out: dict[int, int] = {}
    for s, c in dist.items():
        if s & mask == 0:
            out[s >> nf] = min(out.get(s >> nf, cap), c)
    return out


# ============================================================ global verdict
def block_moves(code: Code, table: np.ndarray, row: int, mu: np.ndarray, d: int, prune: bool):
    """{key: min kappa} over E != 0 with kappa(E) < d (and not dominated if prune)."""
    bk = code.block_keys(row)
    mv: dict[int, int] = {}
    for E in range(1, 256):
        c = int(table[E])
        if c >= d:
            continue
        k = int(bk[E])
        if prune and c >= int(mu[k]):
            continue
        if c < mv.get(k, d):
            mv[k] = c
    return mv


def min_bad_weight(code: Code, table: np.ndarray, d: int | None = None, prune: bool = True,
                   mu: np.ndarray | None = None) -> int:
    """w*(S) capped at d from the reduction theorem (min-plus DP over blocks).

    ``table`` is the (capped or uncapped) local toll table of the schedule,
    used on every weight-8 block; ``mu`` the code table (= M_d) capped at >= d."""
    d = code.d if d is None else d
    if mu is None:
        mu = mu_table(code.d, max(d, code.d))
    best = int(mu[1])
    if not code.w8:
        return min(best, d)
    size = 1 << (code.r + 1)
    if size <= (1 << 17):
        R = np.full(size, d, dtype=np.int64)
        R[0] = 0
        idx = np.arange(size)
        for row in code.w8:
            mv = block_moves(code, table, row, mu, d, prune)
            Rn = R.copy()
            for g, w in mv.items():
                np.minimum(Rn, R[idx ^ g] + w, out=Rn)
            R = np.minimum(Rn, d)
        tot = R + mu[idx ^ 1].astype(np.int64)
        return int(min(best, int(tot.min()), d))
    states = {0: 0}
    for row in code.w8:
        mv = block_moves(code, table, row, mu, d, prune)
        new = dict(states)
        for s, c in states.items():
            for g, w in mv.items():
                nc = c + w
                if nc < d and nc < new.get(s ^ g, d):
                    new[s ^ g] = nc
        states = new
    for s, c in states.items():
        best = min(best, c + int(mu[s ^ 1]))
    return min(best, d)


def single_block_bound(code: Code, table: np.ndarray, row: int, mu: np.ndarray) -> int:
    """min_E kappa(E) + mu(key_b(E) + (0,1)) for one block (E = 0 included)."""
    bk = code.block_keys(row)
    return int(np.min(table + mu[bk ^ 1].astype(np.int64)))


# ===================================================== independent brute force
def column_list(code: Code, pi=None, seq: str | None = None, w4_events=W4_EVENTS):
    """All columns of the X-sector model as (label, data mask, flag mask).

    Built by explicit propagation of an ancilla X fault (independent of
    :func:`suffix_columns`).  Flag numbering: weight-4 flags first (row
    order), then flags 2b, 2b+1 of weight-8 block b."""
    cols = []
    for q in range(code.n):
        cols.append((f"data{q}", 1 << q, 0))
    for f in range(code.n_flags):
        cols.append((f"flag{f}", 0, 1 << f))

    def gadget(evs_global, label):
        for k in range(len(evs_global)):
            dm = fm = 0
            for kind, tgt in evs_global[k:]:   # X on the ancilla before event k reaches every later target
                if kind == "d":
                    dm ^= 1 << tgt
                else:
                    fm ^= 1 << tgt
            cols.append((f"{label}loc{k}", dm, fm))

    for j, row in enumerate(code.w4):
        sup = code.checks[row]
        evs = [("d", sup[x]) if kind == "d" else ("f", j) for kind, x in w4_events]
        gadget(evs, f"w4[{row}]")
    for b, row in enumerate(code.w8):
        sup = code.checks[row]
        base = len(code.w4) + 2 * b
        evs = [("d", sup[x]) if kind == "d" else ("f", base + x) for kind, x in events(pi, seq)]
        gadget(evs, f"w8[{row}]")
    return cols


def column_keys(code: Code, pi=None, seq: str | None = None, w4_events=W4_EVENTS) -> list[int]:
    """Packed keys ((syndrome | flags << r) << 1) | parity of every column."""
    out = []
    for _, dm, fm in column_list(code, pi, seq, w4_events):
        out.append(((code.syndrome(dm) | (fm << code.r)) << 1) | (dm.bit_count() & 1))
    return out


def subset_xor_levels(vals, h: int) -> list[np.ndarray]:
    """levels[s] = set of XORs of exactly s distinct elements of vals (s <= h)."""
    U = np.array(sorted(set(int(v) for v in vals)), dtype=np.uint64)
    levels = [np.zeros(1, dtype=np.uint64)]
    cur_v = np.zeros(1, dtype=np.uint64)
    cur_l = np.full(1, -1, dtype=np.int64)
    for _ in range(h):
        vs, ls = [], []
        for j in range(len(U)):
            sel = cur_l < j
            if sel.any():
                vs.append(cur_v[sel] ^ U[j])
                ls.append(np.full(int(sel.sum()), j, dtype=np.int64))
        cur_v = np.concatenate(vs) if vs else np.zeros(0, dtype=np.uint64)
        cur_l = np.concatenate(ls) if ls else np.zeros(0, dtype=np.int64)
        levels.append(np.unique(cur_v))
    return levels


def mitm_min_bad(keys, bound: int) -> int:
    """Smallest size of a set of columns with total key == 1 (zero syndrome,
    zero flags, odd parity), if <= bound; else bound + 1.  Exhaustive
    meet-in-the-middle over subsets of size <= ceil(bound/2)."""
    nz = [k for k in keys if k]
    h = (bound + 1) // 2
    levels = subset_xor_levels(nz, h)
    one = np.uint64(1)
    for w in range(1, bound + 1):
        for a in range(0, w // 2 + 1):
            b = w - a
            if b > h:
                continue
            if np.isin(levels[a] ^ one, levels[b]).any():
                return w
    return bound + 1


# ====================================================== Pauli-frame circuits
class Circuit:
    """A Clifford circuit of preparations, CNOTs and measurements.

    ops: ('RZ', q) | ('RX', q) | ('CX', c, t) | ('MZ', q) | ('MX', q).
    Measurement j is the j-th measurement op; ``tags[j]`` labels it."""

    def __init__(self):
        self.ops: list[tuple] = []
        self.nq = 0
        self.tags: list = []
        self.meas_index: dict[int, int] = {}

    def qubit(self) -> int:
        self.nq += 1
        return self.nq - 1

    def add(self, *op, tag=None):
        if op[0] in ("MZ", "MX"):
            self.meas_index[len(self.ops)] = len(self.tags)
            self.tags.append(tag)
        self.ops.append(tuple(op))

    def propagate(self, start: int, x: int, z: int):
        """Insert the Pauli frame (x, z) just before op ``start`` and push it
        to the end.  Returns (x_final, z_final, flipped-measurement bitmask)."""
        flips = 0
        for i in range(start, len(self.ops)):
            op = self.ops[i]
            kind = op[0]
            if kind == "CX":
                c, t = op[1], op[2]
                if x >> c & 1:
                    x ^= 1 << t
                if z >> t & 1:
                    z ^= 1 << c
            elif kind == "MZ":
                if x >> op[1] & 1:
                    flips |= 1 << self.meas_index[i]
            elif kind == "MX":
                if z >> op[1] & 1:
                    flips |= 1 << self.meas_index[i]
            elif kind in ("RZ", "RX"):
                q = op[1]
                x &= ~(1 << q)
                z &= ~(1 << q)
        return x, z, flips

    def single_faults(self, data_qubits=(), paulis: str = "full"):
        """Yield (location, (start, x, z) or ('flip', j)) for every single fault.

        paulis='full': all nontrivial Paulis after preps/CNOTs, measurement
        flips, and single-qubit Paulis on the given data qubits at time 0;
        paulis='x': only the X-parts (X-type Paulis and Z-basis flips)."""
        one = ((1, 0), (0, 1), (1, 1)) if paulis == "full" else ((1, 0),)
        for q in data_qubits:
            for xb, zb in one:
                yield (("data", q), (0, xb << q, zb << q))
        for i, op in enumerate(self.ops):
            kind = op[0]
            if kind in ("RZ", "RX"):
                q = op[1]
                for xb, zb in one:
                    yield ((i, kind, q), (i + 1, xb << q, zb << q))
            elif kind == "CX":
                c, t = op[1], op[2]
                for (xc, zc), (xt, zt) in itertools.product(((0, 0),) + one, repeat=2):
                    if xc or zc or xt or zt:
                        yield ((i, "CX", c, t), (i + 1, (xc << c) | (xt << t), (zc << c) | (zt << t)))
            elif kind in ("MZ", "MX"):
                if paulis == "full" or kind == "MZ":
                    yield ((i, kind, op[1]), ("flip", self.meas_index[i]))

    def effect(self, fault):
        if fault[0] == "flip":
            return 0, 0, 1 << fault[1]
        start, x, z = fault
        return self.propagate(start, x, z)


def build_round(code: Code, pi=None, seq: str | None = None, *, z_flags: bool = True,
                z_events_reversed: bool = False, order: str = "XZ", circ: Circuit | None = None,
                data=None):
    """One round of flagged extraction on fresh ancillas and flags.

    X-check gadget: ancilla RX, CX ancilla->data / ancilla->flag in event
    order, MX ancilla; flags RZ ... MZ.  Z-check gadget: the Hadamard dual
    (ancilla RZ, CX data->ancilla / flag->ancilla, MZ ancilla; flags RX ...
    MX), with the same event order (or its reversal).  ``order`` is 'XZ'
    (X sub-round first), 'ZX', or 'alt' (X and Z gadgets of each check
    alternate, so the two types interleave).  Measurement tags:
    ('xanc'|'zanc', row) and ('xflag'|'zflag', flag index)."""
    c = circ if circ is not None else Circuit()
    if data is None:
        data = [c.qubit() for _ in range(code.n)]

    def gadget_events(row):
        if len(code.checks[row]) == 4:
            return list(W4_EVENTS), 1
        return list(events(pi, seq)), 2

    def flag_id(row, f):
        if len(code.checks[row]) == 4:
            return code.w4.index(row)
        return len(code.w4) + 2 * code.w8.index(row) + f

    if not hasattr(c, "gadgets"):
        c.gadgets = {}

    def x_gadget(row):
        evs, nf = gadget_events(row)
        a = c.qubit()
        fl = [c.qubit() for _ in range(nf)]
        rec = {"prep": len(c.ops), "cx": [], "flag_meas": [], "anc": a}
        c.add("RX", a)
        for q in fl:
            c.add("RZ", q)
        sup = code.checks[row]
        for kind, x in evs:
            rec["cx"].append(len(c.ops))
            c.add("CX", a, data[sup[x]] if kind == "d" else fl[x])
        c.add("MX", a, tag=("xanc", row))
        for f, q in enumerate(fl):
            rec["flag_meas"].append(len(c.ops))
            c.add("MZ", q, tag=("xflag", flag_id(row, f)))
        c.gadgets.setdefault(("X", row), []).append(rec)

    def z_gadget(row):
        evs, nf = gadget_events(row)
        if z_events_reversed:
            evs = evs[::-1]
        a = c.qubit()
        fl = [c.qubit() for _ in range(nf)] if z_flags else []
        rec = {"prep": len(c.ops), "cx": [], "flag_meas": [], "anc": a}
        c.add("RZ", a)
        for q in fl:
            c.add("RX", q)
        sup = code.checks[row]
        for kind, x in evs:
            if kind == "d":
                rec["cx"].append(len(c.ops))
                c.add("CX", data[sup[x]], a)
            elif z_flags:
                rec["cx"].append(len(c.ops))
                c.add("CX", fl[x], a)
        c.add("MZ", a, tag=("zanc", row))
        for f, q in enumerate(fl):
            rec["flag_meas"].append(len(c.ops))
            c.add("MX", q, tag=("zflag", flag_id(row, f)))
        c.gadgets.setdefault(("Z", row), []).append(rec)

    subs = {"X": x_gadget, "Z": z_gadget}
    if order == "alt":                      # X and Z gadgets interleaved check by check
        for row in range(code.r):
            x_gadget(row)
            z_gadget(row)
        return c, data
    for kind in order:
        for row in range(code.r):
            subs[kind](row)
    return c, data


# ============================================================== result files
def load_valid(d: int):
    """Valid (placement id, pi) pairs of a twoflag sweep result file, or None."""
    p = TWOFLAG_RESULTS / f"d{d}_valid.csv.gz"
    if not p.exists():
        return None
    out = []
    with gzip.open(p, "rt") as f:
        next(f)
        for line in f:
            pid, _, pi = line.strip().split(",")
            out.append((int(pid), tuple(int(ch) for ch in pi)))
    return out


def random_schedules(k: int, gen: np.random.Generator):
    P = canonical_placements()
    out = []
    for _ in range(k):
        out.append((tuple(int(x) for x in gen.permutation(8)), P[int(gen.integers(len(P)))]))
    return out


def fmt_counts(d: dict) -> str:
    return ", ".join(f"{k}:{v}" for k, v in sorted(d.items()))


def comb(n: int, k: int) -> int:
    return math.comb(n, k)


# ================================================= witnesses and orbit tools
def kappa_with_witness(cols, nbits: int = 8):
    """(kappa table, argmin location-subset mask) by enumerating all subsets."""
    m = len(cols)
    data = np.zeros(1, dtype=np.int64)
    flags = np.zeros(1, dtype=np.int64)
    size = np.zeros(1, dtype=np.int64)
    for dm, fm in cols:
        data = np.concatenate([data, data ^ dm])
        flags = np.concatenate([flags, flags ^ fm])
        size = np.concatenate([size, size + 1])
    cost = size + np.bitwise_count(flags.astype(np.uint64)).astype(np.int64)
    order = np.lexsort((np.arange(1 << m), cost))      # cheapest first
    t = np.full(1 << nbits, BIG, dtype=np.int64)
    arg = np.full(1 << nbits, -1, dtype=np.int64)
    seen = np.zeros(1 << nbits, dtype=bool)
    for i in order:
        E = int(data[i])
        if not seen[E]:
            seen[E] = True
            t[E] = int(cost[i])
            arg[E] = int(i)
    return t, arg


def per_key_min(table: np.ndarray, keys: np.ndarray) -> dict:
    """{key: min table[E] over E with keys[E] == key}."""
    u, inv = np.unique(keys, return_inverse=True)
    out = np.full(len(u), 1 << 30, dtype=np.int64)
    np.minimum.at(out, inv, np.asarray(table, dtype=np.int64))
    return dict(zip(u.tolist(), out.tolist()))


def time_index_matrix(perms: np.ndarray) -> np.ndarray:
    """TI[i, E] = perms[i]^{-1} E (local pattern -> time pattern), int32."""
    E = np.arange(256)
    out = np.zeros((len(perms), 256), dtype=np.int32)
    for g in range(8):
        out |= (((E[None, :] >> perms[:, g:g + 1]) & 1) << g).astype(np.int32)
    return out


def data_realisation(code: Code, state: int, mu: np.ndarray) -> list[int]:
    """Qubits of a minimum-weight data error with key ``state`` (needs mu exact there)."""
    out = []
    gens = [code.key(1 << q) for q in range(code.n)]
    while state:
        here = int(mu[state])
        for q, g in enumerate(gens):
            if int(mu[state ^ g]) == here - 1:
                out.append(q)
                state ^= g
                break
        else:
            raise ValueError("mu table not exact at this state")
    return out


def dp_witness(code: Code, pi, seq: str, cap: int):
    """A minimum bad set from the reduction theorem, as column labels of
    :func:`column_list`, together with its size w*.  ``cap`` must exceed w*
    (states of cost >= cap are dropped); dominated block patterns are pruned
    (dominance lemma), which does not change the optimum."""
    mu = mu_table(code.d, max(cap, code.d) + 2)
    loc_cols = suffix_columns(events(pi, seq)) if code.w8 else []
    if code.w8:
        tab, arg = kappa_with_witness(loc_cols)
    layers = []
    states = {0: (0, None)}
    for b, row in enumerate(code.w8):
        bk = code.block_keys(row)
        best = {}
        for E in range(1, 256):
            c = int(tab[E])
            if c >= cap:
                continue
            k = int(bk[E])
            if c >= int(mu[k]):
                continue
            if c < best.get(k, (cap, 0))[0]:
                best[k] = (c, E)
        new = {s: (c, (s, 0)) for s, (c, _) in states.items()}
        for s, (c, _) in states.items():
            for k, (w, E) in best.items():
                nc = c + w
                t = s ^ k
                if nc < cap and nc < new.get(t, (cap, None))[0]:
                    new[t] = (nc, (s, E))
        layers.append(new)
        states = new
    best_s, best_cost = None, None
    for s, (c, _) in states.items():
        tot = c + int(mu[s ^ 1])
        if best_cost is None or tot < best_cost:
            best_s, best_cost = s, tot
    labels = []
    s = best_s
    for b in range(len(code.w8) - 1, -1, -1):
        c, (prev, E) = layers[b][s]
        row = code.w8[b]
        if E:
            mask = int(arg[E])
            fl = 0
            for k in range(len(loc_cols)):
                if mask >> k & 1:
                    labels.append(f"w8[{row}]loc{k}")
                    fl ^= loc_cols[k][1]
            base = len(code.w4) + 2 * b
            for f in range(2):
                if fl >> f & 1:
                    labels.append(f"flag{base + f}")
        s = prev
    for q in data_realisation(code, best_s ^ 1, mu):
        labels.append(f"data{q}")
    return labels, best_cost
