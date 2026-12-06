import sys, numpy as np
from phi import *
dbig = int(sys.argv[1]); bm = False
B = get(dbig, bm); Y = logicals(B)
if len(sys.argv) > 2:
    wmax = int(sys.argv[2]); Y = Y[np.bitwise_count(Y) <= wmax]
print("logicals", len(Y))
PB = phi(B, tables(B, bm), Y)
print("Phi_big min", PB.min(), "hist", dict(zip(*np.unique(PB, return_counts=True))))
ok_any = np.zeros(len(Y), bool); res = {}
for side in "HTR":
    st = Strip(dbig - 2, side, bm)
    sm = st.small is get(dbig - 2, True)
    y = Rmap(st, Y)
    PS = phi(st.small, tables(st.small, sm), y)
    diff = PB - PS
    res[side] = diff
    print(side, "small mirror", sm, "Phi_small min", PS.min(), "diff hist", dict(zip(*np.unique(diff, return_counts=True))))
    ok_any |= diff >= 2
print("LL (some strip with diff>=2):", ok_any.all(), "failures", int((~ok_any).sum()))
np.save(f"ll_{dbig}.npy", np.array([res[s] for s in "HTR"]))
