"""Evaluate a single arbitrary frontier assignment after a partial T9 strip.

Read POLYNOMIAL_WIDTH.md and EXACT_TRACKS.md. Only the standard library
and all_d_certificate.py are needed to run the query.
"""

from __future__ import annotations

from all_d_certificate import MASK, SLOTS, Form, P, Strip, check, track


def generators(L: int, k: int, v: int):
    """Physical (10u, 10v) in the order of Strip.row(v)."""
    w = v - 1
    K = L - 1 - L % 2
    first, last = k == K + 2, k == -K
    for u in (k, k - 1, k - 2):
        if (u - w) % 2 == 0 or abs(u) > w + 1:
            continue
        for h in (3, -3):
            a = 10 * u + h
            if (first or a < 10 * k) and (last or a > 10 * (k - 2)):
                for b in (-3, 3):
                    yield a, 10 * w + b
    if v == L:
        for u in (k + 1, k, k - 1, k - 2):
            if (u - L) % 2 or abs(u) > L:
                continue
            for h in (-7, 7):
                a = 10 * u + h
                if (first or a < 10 * k) and (last or a > 10 * (k - 2)):
                    yield a, 10 * L - 3
        if first and L % 2 == 0:
            yield 10 * L + 13, 10 * L - 3
        if last and L % 2 == 1:
            yield -10 * L - 13, 10 * L - 3
    for u in (k, k - 1):
        if (u - w) % 2 == 0 and abs(u) <= w:
            yield 10 * u, 10 * w


def order_key(pos):
    """Plan's increasing sort key, at a data site or an octagon centre."""
    u, v = pos
    if u % 10:
        return -u, v, 0
    return -u + 3, v - 7, -1


def strip_of(L, pos):
    """Select the odd strip containing a data site or an octagon centre."""
    K = L - 1 - L % 2
    return max(-K, min(K + 2, 2 * ((pos[0] + 9) // 20) + 1))


def restrict_options(options, mode):
    """T9 modes, cross-checked against Plan pruning in constant_width.py."""
    if len(options) == 2 or mode == "all":
        return options
    return tuple(
        (mask, price)
        for e, (mask, price) in enumerate(options)
        if e == 0
        or (
            price < min(e.bit_count(), 8 - e.bit_count())
            and (mode == "sub" or price == 1)
        )
    )


def rows(L, k, selected, mode):
    """Stream the activated part of the specified strip, one row at a time."""
    K = L - 1 - L % 2
    if L < 2 or k % 2 != 1 or k < -K or k > K + 2:
        raise ValueError("invalid strip")
    if mode not in ("minimal", "sub", "all"):
        raise ValueError("invalid move set")
    strip = Strip(Form(L), Form(k))
    bottom = k - 4 if k >= 3 else (-1 if k == 1 else -k - 1)
    for v in range(L, bottom - 1, -1):
        row = strip.row(Form(v))
        items = []
        for pos, options in zip(generators(L, k, v), row.generators, strict=True):
            check((pos[0] % 10 == 0) == (len(options) == 128))
            if not selected(pos):
                continue
            items.append(restrict_options(options, mode))
        yield v, row.actions, items


def add_items(costs, items):
    for options in items:
        result = costs.copy()
        for mask, price in options[1:]:
            for key, cost in costs.items():
                dest = key ^ (mask << 2)
                val = cost + price
                if dest not in result or result[dest] > val:
                    result[dest] = val
        costs = result
    return costs


def transition(costs, actions, target, parity):
    """Constrain one row, propagate old-cut tracks, forget the row."""
    if target < 0 or target > MASK:
        raise ValueError("expected five syndrome bits")
    nxt = {}
    for key, cost in costs.items():
        raw, st = key >> 2, key & 3
        required = (raw & MASK) ^ target
        if required >> 2:
            continue
        if actions.top:
            old_p = parity ^ (raw // P)
            if old_p and actions.old == "X":
                continue
            st = 3 * old_p
        else:
            check(raw < P)
        if (actions.old == "H0" and required & 2) or (
            actions.old == "H1" and required & 1
        ):
            continue
        result = track(actions.old, st, required, actions.old_terminal, False)
        if result is None:
            continue
        state, charge, rate = result
        check(not rate)
        dest = (((raw % P) >> SLOTS) << 2) | state
        val = cost + charge
        if dest not in nxt or nxt[dest] > val:
            nxt[dest] = val
    return nxt


def query(L, k, selected, parity, target, mode="minimal"):
    """Minimum cost or None. O(d) time with fixed-size register spaces.

    selected((10u, 10v)) chooses the items of strip k. All earlier strips
    are complete. target(v) returns five syndrome bits from u=k+1 (LSB)
    down to k-3 (MSB), padded by zeros outside the current frontier.
    Both callbacks can be generated on demand. parity is transformed parity.
    """
    if parity not in (0, 1):
        raise ValueError("expected binary parity")
    costs = {0: 0}
    for v, actions, items in rows(L, k, selected, mode):
        costs = transition(add_items(costs, items), actions, target(v), parity)
    check(all(key == 0 for key in costs))
    return costs.get(0)
