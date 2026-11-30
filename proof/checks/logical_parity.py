"""Lemma (logical parity): for x in ker H, x is in the row space of H iff |x|
is even; hence a zero-syndrome X error is a nontrivial logical iff its
weight is odd, and the all-ones vector is a logical representative.

Exhaustive over ker H for D3 and D5 (2^4 and 2^9 vectors), and over a
basis-plus-random sample for D7 and D9; the dimension count
dim ker H = rank H + 1 is checked for all four codes."""
from common import Code, Report, gf2_in_span, gf2_nullspace, gf2_rank, rng, span_array

SEED = 1
MAX_EXHAUSTIVE_DIMENSION = 12       # ker H is enumerated completely up to this dimension
N_RANDOM_VECTORS = 3000


def kernel_vectors(kernel_basis, gen) -> list[int]:
    """All of ker H if it is small; otherwise the basis and random combinations of it."""
    if len(kernel_basis) <= MAX_EXHAUSTIVE_DIMENSION:
        return [int(v) for v in span_array(kernel_basis)]
    vectors = list(kernel_basis)
    for _ in range(N_RANDOM_VECTORS):
        vector = 0
        for coefficient, basis_vector in zip(gen.integers(0, 2, len(kernel_basis)), kernel_basis):
            if coefficient:
                vector ^= basis_vector
        vectors.append(vector)
    return vectors


def main() -> int:
    report = Report("logical_parity")
    gen = rng(SEED)
    for d in (3, 5, 7, 9):
        code = Code(d)
        kernel_basis = gf2_nullspace(code.masks, code.n)
        rank = gf2_rank(code.masks)
        report.check(f"D{d} dim ker H = rank H + 1", len(kernel_basis) == rank + 1,
                     f"dim ker={len(kernel_basis)} rank={rank}")
        all_ones = (1 << code.n) - 1
        report.check(f"D{d} all-ones in ker H, odd, not in row space",
                     code.syndrome(all_ones) == 0 and code.n % 2 == 1 and not gf2_in_span(code.masks, all_ones))
        report.check(f"D{d} rows even weight", all(mask.bit_count() % 2 == 0 for mask in code.masks))
        vectors = kernel_vectors(kernel_basis, gen)
        counterexamples = 0
        for vector in vectors:
            assert code.syndrome(vector) == 0
            counterexamples += gf2_in_span(code.masks, vector) != (vector.bit_count() % 2 == 0)
        report.check(f"D{d} x in ker H: x in rowspace <=> |x| even", counterexamples == 0,
                     f"{len(vectors)} kernel vectors tested, {counterexamples} counterexamples")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
