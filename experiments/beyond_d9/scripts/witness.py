"""An explicit minimum bad set for a schedule of V7 \\ V9 at D9, in repo qubit numbering, with its strip anatomy."""
import gzip, sys, itertools
import numpy as np
from pathlib import Path
from family import get
from softdp import soft_min
from decode import eta
from strips import Strip
from check_family_iso import iso
from twoflag.codes import SUPPORTS, get_code
from twoflag.schedule import Schedule, block_events
from twoflag.columns import gadget_location_columns
from twoflag.tables import schedule_kappa

root = Path(sys.argv[1])
def load(d):
    rows = gzip.decompress((root / f"certify/results/d{d}_valid.txt.gz").read_bytes()).decode().split()
    return list(zip(rows[0::2], rows[1::2]))
V7, V9 = load(7), set(load(9))
gap = [s for s in V7 if s not in V9]
T = np.load("T.npy").astype(np.int64)
P, pi = gap[0]
S = Schedule(tuple(int(c) for c in pi), P)
kap = schedule_kappa(S, 13).astype(np.int64)
viol = [E for E in range(256) if kap[E] < max(T[1][E], T[3][E])]
print("schedule", P, pi, "violated patterns (local index sets):", [[i for i in range(8) if E >> i & 1] for E in viol],
      "kappa:", [int(kap[E]) for E in viol], "required:", [int(max(T[1][E], T[3][E])) for E in viol])
E = viol[0]
C9 = get(9); g, fm = iso(9)                 # g: family qubit -> repo qubit
for pos in [(0, -1), (-1, 0)]:
    t = C9.block_pos[pos]
    e = C9.embed(t, E)
    val, ys = soft_min(C9, [e], [], K=1, return_argmin=True)
    y = ys[0]
    x = y ^ e
    row = fm[t]
    print(f"block {pos} = repo row {row} {SUPPORTS[9][1][row]}: eta_9 = {int(val[0])}; hook qubits {sorted(g[q] for q in range(C9.n) if e >> q & 1)}; "
          f"data errors x = {sorted(g[q] for q in range(C9.n) if x >> q & 1)}; logical y = {sorted(g[q] for q in range(C9.n) if y >> q & 1)}")
    code = get_code(9)
    ym = sum(1 << g[q] for q in range(C9.n) if y >> q & 1)
    assert code.syndrome(ym) == 0 and bin(ym).count("1") % 2 == 1
    # strip anatomy w.r.t. D7 in D9 (H strip)
    st = Strip(7, "H", False)
    yA = y & st.maskA; yN = y & ~st.maskA
    print("    part on old qubits (D7):", sorted(g[q] for q in range(C9.n) if yA >> q & 1), " part on the new strip:", sorted(g[q] for q in range(C9.n) if yN >> q & 1),
          " r0 (old hypotenuse row) =", sorted(g[q] for q in st.r0))
# the gadget faults realising E with kappa(E) = 3
cols = gadget_location_columns(block_events(S.pi, P))
best = None
for r in range(1, 5):
    for Yc in itertools.combinations(range(len(cols)), r):
        dm = 0; fmk = 0
        for k in Yc: dm ^= cols[k][0]; fmk ^= cols[k][1]
        cost = r + bin(fmk).count("1")
        if dm == E and (best is None or cost < best[0]): best = (cost, Yc, fmk)
print("gadget realisation of E: location columns", best[1], "residual flag mask", best[2], "cost", best[0], " (events:", block_events(S.pi, P), ")")
# same pattern at D7 on the same block
C7 = get(7)
for pos in [(0, -1), (-1, 0), (0, 0)]:
    print(f"D7 block {pos}: eta_7(E) = {int(eta(C7, [C7.embed(C7.block_pos[pos], E)])[0])} -> kappa + eta = {int(kap[E]) + int(eta(C7, [C7.embed(C7.block_pos[pos], E)])[0])} (>= 7)")
for pos in sorted(C9.block_pos):
    v = int(eta(C9, [C9.embed(C9.block_pos[pos], E)])[0])
    print(f"D9 block {pos}: eta_9(E) = {v} -> kappa + eta = {int(kap[E]) + v}")
