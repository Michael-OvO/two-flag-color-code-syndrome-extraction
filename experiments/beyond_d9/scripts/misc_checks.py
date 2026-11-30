"""(a) which blocks of the big patch are images / touch r0, for each strip, d+2 <= 23;
   (b) validity on the mirror patch: w*(mirror D7; S) == w*(D7; rho S) on random schedules, and the
       parity-lifting inequality w*(D9; S) <= w*(mirror D7; S) + 2 on a few schedules."""
import sys, random, gzip, time
import numpy as np
from pathlib import Path
from family import get
from strips import Strip

for d in range(5, 23, 2):
    L = (d - 3) // 2
    big = get(d + 2, False)
    for side in "HTR":
        st = Strip(d, side, False); sm = st.small
        img = {frozenset(st.phi[q] for q in sm.checks[t]): p for p, t in sm.block_pos.items()}
        for pos, t in big.block_pos.items():
            a, b = pos; l = -(a + b)
            key = frozenset(big.checks[t])
            in_img = key in img
            touches = bool(set(big.checks[t]) & set(st.r0))
            if side == "H":
                assert in_img == (l <= L - 1) and (not in_img or img[key] == (a, b)) and (touches == (l == L - 1) or not in_img)
                if in_img: assert touches == (l == L - 1)
            if side == "T":
                assert in_img == (b <= -1) and (not in_img or img[key] == (a, b + 1))
                if in_img: assert touches == (b == -1 and a % 2 == 1)
            if side == "R":
                assert in_img == (a <= -1) and (not in_img or img[key] == (a + 1, b))
                if in_img: assert touches == (a == -1 and b % 2 == 0)
print("(a) for d+2 = 7..23: image blocks and r0-touching blocks are as stated: H: image = rows <= L-1, touching = row L-1; "
      "T: image = {b <= -1}, preimage (a, b+1), touching = {b = -1, a odd}; R: image = {a <= -1}, preimage (a+1, b), touching = {a = -1, b even}")

# (b)
from fiber_check import mu_table_code, keys_of
from twoflag.schedule import Schedule, all_placements
from twoflag.tables import schedule_kappa
def wstar_code(C, table, cap):
    mu = mu_table_code(C, cap + 1)
    size = mu.size
    R = np.full(size, cap, dtype=np.uint8); R[0] = 0
    idx = np.arange(size, dtype=np.int64)
    for pos, t in C.block_pos.items():
        es = np.array([C.embed(t, E) for E in range(256)], dtype=np.uint64)
        ks = keys_of(C, es)
        best = {}
        for E in range(1, 256):
            k = int(ks[E]); c = int(table[E])
            if k and c < cap and c < best.get(k, cap): best[k] = c
        new = R.copy()
        for k, c in best.items():
            np.minimum(new, np.minimum(R[idx ^ k].astype(np.int16) + c, cap).astype(np.uint8), out=new)
        R = new
    return int((R.astype(np.int16) + mu[idx ^ (1 << C.r)].astype(np.int16)).min())
random.seed(4)
root = Path(sys.argv[1])
rows = gzip.decompress((root / "certify/results/d7_valid.txt.gz").read_bytes()).decode().split()
V7 = list(zip(rows[0::2], rows[1::2]))
rows = gzip.decompress((root / "certify/results/d5_valid.txt.gz").read_bytes()).decode().split()
V5 = list(zip(rows[0::2], rows[1::2]))
pl = all_placements()
rho = (1, 0, 3, 2, 5, 4, 7, 6)
samples = random.sample(V7, 12) + random.sample(V5, 12) + [(random.choice(pl), "".join(map(str, random.sample(range(8), 8)))) for _ in range(24)]
C7, C7m = get(7, False), get(7, True)
ok = True; nm = 0
for P, pi in samples:
    pit = tuple(int(c) for c in pi)
    k = schedule_kappa(Schedule(pit, P), 13).astype(np.int16)
    krho = schedule_kappa(Schedule(tuple(rho[x] for x in pit), P), 13).astype(np.int16)
    a = wstar_code(C7m, k, 7); b = wstar_code(C7, krho, 7); c = wstar_code(C7, k, 7)
    ok &= (a == b); nm += (a != c)
print(f"(b) w*(mirror D7; S) == w*(D7; rho S) (capped at 7) on {len(samples)} schedules: {ok}; w*(mirror D7; S) != w*(D7; S) for {nm} of them")
C9 = get(9, False)
t0 = time.time()
for P, pi in random.sample(V7, 3) + samples[-3:]:
    pit = tuple(int(c) for c in pi)
    k = schedule_kappa(Schedule(pit, P), 13).astype(np.int16)
    a = wstar_code(C7m, k, 9); b = wstar_code(C9, k, 9); c = wstar_code(C7, k, 9)
    print(f"    {P} {pi}: w*(mirror D7) = {a}, w*(D7) = {c}, w*(D9) = {b} (values capped at 9);  w*(D9) <= w*(mirror D7) + 2: {b <= a + 2}   [{time.time()-t0:.0f}s]", flush=True)
