"""Theorem T8 (boundary-kernel structure of kappa).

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

from common import IDENTITY, Report, base_kappa, canonical_placements, events, gf2_rank, kappa_direct, rng, suffix_columns, time_index


def boundary_bits(c):
    """Number of transitions in a 0/1 array (last axis), with a leading 0."""
    prev = np.concatenate([np.zeros(c.shape[:-1] + (1,), dtype=c.dtype), c[..., :-1]], axis=-1)
    return (c != prev).sum(axis=-1)


def kernel_formula(seq):
    dpos = [i for i, ch in enumerate(seq) if ch == "D"]
    fpos = [i for i, ch in enumerate(seq) if ch == "1"] + [i for i, ch in enumerate(seq) if ch == "2"]
    T = np.arange(256)
    z = np.arange(16)
    c = np.zeros((256, 16, len(seq)), dtype=np.int8)
    for g, p in enumerate(dpos):
        c[:, :, p] = ((T >> g) & 1)[:, None]
    for j, p in enumerate(fpos):
        c[:, :, p] = ((z >> j) & 1)[None, :]
    cost = boundary_bits(c) + (c[:, :, fpos[0]] != c[:, :, fpos[1]]) + (c[:, :, fpos[2]] != c[:, :, fpos[3]])
    return cost.min(axis=1)


def main() -> int:
    rep = Report("boundary_kernel")
    g = rng(73)
    T = np.arange(256)
    bits = ((T[:, None] >> np.arange(8)[None, :]) & 1).astype(np.int8)
    q_id = boundary_bits(bits)
    ok = np.array_equal(kappa_direct(IDENTITY, "D" * 8), q_id)
    for _ in range(20):
        pi = tuple(int(x) for x in g.permutation(8))
        ok &= np.array_equal(kappa_direct(pi, "D" * 8), q_id[time_index(pi)])
    rep.check("bare gadget: kappa = q_pi = |boundary(pi^-1 E)|", ok, "pi = id and 20 random pi")
    P = canonical_placements()
    bad_rank = bad_pref = 0
    for s in P:
        cols = suffix_columns(events(IDENTITY, s))
        rank = gf2_rank([dm for dm, _ in cols])
        bad_rank += rank != 8
        ev = events(IDENTITY, s)
        for Y in g.integers(0, 1 << 12, 8):
            Y = int(Y)
            dm = fm = 0
            for k in range(12):
                if Y >> k & 1:
                    dm ^= cols[k][0]
                    fm ^= cols[k][1]
            cbits = [bin(Y & ((2 << i) - 1)).count("1") & 1 for i in range(12)]
            dm2 = fm2 = 0
            for i, (kind, x) in enumerate(ev):
                if cbits[i]:
                    if kind == "d":
                        dm2 ^= 1 << x
                    else:
                        fm2 ^= 1 << x
            Yb = sum(1 << i for i in range(12) if cbits[i] != (cbits[i - 1] if i else 0))
            bad_pref += (dm, fm) != (dm2, fm2) or Yb != Y
    rep.check("data map has rank 8, kernel dimension 4 (all 954 placements)", bad_rank == 0)
    rep.check("sum_Y sigma = sum_i c_i e_i with c = prefix parity of Y, Y = boundary(c)", bad_pref == 0,
              f"{8 * len(P)} random Y, {bad_pref} failures")
    bad_k = bad_tau = 0
    tau_max = {}
    for s in P:
        B = base_kappa(s)
        bad_k += not np.array_equal(kernel_formula(s), B)
        tau = B - q_id
        bad_tau += bool(np.any(tau < 0))
        tm = int(tau.max())
        tau_max[tm] = tau_max.get(tm, 0) + 1
    rep.check("kernel formula (min over 16 flag assignments) == kappa, all 954 placements", bad_k == 0, f"{bad_k} failures")
    rep.check("tau_S = kappa_S - q_pi >= 0, all 954 placements", bad_tau == 0)
    rep.note("distribution of max_E tau_S over the 954 placements", dict(sorted(tau_max.items())))
    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
