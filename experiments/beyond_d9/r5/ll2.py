import numpy as np
from phi import *
B = get(7); Y = logicals(B); PB = phi(B, tables(B, False), Y)
D = np.load("ll_7.npy"); bad = (D < 2).all(0)
from collections import Counter
print(Counter((int(np.bitwise_count(y)), int(p), tuple(int(x) for x in D[:, i])) for i, (y, p) in enumerate(zip(Y, PB)) if bad[i]))
# slack-aware: need only Phi_big >= d; with induction hypothesis Phi_small >= d-2, failures matter only if Phi_big - Phi_small < 2 for all strips
for i in np.flatnonzero(bad)[:3]:
    y = int(Y[i]); print(sorted(B.xy[q] for q in range(B.n) if y >> q & 1))
