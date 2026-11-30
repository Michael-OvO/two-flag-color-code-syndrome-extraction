"""An explicit pair of block patterns on D7 whose bad sets do not lift through the hypotenuse with +2."""
import numpy as np
from family import get
from strips import Strip
from fiber_check import mu_table_code, keys_of
from strip_exhaustive import all_odd_kernel
from check_family_iso import iso
C7 = get(7, False); st = Strip(7, "H", False); C9 = st.big
mu7 = mu_table_code(C7, 10); mu9 = mu_table_code(C9, 12)
g7, fm7 = iso(7)
T = np.load("T.npy").astype(np.int64)
pa, pb = (0, 0), (-1, 0)
ea = np.array([C7.embed(C7.block_pos[pa], E) for E in range(256)], dtype=np.uint64)
eb = np.array([C7.embed(C7.block_pos[pb], E) for E in range(256)], dtype=np.uint64)
e = (ea[:, None] ^ eb[None, :])
k7 = keys_of(C7, e.ravel()).reshape(256, 256)
e9 = np.zeros_like(e)
for q in range(C7.n):
    e9 |= ((e >> np.uint64(q)) & np.uint64(1)) << np.uint64(st.phi[q])
k9 = keys_of(C9, e9.ravel()).reshape(256, 256)
eta7 = mu7[k7 ^ (1 << C7.r)].astype(int); eta9 = mu9[k9 ^ (1 << C9.r)].astype(int)
bad = np.argwhere(eta9 - eta7 == 4)
print("number of pairs with defect 4:", len(bad))
Y = all_odd_kernel(C7)
grp = [np.uint64(sum(1 << q for q in C9.checks[t] if q in set(st.A))) for t in st.straddle]
inv = {b: a for a, b in enumerate(st.phi)}
grp7 = [np.uint64(sum(1 << inv[q] for q in range(C9.n) if int(m) >> q & 1)) for m in grp]
for (Ea, Eb) in bad[:3]:
    ee = e[Ea, Eb]
    w = np.bitwise_count(Y ^ ee)
    opt = Y[w == w.min()]
    v = sum((np.bitwise_count(opt & m) & 1).astype(int) for m in grp7)
    sa, sb = int(T[1][Ea]), int(T[2][Eb])
    print(f"E on {pa} = {[i for i in range(8) if Ea >> i & 1]}, E on {pb} = {[i for i in range(8) if Eb >> i & 1]}: eta_7 = {eta7[Ea, Eb]}, eta_9 = {eta9[Ea, Eb]}; "
          f"{len(opt)} optimal logicals at D7, their numbers of hypotenuse ends v_H: {sorted(set(v.tolist()))}; "
          f"single-block savings {sa} + {sb} = {sa + sb} >= joint savings {7 - eta7[Ea, Eb]} (so no schedule passing the single-block conditions has a bad set here: cost >= {sa + sb + eta7[Ea, Eb]})")
    y = int(opt[0])
    print("    one optimal logical (repo qubits):", sorted(g7[q] for q in range(C7.n) if y >> q & 1), " hook qubits:", sorted(g7[q] for q in range(C7.n) if int(ee) >> q & 1))
