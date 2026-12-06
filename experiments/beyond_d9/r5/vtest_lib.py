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
