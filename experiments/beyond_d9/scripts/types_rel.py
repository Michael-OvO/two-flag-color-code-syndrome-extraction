import pickle, numpy as np, itertools
P = pickle.load(open("profiles_15.pkl", "rb"))
T = P["types"]
E = np.arange(256)
def act(sigma):  # index array a with a[E] = sigma E (bit i -> bit sigma[i])
    out = np.zeros(256, dtype=np.int64)
    for i, s in enumerate(sigma):
        out |= ((E >> i) & 1) << s
    return out
rho = (1, 0, 3, 2, 5, 4, 7, 6)  # reflection (x,y)->(y,x) on local indices
print("T0 <= T1 pointwise:", bool((T[0] <= T[1]).all()), " #strict:", int((T[0] < T[1]).sum()))
print("T2 <= T3 pointwise:", bool((T[2] <= T[3]).all()), " #strict:", int((T[2] < T[3]).sum()))
print("T2 == T0 o rho:", bool(np.array_equal(T[2][act(rho)], T[0])), "  T3 == T1 o rho:", bool(np.array_equal(T[3][act(rho)], T[1])))
for a in range(4):
    for b in range(a + 1, 4):
        print(f"T{a} vs T{b}: #(Ta<Tb)={int((T[a]<T[b]).sum())} #(Ta>Tb)={int((T[a]>T[b]).sum())}")
# all sigma in S_8 with T2 = T0 o sigma^-1 etc. (stabilisers)
def stab(A, B):
    return [p for p in itertools.permutations(range(8)) if np.array_equal(B[act(p)], A)]
for (a, b) in ((0, 0), (1, 1), (0, 2), (1, 3)):
    s = stab(T[a], T[b])
    print(f"#sigma with T{b}(sigma E) = T{a}(E): {len(s)}; first few: {s[:4]}")
m59 = np.maximum(T[1], T[3]); m7 = np.maximum(T[1], T[2])
print("required toll, d>=9: max(T1,T3) histogram", {int(v): int((m59 == v).sum()) for v in np.unique(m59)})
print("required toll, d=7:  max(T1,T2) histogram", {int(v): int((m7 == v).sum()) for v in np.unique(m7)})
print("required toll, d=5:  T0 histogram", {int(v): int((T[0] == v).sum()) for v in np.unique(T[0])})
print("#E where max(T1,T3) > max(T1,T2):", int((m59 > m7).sum()), " #E where max(T1,T2) > T0:", int((m7 > T[0]).sum()))
np.save("T.npy", np.stack([T[0], T[1], T[2], T[3]]))
