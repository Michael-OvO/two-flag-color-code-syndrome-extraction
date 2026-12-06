"""Lemma W predicates: face (kind,(i,j)) in D_d  <=>  translated face in D_{d+4}, on the stated domains."""
from family import get
def F(d): 
    C = get(d, False); return set(zip(C.kinds, C.centers))
ok = True
for d in range(5, 62, 2):
    L = (d - 3) // 2; A = F(d); B = F(d + 4)
    kinds = ("oct", "hyp", "sq", "rgt", "top")
    for k in kinds:
        for i in range(-L - 6, 4):
            for j in range(-L - 6, 4):
                a = (k, (i, j)) in A
                if i + j >= -L + 1 or (k == "rgt" and j >= -L + 1) or (k == "top" and i >= -L + 1):   # iota_0
                    ok &= a == ((k, (i, j)) in B)
                if j <= 0:                                                                          # iota_R
                    ok &= a == ((k, (i, j - 2)) in B)
                if i <= 0:                                                                          # iota_T
                    ok &= a == ((k, (i - 2, j)) in B)
print("Lemma W predicates verified for 5 <= d <= 61:", ok)
