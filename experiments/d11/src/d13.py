"""d = 13 (n = 97) single-block profiles, from kdp11 --code d13_code.txt --distance 13 --profiles (file d13_profiles.txt).
Compares the oriented profiles eta_13(.; b) - 8 with p0..p3 and m_13 with m_infinity = min(p1, p3)."""
import sys
import numpy as np
from twoflag.analysis.common import danger_profiles, pattern_action
d = int(sys.argv[1]) if len(sys.argv) > 1 else 13
faces = [l.split(None, 1) for l in open(f"d{d}_faces.txt")]
faces = {int(a): eval(b) for a, b in faces}
eta = {}
for l in open(f"d{d}_profiles.txt"):
    a = l.split()
    if a[4:5] == ["eta"]:
        eta[int(a[3])] = np.array(a[5:], dtype=np.int16)
e11 = np.load("eta11.npy")
p1, p3, p2 = e11[0] - 6, e11[1] - 6, e11[6] - 6
p0 = danger_profiles(5)[0].astype(np.int16)
names = {0: "p0", 1: "p1", 2: "p2", 3: "p3"}
out = {}
for row, e in sorted(eta.items()):
    f = e - (d - 5)
    which = [names[i] for i, p in enumerate((p0, p1, p2, p3)) if np.array_equal(f, p)]
    out[faces[row]] = which[0] if which else "OTHER"
    print(f"row {row} {faces[row]}: oriented profile {out[faces[row]]}; histogram {dict(zip(*map(lambda a: a.tolist(), np.unique(e, return_counts=True))))}")
m = np.min(np.array([e - (d - 5) for e in eta.values()]), axis=0)
print(f"m_{d} == min(p1, p3):", np.array_equal(m, np.minimum(p1, p3)))
t = (d - 1) // 2
pred = {k: (("p0" if (k[1] + k[2]) % 2 == 0 else "p2") if k[1] + k[2] == t - 2 else ("p1" if (k[1] + k[2]) % 2 == 0 else "p3")) for k in out}
print("prediction (boundary iff a+b = t-2; mirrored iff a+b odd) holds for all blocks:", pred == out)
