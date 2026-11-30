"""Independent numpy implementation of the data-coset oracle mu_d(v) = min{|S| : key(S) = v}, capped at d.

Leader table: sorted keys of ALL data subsets of size <= 5 with their minimum size.  mu(v) for larger
values: breadth-first branching on the lowest unsatisfied check (every solution contains a qubit of
it); after t levels the frontier contains v + key(q_1..q_t) for some q_i in S, for every solution S
with |S| >= t, so min_t (t + table[frontier_t]) = mu(v) whenever mu(v) <= 10.
key = syndrome << 1 | parity (same convention as the repo)."""
import numpy as np


class PyOracle:
    def __init__(self, n, rows, d):
        self.n, self.rows, self.d, self.r = n, [tuple(s) for s in rows], d, len(rows)
        qk = np.ones(n, dtype=np.uint64)
        for i, s in enumerate(rows):
            for q in s:
                qk[q] ^= np.uint64(1 << (1 + i))
        self.qkey = qk
        keys, last = [np.zeros(1, dtype=np.uint64)], [np.full(1, -1, dtype=np.int64)]
        for k in range(1, 6):
            ks, ls = [], []
            for q in range(n):
                m = last[-1] < q
                ks.append(keys[-1][m] ^ qk[q]); ls.append(np.full(int(m.sum()), q, dtype=np.int64))
            keys.append(np.concatenate(ks)); last.append(np.concatenate(ls))
        allk = np.concatenate(keys)
        allw = np.concatenate([np.full(len(k), i, dtype=np.uint8) for i, k in enumerate(keys)])
        order = np.lexsort((allw, allk))
        allk, allw = allk[order], allw[order]
        first = np.ones(len(allk), dtype=bool); first[1:] = allk[1:] != allk[:-1]
        self.keys, self.w = allk[first], allw[first]
        self.rowq = np.zeros((self.r, 8), dtype=np.uint64)
        for i, s in enumerate(rows):
            self.rowq[i] = [qk[q] for q in (list(s) * 2)[:8]]

    def lookup(self, x):
        idx = np.minimum(np.searchsorted(self.keys, x), len(self.keys) - 1)
        return np.where(self.keys[idx] == x, self.w[idx], 255)

    def mu(self, v):
        """min(mu(v), d); exact (requires d <= 11)."""
        best = self.d
        fr = np.array([v], dtype=np.uint64)
        for t in range(6):
            if t >= best or len(fr) == 0:
                break
            m = int(self.lookup(fr).min())
            if m != 255:
                best = min(best, t + m)
            if t == 5:
                break
            syn = fr >> np.uint64(1)
            nz = fr[syn != 0]
            if len(nz) == 0:
                break
            s = nz >> np.uint64(1)
            low = np.log2((s & (~s + np.uint64(1))).astype(np.float64)).astype(np.int64)
            fr = np.unique((nz[:, None] ^ self.rowq[low]).ravel())
        return best

    def block_keys(self, row):
        s = self.rows[row]
        out = np.zeros(1 << len(s), dtype=np.uint64)
        for E in range(1, 1 << len(s)):
            low = (E & -E).bit_length() - 1
            out[E] = out[E & (E - 1)] ^ self.qkey[s[low]]
        return out

    def eta(self, row):
        """eta_d(E; row) = min(mu(key_row(E) + lambda), d) for all 256 local patterns E."""
        bk = self.block_keys(row)
        return np.array([self.mu(int(k) ^ 1) for k in bk], dtype=np.int16)
