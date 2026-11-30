"""Theorem T8 (boundary-kernel formula) and Corollary (toll decomposition).

Write T = pi^{-1} E for the time pattern of a local pattern E.
(a) bare gadget: kappa_bare(E) = q_pi(E) := |boundary(T)| = #{g : T_g != T_(g-1)},
    T_(-1) = 0 (all 256 patterns, several pi);
(b) suffix basis: the map Y -> sum_(k in Y) sigma_k equals c -> sum_i c_i e_i
    composed with the prefix-parity bijection Y -> c, c_i = |Y cap [0,i]| mod 2,
    and Y = boundary(c); the data map D_S: F_2^12 -> F_2^8 has rank 8 and
    kernel dimension 4 (all 954 placements);
(c) kernel formula: kappa_S(E) = min over z in F_2^4 (values of c on the four
    flag positions) of |boundary(c(T, z))| + [z_1 != z_2] + [z_3 != z_4]
    (all 954 placements, all 256 patterns);
(d) kappa_S = q_pi + tau_S with tau_S >= 0 (all 954 placements); the
    distribution of max_E tau_S is reported."""
import numpy as np

from common import (IDENTITY, Report, base_kappa, canonical_placements, events, gf2_rank, kappa_direct, rng,
                    suffix_columns, time_index)

SEED = 73
BARE = "D" * 8
N_RANDOM_ORDERS = 20
N_SUBSETS_PER_PLACEMENT = 8
N_EVENTS = 12


def boundary_size(c: np.ndarray) -> np.ndarray:
    """|boundary(c)| along the last axis: the number of positions i with c_i != c_(i-1), c_(-1) = 0."""
    previous = np.concatenate([np.zeros(c.shape[:-1] + (1,), dtype=c.dtype), c[..., :-1]], axis=-1)
    return (c != previous).sum(axis=-1)


def kernel_formula(seq: str) -> np.ndarray:
    """The right-hand side of (c) for every time pattern T (pi = id)."""
    data_positions = [i for i, ch in enumerate(seq) if ch == "D"]
    flag_positions = [i for i, ch in enumerate(seq) if ch == "1"] + [i for i, ch in enumerate(seq) if ch == "2"]
    T = np.arange(256)
    z = np.arange(16)
    c = np.zeros((256, 16, len(seq)), dtype=np.int8)            # c[T, z, position]
    for g, position in enumerate(data_positions):
        c[:, :, position] = ((T >> g) & 1)[:, None]
    for j, position in enumerate(flag_positions):
        c[:, :, position] = ((z >> j) & 1)[None, :]
    flag1_raised = c[:, :, flag_positions[0]] != c[:, :, flag_positions[1]]
    flag2_raised = c[:, :, flag_positions[2]] != c[:, :, flag_positions[3]]
    return (boundary_size(c) + flag1_raised + flag2_raised).min(axis=1)


def prefix_parity_identity_holds(gadget_events, columns, subset: int) -> bool:
    """(b) for one set Y of locations (a bit mask): sum_(k in Y) sigma_k = sum_i c_i e_i and Y = boundary(c)."""
    data = flags = 0
    for k in range(N_EVENTS):
        if subset >> k & 1:
            data ^= columns[k][0]
            flags ^= columns[k][1]
    c = [(subset & ((2 << i) - 1)).bit_count() & 1 for i in range(N_EVENTS)]      # c_i = |Y cap [0, i]| mod 2
    data_from_c = flags_from_c = 0
    for c_i, (kind, target) in zip(c, gadget_events):
        if c_i and kind == "d":
            data_from_c ^= 1 << target
        elif c_i:
            flags_from_c ^= 1 << target
    boundary = sum(1 << i for i in range(N_EVENTS) if c[i] != (c[i - 1] if i else 0))
    return (data, flags) == (data_from_c, flags_from_c) and boundary == subset


def main() -> int:
    report = Report("boundary_kernel")
    gen = rng(SEED)
    T = np.arange(256)
    time_bits = ((T[:, None] >> np.arange(8)[None, :]) & 1).astype(np.int8)
    q_identity = boundary_size(time_bits)                       # q_id(T) = |boundary(T)|
    ok = np.array_equal(kappa_direct(IDENTITY, BARE), q_identity)
    for _ in range(N_RANDOM_ORDERS):
        pi = tuple(int(x) for x in gen.permutation(8))
        ok &= np.array_equal(kappa_direct(pi, BARE), q_identity[time_index(pi)])
    report.check("bare gadget: kappa = q_pi = |boundary(pi^-1 E)|", ok, f"pi = id and {N_RANDOM_ORDERS} random pi")

    placements = canonical_placements()
    wrong_rank = prefix_failures = 0
    for seq in placements:
        gadget_events = events(IDENTITY, seq)
        columns = suffix_columns(gadget_events)
        wrong_rank += gf2_rank([data for data, _ in columns]) != 8
        for subset in gen.integers(0, 1 << N_EVENTS, N_SUBSETS_PER_PLACEMENT):
            prefix_failures += not prefix_parity_identity_holds(gadget_events, columns, int(subset))
    report.check("data map has rank 8, kernel dimension 4 (all 954 placements)", wrong_rank == 0)
    report.check("sum_Y sigma = sum_i c_i e_i with c = prefix parity of Y, Y = boundary(c)", prefix_failures == 0,
                 f"{N_SUBSETS_PER_PLACEMENT * len(placements)} random Y, {prefix_failures} failures")

    formula_failures = negative_tau = 0
    max_tau_distribution = {}
    for seq in placements:
        base = base_kappa(seq)
        formula_failures += not np.array_equal(kernel_formula(seq), base)
        tau = base - q_identity
        negative_tau += bool(np.any(tau < 0))
        max_tau = int(tau.max())
        max_tau_distribution[max_tau] = max_tau_distribution.get(max_tau, 0) + 1
    report.check("kernel formula (min over 16 flag assignments) == kappa, all 954 placements", formula_failures == 0,
                 f"{formula_failures} failures")
    report.check("tau_S = kappa_S - q_pi >= 0, all 954 placements", negative_tau == 0)
    report.note("distribution of max_E tau_S over the 954 placements", dict(sorted(max_tau_distribution.items())))
    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
