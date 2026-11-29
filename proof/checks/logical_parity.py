"""Lemma (logical parity): for x in ker H, x is in the row space of H iff |x|
is even; hence a zero-syndrome X error is a nontrivial logical iff its
weight is odd, and the all-ones vector is a logical representative.

Exhaustive over ker H for D3 and D5 (2^4 and 2^9 vectors), and over a
basis-plus-random sample for D7 and D9; the dimension count
dim ker H = rank H + 1 is checked for all four codes."""
from common import Code, Report, gf2_in_span, gf2_nullspace, gf2_rank, rng, span_array


def main() -> int:
    rep = Report("logical_parity")
    g = rng(1)
    for d in (3, 5, 7, 9):
        c = Code(d)
        ker = gf2_nullspace(c.masks, c.n)
        rank = gf2_rank(c.masks)
        rep.check(f"D{d} dim ker H = rank H + 1", len(ker) == rank + 1, f"dim ker={len(ker)} rank={rank}")
        ones = (1 << c.n) - 1
        rep.check(f"D{d} all-ones in ker H, odd, not in row space",
                  c.syndrome(ones) == 0 and c.n % 2 == 1 and not gf2_in_span(c.masks, ones))
        rep.check(f"D{d} rows even weight", all(m.bit_count() % 2 == 0 for m in c.masks))
        if len(ker) <= 12:
            vecs = [int(v) for v in span_array(ker)]
        else:
            vecs = list(ker)
            for _ in range(3000):
                coeff = g.integers(0, 2, len(ker))
                v = 0
                for b, k in zip(coeff, ker):
                    if b:
                        v ^= k
                vecs.append(v)
        bad = 0
        for v in vecs:
            assert c.syndrome(v) == 0
            in_rows = gf2_in_span(c.masks, v)
            if in_rows != (v.bit_count() % 2 == 0):
                bad += 1
        rep.check(f"D{d} x in ker H: x in rowspace <=> |x| even", bad == 0,
                  f"{len(vecs)} kernel vectors tested, {bad} counterexamples")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
