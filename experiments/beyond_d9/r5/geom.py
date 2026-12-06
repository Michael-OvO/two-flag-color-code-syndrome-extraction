"""Print explicit coordinates of the ladder for strips H,T,R into D_{d+2}."""
import sys
from family import get
from strips import Strip
from strip_exhaustive import ladder
for d in (int(a) for a in sys.argv[1:]):
  for side in "HTR":
    st = Strip(d, side, False); B = st.big
    U, G, col, end_us = ladder(st)
    print(f"--- d={d} side {side}  L'={(d-1)//2}")
    for t in st.straddle:
        print("  straddle", B.kinds[t], B.centers[t], "G", sorted(B.xy[q] for q in B.checks[t] if q in set(st.A)), "U", sorted(B.xy[q] for q in B.checks[t] if q not in set(st.A)))
    print("  cols(u,w)", sorted((B.xy[u], B.xy[w]) for u, w in col.items()))
    print("  r0", [B.xy[q] for q in st.r0])
    print("  grown", [(B.kinds[st.face_of[t]], B.centers[st.face_of[t]], st.small.kinds[t]) for t in st.cut_small])
    print("  new", [(B.kinds[t], B.centers[t]) for t in st.extra if t not in st.straddle])
