"""Independent combinatorial count and generation of every valid schedule.

Use the standard library only. No toll tables, 8! loop, DP or input lists.
With --verify, the lists are expanded and compared to the stored certificates.
See MOTIFS.md for the reduction.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement, permutations, product
from pathlib import Path

U = 255
TRIPLES = tuple(x for x in range(256) if x.bit_count() == 3)
FULL = (1 << len(TRIPLES)) - 1
# A four-set or its complement spoils each of the eight contained triples.
SPOILS = [0] * 1024
for y in range(256):
    if y.bit_count() == 4:
        SPOILS[y] = sum(1 << i for i, b in enumerate(TRIPLES) if b & y in (0, b))


def placements():
    """Canonical flags labelled in order of first use."""
    for gap in combinations_with_replacement(range(9), 4):
        for label in ("1122", "1212", "1221"):
            if all(gap[label.index(f)] < gap[label.rindex(f)] for f in "12"):
                p = ["D"] * 12
                for j, c in enumerate(label):
                    p[gap[j]+j] = c
                yield "".join(p)


def safe(p):
    # Identity order. Include data errors and both kinds of flag readout errors.
    data = iter(1 << i for i in range(8))
    cols = [next(data) if c == "D" else 128 << int(c) for c in p]
    for i in range(10, -1, -1):
        cols[i] ^= cols[i+1]
    # The first suffix is the complete octagon, which just complements a mask.
    faults = cols[1:] + [1 << i for i in range(10)]
    failed = 0
    for i, a in enumerate(faults):
        failed |= SPOILS[a]
        for j in range(i):
            ab = a ^ faults[j]
            failed |= SPOILS[ab]
            for k in range(j):
                failed |= SPOILS[ab ^ faults[k]]
        if failed == FULL:
            break
    return tuple(b for i, b in enumerate(TRIPLES) if not (failed >> i & 1))


def layouts(vertices):
    """Return the edge count and ordered presentations for d=7 and d>=9."""
    seven, nine = [], []
    edges = 0
    for a, b in combinations(vertices, 2):
        q = a & b
        if q.bit_count() != 2:
            continue
        edges += 1
        free = U ^ (a | b)
        for i, j in combinations(bits(free), 2):
            p = 1 << i | 1 << j
            s = free ^ p
            for r, t in ((a ^ q, b ^ q), (b ^ q, a ^ q)):
                if p | r in vertices:
                    item = (s, p, q, r, t)
                    seven.append(item)
                    if p | t in vertices:
                        nine.append(item)
    return edges, seven, nine


def bits(mask):
    return [i for i in range(8) if (mask >> i) & 1]


def expand(groups):
    """Map time-slot sets to data labels, allowing every within-set bijection."""
    pi = bytearray(8)
    positions = [bits(mask) for mask, _ in groups]
    for label_sets in product(*(permutations(labels) for _, labels in groups)):
        for slots, labels in zip(positions, label_sets, strict=True):
            for i, v in zip(slots, labels, strict=True):
                pi[i] = v
        yield bytes(pi)


def orders(d, items):
    if d == 5:
        for b in items:
            yield from expand([(b, b"357"), (b ^ U, b"01246")])
    else:
        for s, p, q, r, t in items:
            yield from expand([(s, b"01"), (p, b"24"), (q, b"35"), (r, b"6"), (t, b"7")])


def run(verify):
    counts = Counter()
    digests = {d: hashlib.sha256() for d in (5, 7, 9)}
    frequencies = defaultdict(list)
    names = sorted(placements())
    if len(set(names)) != len(names):
        raise AssertionError("duplicate placement")
    for pid, name in enumerate(names):
        triples = safe(name)
        edges, seven, nine = layouts(triples)
        if len(nine) % 4:
            raise AssertionError("expected exchange symmetry")
        record = (len(triples), edges, len(seven), len(nine)//4)
        frequencies[record].append(pid)
        counts.update({"placements": 1, "vertices": len(triples), "edges": edges,
                       "seven": len(seven), "nine": len(nine)//4})
        if verify:
            for d, items in [(5, triples), (7, seven), (9, nine)]:
                for pi in sorted(orders(d, items)):
                    digests[d].update(name.encode() + b" " + pi + b"\n")
    for record, pids in sorted(frequencies.items()):
        print("vertices,edges,seven,nine", record, "placements", len(pids), "example", pids[0])
    valid = {5: 720*counts["vertices"], 7: 8*counts["seven"], 9: 32*counts["nine"]}
    print(json.dumps({"totals": counts, "local_bulk": 96*counts["edges"], "valid": valid}))
    if verify:
        root = Path(__file__).resolve().parents[2] / "certify/results"
        cert = json.loads((root / "certificate_summary.json").read_text())["distances"]
        for d, h in digests.items():
            row = cert[str(d)]
            data = gzip.decompress((root / f"d{d}_valid.txt.gz").read_bytes())
            if (not row["certified"] or len(data.splitlines()) != valid[d] or
                    h.hexdigest() != row["valid_list_sha256"] or hashlib.sha256(data).digest() != h.digest()):
                raise AssertionError((d, h.hexdigest()))
            print("matched", d, h.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    run(parser.parse_args().verify)
