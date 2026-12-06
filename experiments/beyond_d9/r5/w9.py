import numpy as np, time
from phi import *
t=time.time(); B = get(9); Y = logicals(B); w = np.bitwise_count(Y)
print(dict(zip(*np.unique(w, return_counts=True))), time.time()-t)
np.save("Y9_le17.npy", Y[w <= 17])
t=time.time(); P = phi(B, tables(B, False), Y[w<=9]); print(P.min(), P.max(), time.time()-t)
