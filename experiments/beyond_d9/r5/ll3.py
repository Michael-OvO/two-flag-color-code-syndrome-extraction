import numpy as np
from collections import Counter
from phi import *
B = get(9, False); Y = logicals(B); Y = Y[np.bitwise_count(Y) <= 17]
D = np.load("ll_9.npy"); bad = (D < 2).all(0); idx = np.flatnonzero(bad)
PB = phi(B, tables(B, False), Y[idx])
print(Counter((int(np.bitwise_count(Y[i])), int(p), tuple(int(x) for x in D[:, i])) for i, p in zip(idx, PB)))
