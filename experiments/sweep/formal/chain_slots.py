"""Check the chain reindexing from physical coordinates, with formal XOR labels."""

import argparse

OCT = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQ = ((2, 5), (5, 2), (8, 5), (5, 8))


def leg(i):
    return (i, -1) if i % 2 else (-1, i)


def virtual(i):
    return (i - 1, -1) if i % 2 else (-1, i - 1)


def step(f):
    a, b = f
    p = (a + b) % 2
    return a + p, b + 1 - p


def point(f, offset):
    return offset[0] - 10 * f[0], offset[1] - 10 * f[1]


def check(L, *, project=False):
    def require(ok, *detail):
        if not ok:
            raise ArithmeticError(L, detail)

    require(L >= 0)
    cells = {(a, r - a) for r in range(L + 1) for a in range(r + 1)}
    squares = {point(f, v): f for f in cells for v in SQ}
    faces = {f: range(8 if sum(f) < L else 4) for f in cells}
    for i in range(L + 1):
        faces[leg(i)] = (2, 4, 6, 7) if i % 2 else (3, 5, 6, 7)
    sites = set(squares) | {point(f, OCT[j]) for f in faces for j in faces[f]}
    require(len(sites) == (L + 1) * (L + 3) + (L + 2) ** 2)
    if project:
        from twoflag.family import build

        patch = build(2 * L + 3)
        require(patch.n == len(sites) and set(patch.xy) == sites, "project qubits")
        require(len(patch.faces) == len(faces) + len(cells), "project check count")
        for name, support in patch.faces.items():
            pos = tuple(patch.xy[q] for q in support)
            if name[0] == "sq":
                f = (name[2], name[1] - name[2])
                require(set(pos) == {point(f, v) for v in SQ}, name)
            elif name[0] in ("right", "top"):
                f = leg(name[1])
                require(set(pos) == {point(f, OCT[j]) for j in faces[f]}, name)
            else:
                f = name[1:]
                require(pos == tuple(point(f, OCT[j]) for j in faces[f]), name, "order")
        del patch
    slots = {}
    for x, y in sites:
        links = []
        for h, (u, v) in enumerate(OCT):
            if (u - x) % 10 or (v - y) % 10:
                continue
            f = ((u - x) // 10, (v - y) // 10)
            j = h ^ (sum(f) % 2)
            require(f not in faces or h in faces[f], f, h)
            # A triple denotes x_spin XOR t_mask XOR NOT delta_square.
            # None in any field means its entire term is zero.
            spin = f if f in faces else None
            mask = (f, j) if len(faces.get(f, ())) == 8 else None
            special = h in (0, 1, 6, 7)
            square = squares.get((x, y)) if special else None
            slots[f, j] = ((x, y), (spin, mask, square))
            links.append(2 * (j % 2) + special)
        require(sorted(links) in ([0, 1], [2, 3]), (x, y), links)

    def take(f, j, spin=None, mask=None, square=None):
        q, value = slots.pop((f, j))
        require(value == (spin, mask, square), f, j, value)
        return q

    def n(f):
        return (f[0] + 1, f[1] + 1) if sum(f) + 2 <= L else None

    def real(f, j):
        mask = (f, j) if min(f) >= 0 and sum(f) < L else None
        square = f if j < 2 else n(f) if j >= 6 else None
        return take(f, j, f, mask, square)

    for i in range(L + 1):
        f, p = leg(i), virtual(i)
        m = step(f)
        require(take(p, 6, square=m) == real(f, 2), "start", i)
        take(p, 7, square=m)
        real(f, 7)
        while True:
            g = step(f)
            r = sum(g)
            key = i + 1 if i % 2 == 0 else -i
            a = r // 2 - key // 2
            require(g == (a, r - a) and g[1] - g[0] + 1 - r % 2 == key, "chain coordinate", g)
            require(real(f, 4) == real(g, 0) and real(f, 6) == real(g, 2), "edge", f)
            real(g, 1)
            real(g, 3)
            if sum(g) == L:
                require(n(f) is None, "terminal", f)
                break
            require(n(f) == step(g), "two steps", f)
            real(g, 5)
            real(g, 7)
            f = g
    require(len(slots) == 2 * (L + 2), "zero count")
    for i in range(1, L + 2):
        take(virtual(i), 3)
        take(virtual(i), 5)
    take(virtual(L + 1), 7)
    take(virtual(L + 2), 3)
    require(not slots, "unused slot")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lengths", type=int, nargs="*")
    parser.add_argument("--project", action="store_true", help="also compare twoflag.family.build")
    args = parser.parse_args()
    lengths = args.lengths or list(range(33))
    for length in lengths:
        check(length, project=args.project)
    print(f"Verified {len(lengths)} patches, {sum(i + 1 for i in lengths)} chains, "
          f"max d={2 * max(lengths) + 3}, project={args.project}.")
