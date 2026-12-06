import itertools
from phi import T
pc = lambda x: bin(x).count("1")
cyc = [1,0,2,4,6,7,5,3]  # cyclic order around the octagon: N-right,E-up,E-down,S-right,S-left,W-down,W-up,N-left
pos = {v:i for i,v in enumerate(cyc)}
for m in range(4):
    bad3 = [E for E in range(256) if pc(E)==3 and T[m][E]==1]
    q2 = [E for E in range(256) if pc(E)==4 and T[m][E]==2]
    red = [E for E in q2 if any((E & b)==b for b in bad3)]
    print("T%d: bad triples %d, quads T=2: %d of which contain bad triple %d" % (m, len(bad3), len(q2), len(red)))
    print("  bad triples (cyclic positions):", sorted(tuple(sorted(pos[k] for k in range(8) if E>>k&1)) for E in bad3))
    print("  extra quads:", sorted(tuple(sorted(pos[k] for k in range(8) if E>>k&1)) for E in q2 if E not in red))
