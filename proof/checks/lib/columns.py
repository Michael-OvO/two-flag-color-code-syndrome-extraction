"""Fault columns of one gadget and its toll table kappa.

A schedule of the weight-8 gadget is a placement string ``seq`` together with
a CNOT order ``pi`` in S_8: the g-th data CNOT in time touches local index
``pi[g]``.  An X fault on the syndrome ancilla just before event k spreads to
every later target, so *location column* k is the sum of events k..m-1, a
pair (data mask over local indices, flag mask).

kappa_S(E) is the least cost |Y| + |flags(Y)| of a set Y of location columns
whose data parts sum to the local pattern E: the faults in Y, plus one
measurement fault for every flag they leave raised.
"""
from __future__ import annotations

import itertools
from functools import lru_cache

import numpy as np

W4_EVENTS = (("d", 0), ("f", 0), ("d", 1), ("d", 2), ("f", 0), ("d", 3))   # the fixed weight-4 gadget D F D D F D
IDENTITY = tuple(range(8))
REVERSAL = tuple(range(7, -1, -1))
# Initial entry of a toll table, for patterns that no column subset produces.  Larger than any toll:
# a gadget has at most 12 locations and 2 flags.
UNREACHABLE = 99


def events(pi, seq: str):
    """Time-ordered events of a gadget: ('d', local index) or ('f', flag index).

    Flag characters '1', '2' are flags 0, 1; the 'F' of a single-flag string is flag 0."""
    out, n_data = [], 0
    for ch in seq:
        if ch == "D":
            out.append(("d", pi[n_data]))
            n_data += 1
        elif ch == "F":
            out.append(("f", 0))
        else:
            out.append(("f", int(ch) - 1))
    return tuple(out)


def suffix_columns(gadget_events):
    """Location columns: column k = sum of events k..m-1, as (data mask, flag mask)."""
    out = []
    data = flags = 0
    for kind, target in reversed(gadget_events):
        if kind == "d":
            data ^= 1 << target
        else:
            flags ^= 1 << target
        out.append((data, flags))
    out.reverse()
    return out


def subset_sums(cols):
    """(data sum, flag sum, size) of every subset of ``cols``; subset mask = array index."""
    data = np.zeros(1, dtype=np.int64)
    flags = np.zeros(1, dtype=np.int64)
    size = np.zeros(1, dtype=np.int64)
    for data_mask, flag_mask in cols:
        data = np.concatenate([data, data ^ data_mask])
        flags = np.concatenate([flags, flags ^ flag_mask])
        size = np.concatenate([size, size + 1])
    return data, flags, size


def kappa_from_columns(cols, nbits: int = 8, cap: int | None = None) -> np.ndarray:
    """kappa(E) = min over subsets Y with data(Y) = E of |Y| + |flags(Y)|, by enumerating all subsets."""
    data, flags, size = subset_sums(cols)
    cost = size + np.bitwise_count(flags.astype(np.uint64)).astype(np.int64)
    table = np.full(1 << nbits, UNREACHABLE, dtype=np.int64)
    np.minimum.at(table, data, cost)
    if cap is not None:
        table = np.minimum(table, cap)
    return table


def kappa_direct(pi, seq: str, cap: int | None = None) -> np.ndarray:
    """kappa_{pi,P} from the columns of the schedule itself."""
    return kappa_from_columns(suffix_columns(events(pi, seq)), 8, cap)


@lru_cache(maxsize=None)
def _base_kappa(seq: str) -> bytes:
    return kappa_direct(IDENTITY, seq).astype(np.int16).tobytes()


def base_kappa(seq: str) -> np.ndarray:
    """Uncapped kappa_{id,P}: the table of the placement with the identity CNOT order."""
    return np.frombuffer(_base_kappa(seq), dtype=np.int16).astype(np.int64)


@lru_cache(maxsize=None)
def _time_index(pi: tuple) -> np.ndarray:
    E = np.arange(256)
    T = np.zeros(256, dtype=np.int64)
    for g, local in enumerate(pi):
        T |= ((E >> local) & 1) << g
    return T


def time_index(pi) -> np.ndarray:
    """T[E] = pi^{-1} E, the time pattern of the local pattern E: time bit g = local bit pi[g]."""
    return _time_index(tuple(int(x) for x in pi))


def kappa(pi, seq: str, cap: int | None = None) -> np.ndarray:
    """kappa_{pi,P} by the relabelling lemma: the base table read through pi."""
    table = base_kappa(seq)[time_index(pi)]
    return np.minimum(table, cap) if cap is not None else table


@lru_cache(maxsize=None)
def w4_kappa() -> np.ndarray:
    """The toll table of the fixed weight-4 gadget (16 patterns)."""
    return kappa_from_columns(suffix_columns(W4_EVENTS), 4)


def per_key_min(table: np.ndarray, keys: np.ndarray) -> dict:
    """{key: min of table[E] over the patterns E with keys[E] == key}."""
    distinct, group = np.unique(keys, return_inverse=True)
    out = np.full(len(distinct), np.iinfo(np.int64).max, dtype=np.int64)
    np.minimum.at(out, group, np.asarray(table, dtype=np.int64))
    return dict(zip(distinct.tolist(), out.tolist()))


# ------------------------------------------------------------- all of S_8 at once
def all_perms() -> np.ndarray:
    """The 8! CNOT orders, one per row, in lexicographic order."""
    return np.array(list(itertools.permutations(range(8))), dtype=np.int64)


def perm_pattern_matrix(perms: np.ndarray) -> np.ndarray:
    """P[i, T] = perms[i] applied to the time pattern T (time pattern -> local pattern)."""
    T = np.arange(256)
    out = np.zeros((len(perms), 256), dtype=np.int64)
    for g in range(8):
        out |= ((T[None, :] >> g) & 1) << perms[:, g:g + 1]
    return out


def time_index_matrix(perms: np.ndarray) -> np.ndarray:
    """TI[i, E] = perms[i]^{-1} E (local pattern -> time pattern), as int32."""
    E = np.arange(256)
    out = np.zeros((len(perms), 256), dtype=np.int32)
    for g in range(8):
        out |= (((E[None, :] >> perms[:, g:g + 1]) & 1) << g).astype(np.int32)
    return out
