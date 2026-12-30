"""Check generated witnesses by direct propagation and sparse face syndromes.

This independent reference check consumes a single witness iterator. It
doesn't construct any large patch. The order checks for data qubits are
specific to the nine-seed generator, unlike the underlying fault model.
Small distances use twoflag.family.ROW_ORDER for historical row IDs.
"""
from __future__ import annotations

from math import isqrt


def _require(condition, error):
    if not condition:
        raise ValueError(error)


def _anchor(d, row):
    if d <= 11:
        from twoflag.family import ROW_ORDER
        kind, a, b = ROW_ORDER[d][row]
        _require(kind == "oct", "fault outside an octagon")
        return a, b
    t = (d - 1) // 2
    index = row - t * (t + 1) // 2
    ell = (isqrt(1 + 8 * index) - 1) // 2
    a = index - ell * (ell + 1) // 2
    _require(0 <= ell < t - 1, "fault outside an octagon")
    return a, ell - a


def verify(w, placement, pi, labels=None):
    """Return the maximum number of simultaneously odd checks, or raise."""
    if labels is None:
        labels = w.labels()
    d = w.d
    t = (d - 1) // 2
    L = t - 1
    a, b = _anchor(d, w.row)
    ell = a + b
    _require((a, b) == (w.a, w.b), "row disagrees with block")
    data = iter(int(c) for c in pi)
    events = [("data", next(data)) if c == "D" else ("flag", int(c) - 1) for c in placement]
    odd = set()
    flags = parity = peak = total = data_count = 0
    ancilla_faults = set()

    # Each vertex belongs to a square and two adjacent infinite octagons.
    # Their offsets from the square are listed in vertex order R,T,B,L.
    octagons = (((-1, 0), (-1, -1)), ((0, -1), (-1, -1)),
                ((0, 0), (-1, 0)), ((0, 0), (0, -1)))
    # (square offset, vertex) for each local index of a full octagon.
    local = ((0, 0, 2), (0, 0, 3), (0, 1, 1), (1, 0, 0),
             (0, 1, 3), (1, 0, 2), (1, 1, 0), (1, 1, 1))

    def touch(i, j, v):
        nonlocal peak, parity
        parity ^= 1
        if i + j <= L:
            odd.symmetric_difference_update((("sq", i, j),))
        for di, dj in octagons[v]:
            x, y = i + di, j + dj
            if ((x >= 0 and y >= 0 and x + y <= L) or
                    (x == -1 and 0 <= y <= L and y % 2 == 0) or
                    (y == -1 and 0 <= x <= L and x % 2 == 1)):
                odd.symmetric_difference_update((("oct", x, y),))
        peak = max(peak, len(odd))

    # The initial seed has one extra point exactly for a member of the
    # exterior shape family. All other seeds have three extra points.
    base = sum(1 << (i ^ (ell % 2)) for i in (0, 1, 2, 4, 6))
    small = (w.shape & base).bit_count() in (1, 4)
    extra = 1 if small else 3
    prefix_size = (w.pattern ^ w.shape).bit_count() + extra
    hyp_length = d - 4 - extra - 2 * ell
    prefix = set()
    last_hyp = -1
    side_layers = [None, None]
    last_j = None
    for token in labels:
        total += 1
        if token.startswith("q"):
            q = int(token[1:])
            _require(token == f"q{q}" and 0 <= q < 2 * t * (t + 1) + d, "bad qubit ID")
            # Solve 2*k*(k+1) <= q for the complete layer k.
            k = (isqrt(1 + 2 * q) - 1) // 2
            pos = q - 2 * k * (k + 1) + int(k == t and t % 2 == 0)
            half, pos = divmod(pos, 2 * (k + 1))
            j, bit = divmod(pos, 2)
            vertex = 2 * half + bit
            touch(j, k - j, vertex)

            # Distinctness in constant space. The seed is bounded. The
            # hypotenuse ray ascends through high-numbered layers. Each
            # side ray contains adjacent R,T pairs on its own lower layer.
            _require(q not in prefix, "repeated seed qubit")
            pos = data_count - prefix_size
            if pos < 0:
                prefix.add(q)
            elif pos < hyp_length:
                _require(k >= ell + 2 and q > last_hyp, "invalid hypotenuse order")
                last_hyp = q
            else:
                pos -= hyp_length
                side = int(pos >= 2 * a)
                pos -= 2 * a * side
                _require(k < ell + 2 and vertex == pos % 2, "invalid side pair")
                if pos == 0:
                    _require(k not in side_layers, "side layers overlap")
                    side_layers[side] = k
                    last_j = j
                if pos % 2 == 0 and pos:
                    last_j += 2 * side - 1
                _require(k == side_layers[side] and j == last_j, "invalid side order")
            data_count += 1
            continue
        _require(token[0] in "gf" and token not in ancilla_faults, "invalid or repeated gadget fault")
        ancilla_faults.add(token)
        row, index = map(int, token[1:].split("."))
        _require(token == f"{token[0]}{row}.{index}" and row == w.row, "bad gadget label or row")
        if token[0] == "f":
            _require(0 <= index < 2, "bad flag index")
            flags ^= 1 << index
        else:
            _require(0 <= index < 12, "bad location")
            for kind, i in events[index:]:
                if kind == "flag":
                    flags ^= 1 << i
                else:
                    da, db, v = local[i]
                    touch(a + da, b + db, v)

    _require(total == w.weight and total < d and data_count == w.d - w.saving, "wrong weight")
    _require((flags, parity) == (0, 1) and not odd, "nonzero detectors or even parity")
    return peak
