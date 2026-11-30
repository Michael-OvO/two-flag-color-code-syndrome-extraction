import numpy as np, random
from family import get
from decode import eta, block_profile, eta_batch
from twoflag.analysis.common import danger_profiles
from twoflag.codes import get_code
# 1. against the repo danger profiles (M_d table) for d = 5, 7, 9, block by block (same block order by iso)
order = {5: [(0, 0)], 7: [(0, 0), (0, -1), (-1, 0)], 9: [(0, 0), (0, -1), (-1, 0), (0, -2), (-1, -1), (-2, 0)]}
for d in (5, 7, 9):
    C = get(d)
    ref = danger_profiles(d)
    for k, pos in enumerate(order[d]):
        prof = block_profile(C, C.block_pos[pos])
        assert np.array_equal(prof, ref[k]), (d, pos)
    print(f"d={d}: frontier-DP profiles == repo danger_profiles for all {len(order[d])} blocks x 256 patterns")
# 2. argmin sanity: returned y is an odd kernel vector with the right cost, random e, d = 5..11
random.seed(1)
for d in (5, 7, 9, 11):
    C = get(d)
    es = [random.getrandbits(C.n) for _ in range(40)]
    E = np.array([[(e >> q) & 1 for q in range(C.n)] for e in es])
    val, ys = eta_batch(C, E, 1 - E, return_argmin=True)
    for e, v, y in zip(es, val, ys):
        assert C.syndrome(y) == 0 and y.bit_count() % 2 == 1 and (y ^ e).bit_count() == v
    # distance
    v0 = eta(C, [0])[0]
    assert v0 == d
    print(f"d={d}: argmin check ok on 40 random patterns; eta(0) = {v0} = d")
for d in (13, 15):
    C = get(d); print(f"d={d}: eta(0) = {eta(C,[0])[0]}")
# 3. brute force for d = 5: all 2^9 kernel vectors
C = get(5)
from twoflag.codes import gf2_nullspace
ker = gf2_nullspace(list(C.masks), C.n)
span = [0]
for v in ker: span += [x ^ v for x in span]
odd = [y for y in span if y.bit_count() % 2]
es = [random.getrandbits(17) for _ in range(300)]
vals = eta(C, es)
for e, v in zip(es, vals):
    assert v == min((y ^ e).bit_count() for y in odd)
print("d=5: DP == brute force over all 256 odd kernel vectors on 300 random patterns")
