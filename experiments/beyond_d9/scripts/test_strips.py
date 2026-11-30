import sys, random
from family import get
from strips import Strip
from twoflag.codes import gf2_nullspace
random.seed(7)
def logicals_sample(C, k):
    ker = gf2_nullspace(list(C.masks), C.n)
    out = []
    while len(out) < k:
        y = 0
        for v in ker:
            if random.getrandbits(1): y ^= v
        if y.bit_count() % 2: out.append(y)
    return out
for d in (3, 5, 7, 9, 11):
    for side in "HTR":
        for bm in (False, True):
            st = Strip(d, side, bm)
            Bg = st.big
            kinds = sorted(Bg.kinds[t] + str(len(Bg.checks[t])) + ":" + str(sum(1 for q in Bg.checks[t] if q in set(st.A))) for t in st.straddle)
            print(f"d={d}->{d+2} side={side} bigmirror={bm}: |A|={len(st.A)} new={len(st.new)} |r0|={len(st.r0)} path={st.path_ok} "
                  f"cut small faces={len(st.cut_small)} straddling={len(st.straddle)} {kinds}")
            # restriction: uniqueness + inequality on random logicals of the big code
            worst = None
            for yp in logicals_sample(Bg, 60 if d <= 7 else 25):
                sols = st.restrict(yp)
                assert len(sols) == 1, (d, side, len(sols))
                y = sols[0]
                gap = yp.bit_count() - y.bit_count() - 2 * st.v(y)
                worst = gap if worst is None else min(worst, gap)
            print("     restriction unique on all samples; min over samples of wt(y') - wt(Ry') - 2 v(Ry') =", worst)
