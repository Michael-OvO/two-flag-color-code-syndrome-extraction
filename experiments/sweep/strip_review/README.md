# Independent check of the strip lower bound

This is a research cross-check of the proposed all-distance argument for
SUB. It uses the tiling from `twoflag.family.build`, the four T9 price tables
and a separate calculation on whole groups of checks. It uses **all 256
patterns** on every octagon. Choices giving the same syndrome and parity
are combined by taking their cheapest price. It does not use a file of
valid schedules or any particular distance solver. It is outside `certcheck`.

Run `PYTHONPATH=. python experiments/sweep/strip_review/check_strip.py` from the project root
with NumPy installed. The tests run even with Python assertions disabled.

## The implication being checked

Set $L=(d-3)/2$, $z=L\bmod 2$ and $K=L-1-z$. The script treats
$d=5$ directly using a 512-entry table. From now on $d\ge 7$ is odd,
so $K$ is positive and odd. Use the following items from the T1 reduction.

* Each data qubit may be flipped at cost 1 or left unchanged at cost 0.
* Each octagon in row $v$ chooses one pattern $E$ at cost
  $T_m(E)$, with $m=2(v\bmod 2)+[v<L-1]$. The code computes this
  as $4-\min_{Y\in\mathcal Y_m}|E\mathbin\triangle Y|$ from T9.

An item toggles the checks incident to the chosen sites modulo two. Carry
$p$, the parity of the data effect XOR the syndromes of all square faces.
At zero syndrome this equals ordinary parity. The goal is a lower bound
of $d$ on the total cost of any zero-syndrome assignment ending at
$p=1$. By monotonicity this suffices for every gadget meeting the T9
prices on its blocks. Conversely, a price below the single-block condition
already supplies a counterexample by T9.

## Cuts and potential

For a qubit use $U=(x-y)/10,\ V=-(x+y)/10$. Use $u,v$ for the
corresponding integer coordinates of a tiling face centre. With octagon
index $(-a,-b)$ this is $u=b-a,\ v=a+b$. The allowed faces are

| Face | Conditions |
|---|---|
| full octagon $o$ | $u\equiv v\pmod 2,\quad \lvert u\rvert\le v<L$ |
| hypotenuse half $h$ | $u\equiv v\pmod 2,\quad \lvert u\rvert\le v=L$ |
| square $s$ | $u\not\equiv v\pmod 2,\quad \lvert u\rvert-1\le v<L$ |
| right half $r$ | $u$ odd, $1\le u\le L+1,\quad v=u-2$ |
| top half $t$ | $u$ even, $-L-1\le u\le-2,\quad v=-u-2$ |

Sweep odd cuts from $K$ to $-K$. Strip $k$ contains data sites
with $k-2<U<k$ and full octagons with $k-2<u\le k$.
At $k=K+2$ omit the upper limit and at $k=-K$ omit the lower limit.
Each item occurs once. A check is touched only by its own data sites and
by octagons with centre within one unit of its $u,v$ coordinates. Its
data sites have $|U-u|\le0.7$. Thus only $u=j,j+1$ can straddle
a cut $j$, and the cut sets for successive cuts are disjoint.

At $u=j$, all present faces straddle the cut by their data sites.
At $u=j+1$, a straddling face needs an adjacent full octagon at
$u=j$. For a square this requires $v\ge |j|$. For $o$ one of
$v\pm1$ lies in the permitted range. For $h$ use $v=L-1$ on
the neighbouring octagon. A top half at $j+1$ has its interior
neighbour at $j+2$, so it never straddles. These facts follow directly
from the eight vertex offsets. They give the following ordered groups of
syndrome bits, also checked from the actual shared supports by `check_cut`.

* The head is $h(j+1-z,L)$, with two extra bits $o(j+1,L-1)$,
  $s(j,L-1)$ when $z=1$.
* For $w=K,K-2,\ldots,|j|$, use
  $s(j+1,w),o(j,w),o(j+1,w-1),s(j,w-1)$. At $w=j>0$ replace
  the last two by $s(j,w-1),r(j,w-2)$.

Define the potential $F_j$ by summing integer charges, using two
binary registers $r,s$ and XOR $\oplus$. At an even-$L$ head
$h$, initialize $(r,s)=(p,p\oplus h)$ and charge $r+s$. At an
odd-$L$ head $(h,c,e)$, initialize
$(r,s)=(p\oplus h\oplus e,p\oplus c\oplus e)$ and charge
$p+(p\oplus h)+r+s$.

For each subsequent group $(a,b,c,e)$, first charge
$(s\oplus a)+(r\oplus a\oplus b)$.

* At the positive terminal $w=j$, require $e=r\oplus a\oplus b\oplus c$
  and charge $e$. The calculation explicitly checks that this requirement
  holds on every reachable new positive cut.
* Otherwise update to $r'=r\oplus a\oplus b\oplus e$ and
  $s'=s\oplus a\oplus c\oplus e$. Charge $r'+s'$ except at the
  negative terminal $w=-j$, where the charge is $r'-2j s'$.

For each strip, minimize its item costs plus $F_k-F_{k-2}$, using zero
for the initial potential and $d$ for the final one. For every globally valid assignment, each cut syndrome has contributions
from its two incident strips only. Zero total syndrome makes those two
contributions equal. The shared bits can therefore be read directly
from the current strip. Every
unshared check must be zero in its strip. The two carried parities differ
by the strip's parity contribution. The initial and final parities are
0 and 1, respectively. Starting with the first strip, the positive terminal
test ensures inductively that each next potential is defined on any
such global assignment. If every minimum is nonnegative, summing the
inequalities telescopes to the desired lower bound.

## Why the finite geometry check suffices

A frame comprises the head on each side with the parity contribution, or
one group at the same $w$ on each side. The shorter side may be empty.
The final frame also holds the unshared checks. Assign each item to the
earliest frame meeting any of its sites' check or parity bits. Its mask
uses positions relative to the start of that frame.

There are two reductions of the geometry.

1. For $k\ge3$ the simultaneous shift $(L,k,u,v)\mapsto
   (L+2,k+2,u+2,v+2)$ is a bijection of the strip data, block items and
   touched checks. In fact all touched faces have $u\ge k-2\ge1$.
   The bounds in the table are preserved in both directions, as are the
   offsets, parities and row order. A face at $k-3$ would have all its
   sites below the strip and any neighbouring block at $k-2$ belongs
   to the next strip. For $k\le-1$ use $(L+2,k-2,u-2,v+2)$ instead.
   Here $u\le k+1\le0$. A top half at $k+1$ never participates, so
   the inverse translation at $k=-3$ creates no exceptional half at
   $u=0$. For the extended strips the solitary outer corner shifts
   with its incident half. This reduces the first and last strips to
   $K=1$ and all other cases to $k=3,1,-1$. Numerical endpoint
   coefficients are handled separately below.

2. For those three interior cases, all touched faces have
   $-3\le u\le4$. The unshared ones occur only at $v\le1$, by
   the cut list above. A frame indexed by $w$ contains labels with
   $w-2\le v\le w$, including the bottom extras at $w=1$.
   An item assigned there can touch only $w-4\le v\le w+2$, since
   the labels of one item differ in $v$ by at most two. Parity is
   affected only at the hypotenuse. Hence for $K\ge19$, all frames
   at $w\le7$ are unchanged on increasing $K$ by two. The head and
   frames at $w\ge K-6$ translate up by two without reaching the
   lower boundary. For $9\le w\le K-8$ the whole window is in
   $5\le v\le K-6$, where all the face tests reduce to parity and
   the fixed range of $u$. These frames are identical under translation
   by two. The earliest-frame rule depends only on the positions of
   that item's labels in the window. Their relative indices are therefore
   preserved. Increasing $K$ by two simply inserts another identical
   interior frame.

The code compares complete frame tuples for every strip with
$2\le L\le21$, including $K=19$ for both parities. It gives each
distinct tuple a letter in order of first appearance. At $K=19$ the full window $9\le w\le K-8$
consists of the frame labelled `S`. The two reductions then give the
following list for all lengths. Each pair in parentheses
uses the first choice for $z=0$, the second for $z=1$.

| Strip | Word |
|---|---|
| first, last | `(AB,GH)`, `(EF,JK)` respectively |
| $k=K>0$ | `(C,I)` then `D` for $k=1$, `LM` otherwise |
| $0< k<K$ | `(N,R)`, $S^{(K-k)/2-1}$, `O`, then `D` for $k=1$, `LM` otherwise |
| $-K<k<0$ | `(N,R)`, $S^{(K+k-2)/2}$, `PQ` |

## The two finite checks

Only strips with $k<0$ have endpoint coefficients that vary with the cut.
Write $k=-1-2h$ with $h\ge0$. The two negative terminal multipliers
are $2+4h,6+4h$. At the final strip $d=7+2z+4h$.
For $k=1$ the new cut is $-1$ with fixed multiplier 2.
Every possible path has slack affine in $h$. The code minimizes
the constant and the slope separately. A nonnegative minimum of each
is enough even if different assignments attain them.

`kernel` processes one item at a time, taking each alternative from the
preceding array so that no block can be used twice. `update` minimizes
over the four current register bits, the bits pending from the previous
frame and the aggregate XOR of the current frame's items. Only the next
registers and pending bits survive. An extra register value marks a new
positive terminal violation. Its minimum must remain infinite.

Every terminal vector has only the empty state with value zero. For
each parity and each of the two objectives, the vector after the head
and one $S$ is exactly fixed by another $S$. All 512 finite entries
and the infinite entries are compared. The code checks every tail both
before and after that first $S$. Thus arbitrary repetition is covered.
The finite verification uses at most 15 kernel bits and 16 items per
frame. The largest weight is 4 per item and the two potential charges
together use less than 40 in absolute value per frame. All explicitly
multiplied words have length at most five. The sentinel 999999 and the
32-bit signed limit exceed all finite intermediate scores. Infinite entries are masked in signed transitions.

Finally, four controls each lower one price of one block by one. Every
case changes the tested minimum slack from zero to $-1$.

