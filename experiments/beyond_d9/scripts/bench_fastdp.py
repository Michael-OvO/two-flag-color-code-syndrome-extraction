import numpy as np, time
from family import get
from fastdp import Plan
from decode import eta
import random
random.seed(5)
for d in (9, 11):
    C = get(d); P = Plan(C)
    es = [random.getrandbits(C.n) for _ in range(512)]
    Eb = np.array([[(e >> q) & 1 for q in range(C.n)] for e in es], dtype=np.uint8)
    t0 = time.time(); a = P.eta(Eb); t1 = time.time(); b = eta(C, es); t2 = time.time()
    assert np.array_equal(a.astype(np.int64), b.astype(np.int64))
    print(f"d={d}: max state size {P.maxsize}; fastdp {512/(t1-t0):.0f} decodes/s, reference {512/(t2-t1):.0f} decodes/s; agree")
