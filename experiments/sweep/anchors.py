"""Verify the nine seeds for arbitrary block positions.

Python 3.10+, standard library only. The check uses coordinates, without
calling a distance solver or loading schedule lists. An optional upper
distance controls the finite check over all block positions.
"""

import sys
from itertools import combinations

OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
SQ = ((5, 2), (2, 5), (8, 5), (5, 8))

# Initial distance, four-bit support on O(0,0) as a hexadecimal mask,
# opening B_beta, opening S(u,v), remaining points. A_alpha always has alpha 0.
SEEDS = (
    (5, 0x17, 1, (0, 2), [(5, -12)]),
    (5, 0x47, 1, (1, 1), [(5, -8)]),
    (5, 0x53, 1, (1, 1), [(8, -5)]),
    (5, 0x55, -1, (1, 1), [(5, 8)]),
    (5, 0x56, -1, (1, 1), [(8, 5)]),
    (7, 0x69, -1, (1, 2), [(-8, -5), (-5, -12), (8, 5)]),
    (7, 0x6A, -1, (1, 2), [(-8, -5), (-5, -12), (5, 8)]),
    (7, 0x6C, 1, (1, 2), [(-8, -5), (-5, -12), (8, -5)]),
    (7, 0x78, 1, (1, 2), [(-8, -5), (-5, -12), (5, -8)]),
)


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def octagon(a, b):
    return tuple((x - 10 * a, y - 10 * b) for x, y in OFF)


def physical(depth, mirror=False):
    faces = []
    for a in range(depth + 1):
        for b in range(depth - a + 1):
            faces.append(set(octagon(a, b)[: 4 if a + b == depth else 8]))
            faces.append({(x - 10 * a, y - 10 * b) for x, y in SQ})
    faces.extend({octagon(-1, b)[i] for i in (3, 5, 6, 7)} for b in range(0, depth + 1, 2))
    faces.extend({octagon(a, -1)[i] for i in (2, 4, 6, 7)} for a in range(1, depth + 1, 2))
    if mirror:
        faces = [{(y, x) for x, y in row} for row in faces]
    qubits = set().union(*faces)
    require(len(qubits) == 2 * len(faces) + 1, ("size", depth, mirror))
    return qubits, faces


def defects(y):
    """Compute the complete infinite-tiling syndrome from the vertex offsets."""
    octs = set()
    sqs = set()
    for x, z in y:
        for offsets, odd, degree in ((OFF, octs, 2), (SQ, sqs, 1)):
            ids = {((s - x) // 10, (t - z) // 10) for s, t in offsets if (s - x) % 10 == (t - z) % 10 == 0}
            require(len(ids) == degree, ("incidence", x, z))
            odd ^= ids
    return octs, sqs


def expected_shapes(mirror, bulk):
    masks = {
        sum(1 << (i ^ mirror) for i in subset)
        for k in ((6, 7) if bulk else (6,))
        for subset in combinations((0, 1, 2, 4, k), 4)
    }
    return masks | {255 ^ m for m in masks}


def reflect(mask):
    return ((mask & 85) << 1) | ((mask & 170) >> 1)


def seed_support(seed):
    _, mask, _, _, extra = seed
    return set(extra) | {q for i, q in enumerate(octagon(0, 0)) if mask >> i & 1}


def logical_sites(d, a, b, mask):
    """Yield d sites of a logical realizing mask at (a,b) in O(1) working words.

    This streams the final coordinates of the x-then-y growth construction.
    Requesting a complementary mask changes only the four anchor sites.
    """
    if d < 5 or d % 2 != 1 or min(a, b) < 0 or d - 2 * (a + b) < 5:
        raise ValueError("Expected an odd distance >=5 and a full block")
    mirror = (a + b) % 2
    required = reflect(mask) if mirror else mask
    for start, m, gamma, (u, v), extra in SEEDS:
        if required in (m, 255 ^ m) and 0 <= mask <= 255 and start <= d - 2 * (a + b):
            break
    else:
        raise ValueError("Mask is not a critical shape at this block")

    for i, site in enumerate(octagon(a, b)):
        if mask >> i & 1:
            yield site
    for x, y in extra:
        if mirror:
            x, y = y, x
        yield x - 10 * a, y - 10 * b

    # The hypotenuse grows before reflection and all translations.
    for t in range((d - start) // 2 - a - b):
        if mirror:
            face = octagon(a + v, b + u + t)
            yield face[0]
            yield face[2]
        else:
            face = octagon(a + u + t, b + v)
            yield face[1]
            yield face[3]

    # Translate each newly emitted pair by the remaining steps.
    alpha, beta = (gamma, 0) if mirror else (0, gamma)
    for t in range(a):
        yield from octagon(a - 2 - t, beta + b + t)[6:]
    for t in range(b):
        yield from octagon(alpha + a + t, b - 2 - t)[6:]


def grow(seed, depth, a, b, reverse=False):
    """First extend the hypotenuse. Reflect if needed, then translate."""
    start, m, beta, (u, v), _ = seed
    alpha = 0
    y = seed_support(seed)
    for _ in range((start - 3) // 2, depth - a - b):
        p = octagon(u, v)
        pair = {p[1], p[3]}
        require(pair == {octagon(u, v - 1)[4], octagon(u, v - 1)[6]}, "hyp pair")
        require(not pair & y, "hyp overlap")
        y |= pair
        u += 1
    if (a + b) % 2:
        y = {(z, x) for x, z in y}
        alpha, beta = beta, alpha
        u, v = v, u
        m = reflect(m)
    axes = "x" * a + "y" * b
    for axis in axes[::-1] if reverse else axes:
        if axis == "x":
            y = {(x - 10, z) for x, z in y}
            pair = set(octagon(-1, beta)[6:])
            u += 1
        else:
            y = {(x, z - 10) for x, z in y}
            pair = set(octagon(alpha, -1)[6:])
            v += 1
        require(not pair & y, "leg overlap")
        y |= pair
        alpha += 1
        beta += 1
    return y, m, alpha, beta, (u, v)


def audit_edges(depth):
    """Check both orientations, both translations and every permitted opening."""
    for eps in (0, 1):
        source, _ = physical(depth, eps)
        hyp, _ = physical(depth + 1, eps)
        require(source <= hyp, ("hyp embedding", depth, eps))
        fresh = hyp - source
        for u in range(depth + 1):
            v = depth + 1 - u
            pair = {octagon(u, v)[i] for i in (1, 3)}
            require(pair <= fresh, ("hyp new", depth, eps, u, v))
            require(defects(pair) == (set(), {(u, v), (u + 1, v)}), ("hyp transport", depth, eps, u, v))
        target, _ = physical(depth + 1, 1 - eps)
        for axis in (0, 1):
            shifted = {(x - 10 * (1 - axis), z - 10 * axis) for x, z in source}
            require(shifted <= target, ("embedding", depth, eps, axis))
            fresh = target - shifted
            # For x shifts the consumed face is B_beta, for y it is A_alpha.
            for index in range(-1, depth + 1):
                if index % 2 != ((1 - eps) ^ axis):
                    continue
                face = (-1, index) if axis == 0 else (index, -1)
                first = (0, index) if axis == 0 else (index, 0)
                last = (-1, index + 1) if axis == 0 else (index + 1, -1)
                pair = set(octagon(*face)[6:])
                require(pair <= fresh, ("new", depth, eps, axis, index))
                require(defects(pair) == ({first, last}, set()), ("transport", depth, eps, axis, index))


def audit_patch(depth):
    d = 2 * depth + 3
    points, faces = physical(depth)
    checks = {q: set() for q in points}
    for i, row in enumerate(faces):
        for q in row:
            checks[q].add(i)

    def logical(support):
        syndrome = set()
        for site in support:
            syndrome ^= checks[site]
        return len(support) == d and not syndrome

    count = 0
    for a in range(depth):
        for b in range(depth - a):
            anchor = octagon(a, b)
            seen = set()
            for seed in SEEDS:
                if seed[0] > d - 2 * (a + b):
                    continue
                y, m, alpha, beta, sq = grow(seed, depth, a, b)
                require(y <= points and len(y) == d, ("weight", d, a, b, m))
                require(
                    0 <= alpha <= depth and -1 <= beta <= depth and alpha % 2 == 0 and beta % 2 == 1,
                    ("leg openings", alpha, beta),
                )
                require(sum(sq) == depth + 1 and min(sq) >= 0, ("open square", sq))
                require(defects(y) == ({(alpha, -1), (-1, beta)}, {sq}), ("defects", d, a, b, m))
                if a * b:
                    y2, m2, _, _, _ = grow(seed, depth, a, b, True)
                    require(
                        y2 <= points
                        and logical(y2)
                        and m2 == m
                        and sum(1 << i for i, q in enumerate(anchor) if q in y2) == m
                        and defects(y2) == ({(alpha, -1), (-1, beta)}, {sq}),
                        ("reversed", d, a, b, m),
                    )
                for yy, mm in ((y, m), (y ^ set(anchor), 255 ^ m)):
                    require(logical(yy), ("logical", d, a, b, mm))
                    stream = list(logical_sites(d, a, b, mm))
                    require(len(stream) == d and set(stream) == yy, ("stream", d, a, b, mm))
                    require(sum(1 << i for i, q in enumerate(anchor) if q in yy) == mm, ("mask", d, a, b, mm))
                    seen.add(mm)
            require(seen == expected_shapes((a + b) % 2, a + b < depth - 1), ("shapes", d, a, b))
            count += len(seen)
    print(f"d={d} blocks={depth * (depth + 1) // 2} anchors checked={count}")


if __name__ == "__main__":
    upper = int(sys.argv[1]) if len(sys.argv) > 1 else 21
    require(upper >= 9 and upper % 2 == 1, "upper distance must be odd and at least 9")
    for seed in SEEDS:
        d, m, beta, opening, _ = seed
        support = seed_support(seed)
        points, faces = physical((d - 3) // 2)
        require(
            support <= points and len(support) == d and all(len(row & support) % 2 == 0 for row in faces),
            ("seed", m),
        )
        require(defects(support) == ({(0, -1), (-1, beta)}, {opening}), ("seed defects", m))
    print("All nine seeds verified")
    for L in range(1, (upper - 3) // 2 + 1):
        audit_edges(L)
        audit_patch(L)
