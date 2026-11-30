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

from common import LOGICAL_KEY, Code, Report, canonical_placements, column_keys, load_valid, rng, subset_xor_levels

SEED = 19
SAMPLES = ((5, 2, 300), (7, 3, 12))         # (d, t, sampled valid schedules)


def has_coarse_collision(code: Code, keys, t: int) -> bool:
    """Are there column sets A, B of at most t columns whose keys differ exactly by
    both flags of one block and the logical bit, A raising only the first flag?"""
    levels = subset_xor_levels([key for key in keys if key], t)
    reachable = np.unique(np.concatenate(levels))               # keys of all sets of at most t columns
    first_flag_bit = 1 + code.r + len(code.w4)                  # key bit of the first flag of the first block
    for block in range(len(code.w8)):
        flag1 = np.uint64(1 << (first_flag_bit + 2 * block))
        flag2 = np.uint64(1 << (first_flag_bit + 2 * block + 1))
        only_flag1 = reachable[((reachable & flag1) != 0) & ((reachable & flag2) == 0)]
        if np.isin(only_flag1 ^ (flag1 | flag2 | np.uint64(LOGICAL_KEY)), reachable).any():
            return True
    return False


def main() -> int:
    report = Report("coarse_flags")
    gen = rng(SEED)
    placements = canonical_placements()
    for d, t, n_sampled in SAMPLES:
        valid = load_valid(d)
        if not valid:
            report.check(f"D{d} valid list available", False, "twoflag/results missing")
            continue
        code = Code(d)
        n_colliding = 0
        example = None
        for i in gen.choice(len(valid), n_sampled, replace=False):
            placement_id, pi = valid[int(i)]
            seq = placements[placement_id]
            if has_coarse_collision(code, column_keys(code, pi, seq), t):
                n_colliding += 1
                if example is None:
                    example = (seq, "".join(map(str, pi)))
        report.note(f"D{d}_sampled_valid", n_sampled)
        report.note(f"D{d}_with_coarse_collision", n_colliding)
        report.note(f"D{d}_example", example)
        report.check(f"D{d}: some valid schedule defeats every coarse-flag decoder", n_colliding > 0,
                     f"{n_colliding}/{n_sampled} sampled valid schedules have a coarse collision (t={t}); "
                     f"example {example}")
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
