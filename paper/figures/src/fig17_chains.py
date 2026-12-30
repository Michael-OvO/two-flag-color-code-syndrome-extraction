"""F17: the chains of octagons in the proof that the critical patterns decide validity.

The patch of distance 11 with, for every weight-4 check on the two short sides (except the squares), the chain of
octagons that the proof assigns to it: from an octagon (a, b) in an even row to (a, b + 1) and from one in an odd row to
(a + 1, b), until the diagonal side is reached.  Octagon (a, b) has its centre at (-a, -b).

Data: check supports of ``twoflag/codes.py`` through ``lattice.patch``.  Self-checks: there are (d - 1)/2 chains;
they start at different faces, are disjoint, end on the diagonal side, and consecutive faces share two qubits.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

import lattice
import pubstyle as ps

NAME = "fig17_chains"
D = 11
COLOURS = (ps.VERMILLION, ps.BLUE, ps.GREEN, ps.PURPLE, ps.ORANGE)


def chains(p: lattice.Patch) -> list[list[int]]:
    """The checks of every chain, from its side face to its diagonal face."""
    L = (p.d - 3) // 2
    at = {(-round(x), -round(y)): c for c, (x, y) in enumerate(p.centres) if p.kinds[c] != "square"}
    out = []
    for side in sorted((f for f in at if -1 in f), key=lambda f: f[1] - f[0]):
        faces = [side]
        while sum(faces[-1]) < L:
            a, b = faces[-1]
            faces.append((a, b + 1) if (a + b) % 2 == 0 else (a + 1, b))
        out.append([at[f] for f in faces])
    assert len(out) == L + 1 == (p.d - 1) // 2
    used = [c for chain in out for c in chain]
    assert len(set(used)) == len(used)
    for chain in out:
        assert p.kinds[chain[0]] == p.kinds[chain[-1]] == "half" and all(p.kinds[c] == "octagon" for c in chain[1:-1])
        assert all(len(set(p.code.checks[x]) & set(p.code.checks[y])) == 2 for x, y in zip(chain, chain[1:]))
    return out


def main() -> dict:
    ps.apply()
    p = lattice.patch(D)
    found = chains(p)
    xs, ys = zip(*p.xy)
    pad = 0.12
    width, height = max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad
    shown = 0.74 * ps.COL
    fig = plt.figure(figsize=(ps.COL, shown * height / width))
    ax = fig.add_axes((0.5 - 0.5 * shown / ps.COL, 0, shown / ps.COL, 1))
    ax.set_xlim(min(xs) - pad, max(xs) + pad)
    ax.set_ylim(min(ys) - pad, max(ys) + pad)
    ax.set_aspect("equal")
    ax.axis("off")
    first, last = {chain[0] for chain in found}, {chain[-1] for chain in found}
    fill = lambda c: "#FFE3A8" if c in first else "#DCEBF7" if c in last else "#F3F3F3" if p.kinds[c] == "octagon" else "white"
    for check, cycle in enumerate(p.cycles):
        ax.add_patch(Polygon([p.xy[q] for q in cycle], closed=True, joinstyle="round", ec="#8A8A8A", lw=0.5, zorder=1, fc=fill(check)))
    mean = lambda qubits: tuple(sum(p.xy[q][i] for q in qubits) / len(qubits) for i in (0, 1))
    middle = {c: mean(p.cycles[c]) for chain in found for c in chain}
    for colour, chain in zip(COLOURS, found):
        # the line ends just behind the edge that the last two faces share
        edge, before = mean(sorted(set(p.code.checks[chain[-2]]) & set(p.code.checks[chain[-1]]))), middle[chain[-2]]
        length = ((edge[0] - before[0]) ** 2 + (edge[1] - before[1]) ** 2) ** 0.5
        middle[chain[-1]] = tuple(e + 0.17 * (e - b) / length for e, b in zip(edge, before))
        ax.plot(*zip(*(middle[c] for c in chain)), color=colour, lw=2.0, solid_capstyle="round", solid_joinstyle="round", zorder=4)
        ax.add_patch(Circle(middle[chain[0]], 0.075, fc=colour, ec="none", zorder=5))
        for x, y in zip(chain, chain[1:]):
            for q in set(p.code.checks[x]) & set(p.code.checks[y]):
                ax.add_patch(Circle(p.xy[q], 0.062, fc=colour, ec=ps.BLACK, lw=0.4, zorder=6))
    for x, y in p.xy:
        ax.add_patch(Circle((x, y), 0.04, fc="white", ec="#8A8A8A", lw=0.4, zorder=3))
    ps.save(fig, NAME)
    numbers = {"figure": NAME, "distance": D, "chains": found, "sources": ["twoflag/codes.py", "twoflag/analysis/geometry.py"]}
    ps.write_numbers(NAME, numbers)
    return numbers


if __name__ == "__main__":
    main()
