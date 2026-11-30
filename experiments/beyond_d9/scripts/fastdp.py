"""Faster batched frontier DP (uint8 costs, precomputed plan): eta(e) = min_{y in L} wt(y + e)."""
import numpy as np

class Plan:
    def __init__(self, C):
        n = C.n
        self.n = n
        first = [min(c) for c in C.checks]; last = [max(c) for c in C.checks]
        open_list = []
        self.steps = []
        size = 2
        for q in range(n):
            nopen = 0
            for t in range(C.r):
                if first[t] == q:
                    open_list.append(t); nopen += 1
            size <<= nopen
            mask = 1
            for t in C.qfaces[q]:
                mask |= 1 << (1 + open_list.index(t))
            idx = (np.arange(size) ^ mask).astype(np.int32)
            closes = []
            for t in range(C.r):
                if last[t] == q:
                    pos = 1 + open_list.index(t)
                    closes.append(pos)
                    open_list.remove(t)
                    size >>= 1
            self.steps.append((nopen, idx, closes))
        self.maxsize = max(len(s[1]) for s in self.steps)

    def eta(self, Ebits):
        """Ebits: (B, n) uint8 array of the patterns e.  Returns eta for each row (uint8)."""
        B = Ebits.shape[0]
        INF = np.uint8(120)
        arr = np.full((B, 2), INF, dtype=np.uint8)
        arr[:, 0] = 0
        for q, (nopen, idx, closes) in enumerate(self.steps):
            for _ in range(nopen):
                arr = np.concatenate([arr, np.full_like(arr, INF)], axis=1)
            e = Ebits[:, q:q + 1]
            a0 = arr + e                    # y_q = 0 costs e_q
            a1 = arr[:, idx] + (1 - e)      # y_q = 1 costs 1 - e_q
            arr = np.minimum(np.minimum(a0, a1), INF)
            for pos in closes:
                size = arr.shape[1]
                arr = arr.reshape(B, size >> (pos + 1), 2, 1 << pos)[:, :, 0, :].reshape(B, size >> 1)
        return arr[:, 1].copy()
