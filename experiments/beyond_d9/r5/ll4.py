import numpy as np
from collections import Counter
from phi import *
from vtest_lib import vs
B = get(9, False); Y = logicals(B); Y = Y[np.bitwise_count(Y) <= 17]
D = np.load("ll_9.npy"); bad = (D < 2).all(0); idx = np.flatnonzero(bad)
Yb = Y[idx]; PB = phi(B, tables(B, False), Yb)
Vb = vs(B, False, Yb)
cnt = Counter()
for side in "HTR":
    st = Strip(7, side, False); sm = st.small is get(7, True)
    y = Rmap(st, Yb); PS = phi(st.small, tables(st.small, sm), y); w = np.bitwise_count(y)
    V = vs(st.small, sm, y)
    # which side label of the small patch is the strip side: compute v via st.v on big numbering
    vv = np.array([st.v(st.to_big(int(t))) for t in y])
    print(side, Counter(zip(PB.tolist(), w.tolist(), PS.tolist(), vv.tolist())).most_common(12))
print("ends of y' on (H,T,R):", Counter(zip(PB.tolist(), Vb["H"].tolist(), Vb["T"].tolist(), Vb["R"].tolist())).most_common(10))
i = 0; y = int(Yb[i]); print("example y' =", sorted(B.xy[q] for q in range(B.n) if y >> q & 1))
