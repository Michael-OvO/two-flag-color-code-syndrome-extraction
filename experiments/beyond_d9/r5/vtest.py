import sys, numpy as np
from phi import *
def vs(C, mirror, Y):
    out = {}
    for side in "HTR":
        bm = mirror if side == "H" else (not mirror)
        st = Strip(C.d, side, bm); assert st.small is C
        inv = {b: a for a, b in enumerate(st.phi)}
        v = np.zeros(len(Y), dtype=np.int16)
        for t in st.straddle:
            m = sum(1 << inv[q] for q in st.big.checks[t] if q in inv)
            v += (np.bitwise_count(Y & np.uint64(m)) & 1).astype(np.int16)
        out[side] = v
    return out
for d in (5, 7):
    C = get(d, False); Y = logicals(C); P = phi(C, tables(C, False), Y); w = np.bitwise_count(Y).astype(np.int16)
    V = vs(C, False, Y)
    tot = V["H"] + V["T"] + V["R"]
    print(d, "min Phi - d - 2(v_s-1):", {s: int((P - d - 2 * (V[s] - 1)).min()) for s in "HTR"}, "min Phi-d-2(sum v-3):", int((P - d - 2 * (tot - 3)).min()),
          "wt: ", {s: int((w - d - 2 * (V[s] - 1)).min()) for s in "HTR"}, int((w - d - 2 * (tot - 3)).min()))
