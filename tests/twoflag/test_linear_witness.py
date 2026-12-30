"""Cross-check the streamed constructions with the repository's independent models.

Run from the repository root with
python -m pytest tests/twoflag/test_linear_witness.py
"""
from __future__ import annotations

import itertools
import operator
import random
import unittest
from functools import reduce

from twoflag import linear_witness as lw
from twoflag.codes import ColorCode, get_code
from twoflag.columns import build_columns
from twoflag.family import ROW_ORDER, build
from twoflag.schedule import Schedule, all_placements
from twoflag.sparse_check import verify
from twoflag.tables import KAPPA_UNCAPPED, schedule_kappa_direct


def shapes(kind):
    masks = set()
    for k in ((6, 7) if kind & 1 else (6,)):
        for group in itertools.combinations((0, 1, 2, 4, k), 4):
            m = sum(1 << (i ^ (kind >> 1)) for i in group)
            masks.update((m, 255 ^ m))
    return masks


SHAPES = [shapes(i) for i in range(4)]
T = [[max(2 * (y & e).bit_count() - e.bit_count() for y in group)
      for e in range(256)] for group in SHAPES]
EXAMPLES = [
    ("12D12DDDDDDD", "01234567", 0),
    ("12DD1DDDDD2D", "03152476", 5),
    ("1D2DDD1DDD2D", "20673415", 7),
    ("12DDD1DDDD2D", "06723145", None),
]


def reference_code(d):
    if d in ROW_ORDER:
        return get_code(d)
    m = build(d)
    return ColorCode(d, m.n, tuple(m.faces.values()))


class TestWitness(unittest.TestCase):
    def replay(self, w, placement, order):
        """Use the original fault columns with arbitrary-precision detector bits."""
        labels = list(w.labels())
        verify(w, placement, order, labels)
        self.assertEqual(len(set(labels)), len(labels))
        self.assertEqual(len(labels), w.weight)
        self.assertLess(w.weight, w.d)
        schedule = Schedule(tuple(map(int, order)), placement)
        columns = build_columns(reference_code(w.d), schedule)
        lookup = {label: i for i, label in enumerate(columns.labels)}
        chosen = [lookup[token] for token in labels]
        actual = tuple(reduce(operator.xor, (col[i] for i in chosen), 0)
                       for col in (columns.syndrome, columns.flags, columns.parity))
        self.assertEqual(actual, (0, 0, 1))

    def test_shapes_and_tolls(self):
        for j, profile in enumerate(lw._PROFILES):
            self.assertEqual({e for e, (t, _) in enumerate(profile) if t == 4}, SHAPES[j])
            for e, (t, y) in enumerate(profile):
                self.assertIn(y, SHAPES[j])
                self.assertEqual(t, T[j][e])
                self.assertEqual(t, 2 * (y & e).bit_count() - e.bit_count())

    def test_geometry(self):
        rng = random.Random(159)
        for d in [*range(5, 32, 2), 51, 101]:
            m = build(d)
            for q, (x, y) in enumerate(m.xy):
                self.assertEqual(lw._qid((d - 1) // 2, x, y), q)
            syndrome = [0] * m.n
            rows = ROW_ORDER.get(d, tuple(m.faces))
            blocks = []
            for i, face in enumerate(rows):
                for q in m.faces[face]:
                    syndrome[q] |= 1 << i
                if face[0] == "oct":
                    a, b = face[1:]
                    self.assertEqual(lw._row(d, a, b), i)
                    blocks.append((a, b))
            if d > 31:
                blocks = blocks[:5] + blocks[-5:] + rng.sample(blocks, 40)
            for a, b in blocks:
                anchor = m.faces["oct", a, b]
                kind = ((a + b) % 2) * 2 + int(2 * (a + b) < d - 5)
                for y in SHAPES[kind]:
                    pts = list(lw.completion(d, a, b, y))
                    self.assertTrue(all(0 <= q < m.n for q in pts))
                    self.assertEqual(len(pts), d)
                    self.assertEqual(len(set(pts)), d)
                    self.assertEqual(sum(1 << j for j, q in enumerate(anchor) if q in pts), y)
                    self.assertEqual(reduce(operator.xor, (syndrome[q] for q in pts), 0), 0)
                    e = rng.randrange(256)
                    data = list(lw.completion(d, a, b, y, e))
                    self.assertEqual(set(data), set(pts) ^ {q for j, q in enumerate(anchor) if e >> j & 1})
                    self.assertEqual(len(data), d - 4 + (y ^ e).bit_count())

    def test_schedule_thresholds(self):
        rng = random.Random(427131)
        schedule_rows = [(p, "".join(rng.sample("01234567", 8))) for p in all_placements()]
        schedule_rows += [(p, pi) for p, pi, _ in EXAMPLES]
        seen = set()
        for index, (p, pi) in enumerate(schedule_rows):
            schedule = Schedule(tuple(map(int, pi)), p)
            # Independently enumerates all 4096 subsets, including location 0.
            k = list(map(int, schedule_kappa_direct(schedule, KAPPA_UNCAPPED)))
            gaps = [max(t - cost for t, cost in zip(ts, k)) for ts in T]
            for d, kinds in ((5, [0]), (7, [1, 2]), (9, [1, 3]), (11, [1, 3])):
                w = lw.find_witness(d, p, pi)
                gap = max(gaps[j] for j in kinds)
                self.assertEqual(d - w.weight if w else 0, gap)
                if w is not None:
                    self.assertEqual(len(w.locations) + w.flag_mask.bit_count(), k[w.pattern])
                    if index % 31 == 0 or index >= 954 or w.flag_mask not in seen:
                        self.replay(w, p, pi)
                        seen.add(w.flag_mask)
        self.assertTrue(any(seen))

    def test_compact_set_and_all_anchors(self):
        switches = [q for group in lw._COMPACT for q in group]
        self.assertEqual(len(set(switches)), 21)
        self.assertEqual(sum(map(len, lw._CANDIDATES)), 40)
        for placement, pi, _ in EXAMPLES:
            for d in (5, 7, 9, 13):
                for face in build(d).faces:
                    if face[0] != "oct":
                        continue
                    best = lw.find_witness(d, placement, pi, block=face[1:])
                    quick = lw.find_witness(d, placement, pi, block=face[1:], compact=True)
                    self.assertEqual(best is None, quick is None)
                    if quick is not None:
                        self.assertIn(quick.locations, switches)
                        self.assertLessEqual(best.weight, quick.weight)
                        self.replay(quick, placement, pi)

    def test_every_small_anchor(self):
        p, pi, _ = EXAMPLES[0]
        for d in [5, 7, 9, 11, 15]:
            for face in build(d).faces:
                if face[0] == "oct":
                    w = lw.find_witness(d, p, pi, block=face[1:])
                    self.assertIsNotNone(w)
                    self.assertEqual((w.a, w.b), face[1:])
                    self.replay(w, p, pi)

    def test_regressions(self):
        for p, pi, max_d in EXAMPLES:
            for d in (5, 7, 9, 11, 13, 21, 1000001, 10**20 + 1):
                w = lw.find_witness(d, p, pi)
                self.assertEqual(w is None, max_d is None or d <= max_d)
                if w and d <= 21:
                    self.replay(w, p, pi)
                if w and d > 21:
                    self.assertEqual(len(list(itertools.islice(w.labels(), 256))), 256)
                    self.assertLess(w.weight, d)
                    self.assertGreaterEqual(w.weight, d - 3)

    def test_sparse_large_replay(self):
        # Visit every individual fault on three different long rays. The
        # independent replay recomputes local CNOT effects and physical checks.
        for a, b, p, pi in [
            (13171, 17189, "12D12DDDDDDD", "01234567"),
            (24138, 25137, "1D2DDD1DDD2D", "20673415"),
            (20001, 29997, "12D12DDDDDDD", "01234567"),
        ]:
            w = lw.find_witness(100001, p, pi, block=(a, b))
            self.assertIsNotNone(w)
            self.assertLessEqual(verify(w, p, pi), 12)

    def test_reject_mutations(self):
        p, pi = "12DD1DDDDD2D", "03152476"
        w = lw.find_witness(7, p, pi)
        labels = list(w.labels())
        for corrupted in [labels[:-1], labels[:-1] + labels[-2:-1],
                          ["g4.1"] + labels[1:], ["g4.7", "f4.0"] + labels[2:]]:
            with self.assertRaises(ValueError):
                verify(w, p, pi, corrupted)

    def test_errors(self):
        for args in [(4, "12D12DDDDDDD", "01234567"), (9, "2D1D2D1DDDDD", "01234567"),
                     (7, "12D12DDDDDDD", "10212121"), (7, "1122DDDDDDDD", "01234567")]:
            with self.assertRaises(ValueError):
                lw.find_witness(*args)
        for args in [(5, 0, 0, 0x69), (7, 1, 1, 0x17), (9, 0, 0, 4), (9, 1, 0, 1 << 8)]:
            with self.assertRaises(ValueError):
                list(lw.completion(*args))


if __name__ == "__main__":
    unittest.main()
