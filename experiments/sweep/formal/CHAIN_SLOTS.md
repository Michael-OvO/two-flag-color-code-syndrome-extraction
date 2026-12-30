# Partition into normalized chain slots

Use the octagon and square offsets in [the chain proof](../chain.tex), $L\ge 0$. The geometry
also covers the small triangle $L=0$. Write $p=(a+b)\bmod 2$ and let
slot $j$ stand for physical index $j\mathbin{\mathrm{xor}}p$. Use the
bits $u$ **without** the row parity term. More precisely, for $i=j\mathbin{\rm xor}p$
at site $q$ of face $f$ set

$$
u_{f,j}=x_f\oplus t_{f,i}\oplus
          [i\in\{0,1,6,7\}](1-\delta_q).
$$

Set $t=0$ on nonblocks, $x=0$ on virtual faces and $\delta=1$ outside
actual squares. Since the two rows and the two
physical indices at a qubit have opposite parities, the normalized slots
have the same parity. Exactly one physical index belongs to $0,1,6,7$.
Consequently the qubit cost is $[u=v]$.

## Real faces

For $i=0,\ldots,L$, start at $B_i=(-1,i)$ for even $i$ and
$A_i=(i,-1)$ for odd $i$. Put $r=L-i$. The next $r+1$ faces are
indexed by $s=0,\ldots,r$. They are
$(\lfloor s/2\rfloor,i+\lceil s/2\rceil)$ for even $i$ and
$(i+\lceil s/2\rceil,\lfloor s/2\rfloor)$ for odd $i$.
The last is the hypotenuse. For $b\ge a$ take $i$ the greatest even
integer at most $b-a$. For $a>b$ take $i$ the greatest odd integer at
most $a-b$. Then $s=a+b-i$ gives the inverse, proving the partition.

Each step adds $(p,1-p)$. At even $p$ the physical pairs are
$4\to1,6\to3$ and at odd $p$ they are $5\to0,7\to2$, directly by
the offsets. Both read $4\to0,6\to2$ in normalized slots. Two steps
add $(1,1)$, so $n_f=m_{\mathrm{step}^2(f)}$ whenever both steps
exist. The face immediately before the hypotenuse has row $L-1$,
hence no southwest square and $n_f=1$. This includes $r=0$.

## Virtual faces

Define $P_j=(-1,j-1)$ for even $j$ and $(j-1,-1)$ for odd $j$.
For $0\le i\le L$, slots 6 and 7 of $P_i$ lie on the first face's
northeast square $S_{0i}$ or $S_{i0}$. Both carry $\neg m_0$.
Slot 6 joins leg slot 2, which carries $x_{\rm leg}$. All other
virtual slots below have zero value.

| Virtual face | Normalized slots | Location |
|---|---|---|
| $P_0$ | 6,7 | $S_{00}$ |
| $P_i$, $1\le i\le L$ | 3,5 and 6,7 | Two adjacent boundary squares at indices $i-1,i$ |
| $P_{L+1}$ | 3,5 and 7 | Boundary square at $L$ and a hypotenuse endpoint |
| $P_{L+2}$ | 3 | Exceptional leg endpoint |

Here boundary squares for odd $i$ are $S_{i-1,0},S_{i,0}$ and for
even $i$ are $S_{0,i-1},S_{0,i}$. The table follows by substituting
the offsets at these squares and the three types of nonsquare site.
For even $L$ the isolated slots 7 and 3 touch $(L,0).3$ and $B_L.6$
respectively in physical indices. For odd $L$ they touch $(0,L).2$
and $A_L.7$. A cardinality check gives completeness independently.
Real and virtual slot labels above are distinct. Per chain the even
slots number $4r+6$, the odd ones $4r+4$, plus $2(L+2)$ additional
zero slots overall. The sum is twice the patch size
$2(L+1)(L+2)+2(L+1)+1$.

## Remaining values and cost

With $D(m,x)=x\oplus\neg m$, the odd slots on one chain carry
$\neg m_0,D(n_{\rm leg},x_{\rm leg})$, then slots $1,3,5,7$ on
each block, then $D(m_h,x_h),x_h$. The $2(L+2)$ further zeros come
from 3,5 on $P_1,\ldots,P_{L+1}$, slot 7 on $P_{L+1}$ and slot 3 on
$P_{L+2}$. In total there are $(L+1)(L+3)$ even edges and $(L+2)^2$
odd edges.

This is a multiset identity. Keep the original pairs for the equality
cost. At $L=1$ with every spin, mask and square bit zero, slots
$P_0.7$ and $B_0.7$ are both one in normalized indices. Each is paired
with a zero. Pairing the two ones together and the two zeros together
would add two to the cost. Instead sum $[u=v]+u+v=1+2uv$ over the
original odd edges. The per-chain inequality
$$
\sum_{\rm odd\ slots}u\le 2r+1+\sum_{\rm even\ edges}[u=v]+\sum T
$$
suffices since $\sum_i(2r+1)=(L+1)^2$ and
$(L+2)^2-(L+1)^2=2L+3$.

Run `python3 -B -OO chain_slots.py` for $0\le L\le32$ or pass any
explicit lengths. The check recovers both endpoints of every physical
site from residues, labels each slot with its spin, mask coordinate and
controlling square, then consumes each slot exactly once. The calculation
is exhaustive in symbolic bit labels at the requested sizes. The
coordinate argument above handles arbitrary lengths. Add `--project`
with the repository root in `PYTHONPATH` to compare supports, slot
ordering and coordinates to [the generator](../../../twoflag/family.py).
