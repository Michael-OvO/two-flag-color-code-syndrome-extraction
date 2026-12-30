"""Check direct spin recovery on the whole binary kernel of each test patch.

Run with Python 3.10 or later. A Python integer packs one bit per basis
vector of the kernel. Every recovery step is linear over the binary field.
The tests therefore apply to every combination of those basis vectors.
"""

import sys

OFF = ((5, 2), (2, 5), (5, -2), (-2, 5), (2, -5), (-5, 2), (-2, -5), (-5, -2))
# UV, UW, WZ, VZ in this order.
SQ = ((5, 2), (2, 5), (5, 8), (8, 5))


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def xor(values):
    result = 0
    for value in values:
        result ^= value
    return result


def octagon(a, b, i):
    x, y = OFF[i]
    return x - 10 * a, y - 10 * b


def geometry(depth):
    squares = {}
    octagons = {}
    for a in range(depth + 1):
        for b in range(depth + 1 - a):
            squares[a, b] = tuple((u - 10 * a, v - 10 * b) for u, v in SQ)
            n = 4 if a + b == depth else 8
            octagons[a, b] = tuple(octagon(a, b, i) for i in range(n))
    for s in range(depth + 1):
        if s % 2:
            octagons[s, -1] = tuple(octagon(s, -1, i) for i in (2, 4, 6, 7))
        else:
            octagons[-1, s] = tuple(octagon(-1, s, i) for i in (3, 5, 6, 7))
    return squares, octagons


def kernel_columns(faces):
    """Independent elimination on binary check rows followed by back substitution."""
    points = sorted({q for face in faces for q in face})
    ids = {q: i for i, q in enumerate(points)}
    pivots = {}
    for face in faces:
        word = xor(1 << ids[q] for q in face)
        while word:
            top = word.bit_length() - 1
            if top not in pivots:
                pivots[top] = word
                break
            word ^= pivots[top]
    columns = []
    dimension = 0
    for i in range(len(points)):
        if i not in pivots:
            columns.append(1 << dimension)
            dimension += 1
        else:
            rest = pivots[i] ^ (1 << i)
            value = 0
            while rest:
                j = rest.bit_length() - 1
                value ^= columns[j]
                rest ^= 1 << j
            columns.append(value)
    y = dict(zip(points, columns))
    require(all(xor(y[q] for q in face) == 0 for face in faces), "kernel")
    return y, dimension


def recover(depth, squares, y):
    """Return octagon phases and square phases. Works for bits or packed bits."""
    x = {(-1, -1): 0}
    for s in range(depth + 1):
        x[-1, s] = 0
        for a in range(s + 1):
            b = s - a
            q0, q1, _, _ = squares[a, b]
            x[a, b - 1] = x[a - 1, b] ^ y[q0] ^ y[q1]
        # For even s the virtual leg is A_s, so normalize the whole row there.
        if s % 2 == 0:
            adjustment = x[s, -1]
            for i in range(s + 2):
                x[i - 1, s - i] ^= adjustment
    for a in range(depth + 1):
        b = depth - a
        _, q1, q2, _ = squares[a, b]
        x[a, b] = x[a - 1, b - 1] ^ y[q1] ^ y[q2]
    delta = {(a, b): y[q0] ^ x[a, b] ^ x[a - 1, b] for (a, b), (q0, _, _, _) in squares.items()}
    return x, delta


def verify(depth):
    distance = 2 * depth + 3
    squares, octagons = geometry(depth)
    faces = list(squares.values()) + list(octagons.values())
    y, dimension = kernel_columns(faces)
    require(len(y) == 2 * len(faces) + 1 == 2 * dimension - 1, ("rank", distance))
    require(len(y) == (distance**2 + 2 * distance - 1) // 2, ("count", distance))
    parity = xor(y.values())
    require(parity != 0, ("odd vector", distance))
    x, delta = recover(depth, squares, y)
    require(octagons.keys() <= x.keys(), ("missing octagon", distance))
    require(all(x[f] == 0 for f in x.keys() - octagons.keys()), ("virtual phase", distance))

    # Perform the actual row additions, independently of the recovery equations.
    residual = y.copy()
    for rows, phases in ((squares, delta), (octagons, x)):
        for f, face in rows.items():
            for q in face:
                residual[q] ^= phases[f]
    require(all(xor(residual[q] for q in face) == 0 for face in faces), ("residual kernel", distance))
    t = {}
    for (a, b), face in squares.items():
        z0, z1, z2, z3 = (residual[q] for q in face)
        require(z0 == z1 == 0 and z2 == z3, ("pair", distance, a, b))
        t[a, b] = z2
        if a + b == depth:
            require(z2 == 0, ("eliminated row", distance, a, b))
    for s in range(depth):
        require(t[s, 0] == 0 if s % 2 else t[0, s] == 0, ("real leg", distance, s))
        for a in range(s):
            require(t[a, s - a] == t[a + 1, s - a - 1], ("row", distance, s, a))
    require(not any(t.values()), ("squares", distance))

    outside = [(octagon(a, depth - a, 2), octagon(a, depth - a, 3)) for a in range(depth + 1)]
    end = octagon(depth, -1, 7) if depth % 2 else octagon(-1, depth, 6)
    square_sites = {q for face in squares.values() for q in face}
    outer_sites = {q for pair in outside for q in pair} | {end}
    require(len(outer_sites) == distance and outer_sites == y.keys() - square_sites, ("partition", distance))
    for a, (u, v) in enumerate(outside):
        require(residual[u] == residual[v], ("hypotenuse", distance, a))
        if a < depth:
            require(residual[v] == residual[outside[a + 1][0]], ("last row", distance, a))
    endpoint = outside[-1][1] if depth % 2 else outside[0][0]
    require(residual[endpoint] == residual[end] == parity, ("endpoint", distance))
    require(all(residual[q] == (parity if q in outer_sites else 0) for q in y), ("recovery", distance))
    print(f"d={distance} qubits={len(y)} rank={len(faces)} kernel_dim={dimension} all basis columns match")


if __name__ == "__main__":
    upper = int(sys.argv[1]) if len(sys.argv) > 1 else 51
    require(upper >= 5 and upper % 2, "expected odd upper distance >= 5")
    for L in range((upper - 3) // 2 + 1):
        verify(L)
