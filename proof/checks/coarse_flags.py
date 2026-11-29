"""Remark (the decoder must see the flag pattern, not only "flagged").

For distance-preserving (valid) schedules we search for two fault sets A, B
with |A|, |B| <= t (t = 2 at D5, t = 3 at D7) that have the same syndrome
and the same weight-4 flags, whose flag patterns on one weight-8 gadget are
(1,0) and (0,1), and whose data errors differ by a nontrivial logical.  A
decoder that only sees whether each gadget flagged receives identical input
for A and B and must fail on one of them; the pattern-aware criterion is not
violated because A + B carries the pattern (1,1).  The script reports how
many sampled valid schedules admit such a pair (an existence statement)."""
import numpy as np

from common import Code, Report, canonical_placements, column_keys, load_valid, rng, subset_xor_levels


def has_coarse_collision(code, keys, t):
    levels = subset_xor_levels([k for k in keys if k], t)
    U = np.unique(np.concatenate(levels))
    base = 1 + code.r + len(code.w4)          # key bit of flag 0 of block 0
    for b in range(len(code.w8)):
        f1 = np.uint64(1 << (base + 2 * b))
        f2 = np.uint64(1 << (base + 2 * b + 1))
        T = f1 | f2 | np.uint64(1)
        A = U[((U & f1) != 0) & ((U & f2) == 0)]
        if np.isin(A ^ T, U).any():
            return True
    return False


def main() -> int:
    rep = Report("coarse_flags")
    g = rng(19)
    P = canonical_placements()
    for d, t, k in ((5, 2, 300), (7, 3, 12)):
        valid = load_valid(d)
        if not valid:
            rep.check(f"D{d} valid list available", False, "twoflag/results missing")
            continue
        code = Code(d)
        idx = g.choice(len(valid), k, replace=False)
        hits = 0
        example = None
        for i in idx:
            pid, pi = valid[int(i)]
            if has_coarse_collision(code, column_keys(code, pi, P[pid]), t):
                hits += 1
                if example is None:
                    example = (P[pid], "".join(map(str, pi)))
        rep.note(f"D{d}_sampled_valid", int(k))
        rep.note(f"D{d}_with_coarse_collision", hits)
        rep.note(f"D{d}_example", example)
        rep.check(f"D{d}: some valid schedule defeats every coarse-flag decoder", hits > 0,
                  f"{hits}/{k} sampled valid schedules have a coarse collision (t={t}); example {example}")
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
