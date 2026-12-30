"""Gate-by-gate symplectic reference for the optional Lean projection audit.

A Pauli is encoded by bit 0 for X and bit 1 for Z. For CNOTs bits 0 and 1
belong to the syndrome ancilla and bits 2 and 3 to the other wire. Each
record stores its row, sector, ancilla and two flag preparations, three
readout flips, then one entry per gate. Only the observable components
contribute to the projected weight.
"""

from random import Random

from twoflag.family import build


def fixtures(L, src, want, rng):
    p = build(2 * L + 3)
    print("L", L, file=src)
    for x, y in p.xy:
        print(
            "P",
            (x % 10 - x) // 10,
            (y % 10 - y) // 10,
            [(5, 2), (2, 5), (8, 5), (5, 8)].index((x % 10, y % 10)),
            file=src,
        )
    # Negative labels are private flags. The large row is Examples.allD.
    ev = {}
    loc = [(q, None, 3) for q in range(p.n)]
    for j, (f, row) in enumerate(p.faces.items()):
        if f[0] == "sq":
            ij = (f[2], f[1] - f[2])
        elif f[0] == "top":
            ij = (f[1], -1)
        elif f[0] == "right":
            ij = (-1, f[1])
        else:
            ij = f[1:]
        print("F", *ij, int(f[0] == "sq"), file=src)
        for i in range(2):
            key = (j, i)
            ev[key] = [
                row[u] if u >= 0 else u
                for u in (
                    (-1, -2, 0, 6, 7, -1, 2, 3, 1, 4, -2, 5)
                    if len(row) == 8
                    else (0, -1, 1, 2, -1, 3)
                )
            ]
            for m in range(2, 3 + len(row) // 4):
                loc.extend(((key, m, 3), (key, m + 3, 1)))
            for k, _ in enumerate(ev[key]):
                loc.append((key, 8 + k, 15))
    wires = list(ev)
    base = [
        (key, k)
        for key in sorted(wires, key=lambda t: -t[1])
        for k in range(len(ev[key]))
    ]
    reverse = [
        (key, k)
        for key in sorted(wires, key=lambda t: t[1])
        for k in range(len(ev[key]))
    ]

    # Alternate both subround orders and a matched interleaving with
    # even crossing parity on each row.
    def chooser(s):
        if s % 3 == 0:
            return base
        if s % 3 == 1:
            return reverse
        mixed = []
        for j in rng.sample(range(len(p.faces)), len(p.faces)):
            xfirst = rng.randrange(1 << len(p.faces[list(p.faces)[j]]))
            xfirst ^= xfirst.bit_count() % 2
            for k, q in enumerate(ev[j, 0]):
                first = (
                    1 if q < 0 else (xfirst >> p.faces[list(p.faces)[j]].index(q)) & 1
                )
                mixed.extend([((j, first), k), ((j, 1 - first), k)])
        return mixed

    def one(faults, t):
        data = [0] * p.n
        nvalid = 0
        desc = {}
        anc = {}
        flag = {}
        # Compute the projected location count before propagating the full frame.
        for (key, u, _), err in faults:
            if u is None:
                data[key] = err
                nvalid += 1
                continue
            j, x = key
            if key not in desc:
                desc[key] = [j, x] + [0] * (6 + len(ev[key]))
            desc[key][u] = err
            if u < 5:
                nvalid += bool(err & (1 if x else 2))
            elif u < 8:
                nvalid += u > 5
            elif ev[key][u - 8] < 0:
                nvalid += bool(err & (5 if x else 10))
            else:
                nvalid += bool(err & (13 if x else 14))

        def pack():
            return [sum(1 << j for j, c in enumerate(data) if c & b) for b in (1, 2)]

        print(*pack(), *(",".join(map(str, x)) for x in desc.values()), file=src)
        for key in wires:
            bits = desc.get(key, [0] * 8)
            anc[key] = bits[2]
            flag[key] = bits[3:5]
        # CNOT copies X forward and Z backward, then the chosen fault acts.
        for key, k in chooser(t):
            q = ev[key][k]
            a = anc[key]
            b = data[q] if q >= 0 else flag[key][-q - 1]
            if key[1]:
                a ^= b & 2
                b ^= a & 1
            else:
                b ^= a & 2
                a ^= b & 1
            fault = desc[key][k + 8] if key in desc else 0
            anc[key] = a ^ (fault & 3)
            if q >= 0:
                data[q] = b ^ (fault >> 2)
            else:
                flag[key][-q - 1] = b ^ (fault >> 2)
        fg = [0, 0]
        for key in wires:
            j, x = key
            for s, v in enumerate(flag[key]):
                outcome = (v >> (1 - x) & 1) ^ desc.get(key, [0] * 8)[6 + s]
                fg[1 - x] += outcome << (2 * j + s)
        print(*pack(), *fg, nvalid, file=want)

    n = 0
    for entry in loc:
        for e in range(1, entry[-1] + 1):
            one([(entry, e)], n)
            n += 1
    for t in range(240):
        samples = rng.sample(loc, rng.randrange(2, min(42, len(loc))))
        one([(entry, rng.randint(1, entry[-1])) for entry in samples], t)
    print("L", L, "single", n, "multi", 240)


if __name__ == "__main__":
    rng = Random(21)
    with open("frame_inputs.txt", "w") as src, open("frame_reference.txt", "w") as want:
        for L in (0, 1, 2):
            fixtures(L, src, want, rng)
