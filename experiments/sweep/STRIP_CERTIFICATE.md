# A finite strip certificate for the octagon lower bound

Run `python3 all_d_certificate.py` with Python 3.11 or later. The check uses
only the standard library. Its expected output is

```text
All 44 strip minima zero. Verified 12 exact fixed points, state counts [512].
```

This is a proposed computer-assisted proof for the 4.8.8 family with the
geometry and local indexing of Theorem T9 in `report/proof/08_alldistances.tex`.
It is separate from the independent `certcheck` certificates for specific
distances. Its finite calculation checks the inequalities below, including
the arbitrary-length induction step. The derivation of the geometry and
the reduction to these inequalities still need human review.

## Statement

Let $d=2L+3$ be odd. On each full octagon $b$, take the least permitted
toll $T_b$ from T9. Select one mask $E_b$ per octagon, and select an arbitrary
set $D$ of individual data flips. Define

$$
z=D\oplus\bigoplus_b \iota_b E_b,
\qquad W=|D|+\sum_b T_b(E_b).
$$

The lower bound SUB says that if $z$ has zero syndrome and odd weight,
then $W\ge d$. This covers different choices of mask on all blocks
simultaneously. By T1 and T9 it gives sufficiency of the single-block
conditions. The statement at $d=5$ follows immediately from the unique
octagon's T9 completion cost $d-T_b(E_b)$. The program covers $d\ge7$.

No schedule list is an input. The function `tolls` generates the four
tables of T9. It checks equality of complementary prices. A full octagon
itself has zero syndrome and even weight. The program also checks that
the local toggle mask of its eight sites XORs to zero. This permits using
all 128 complement representatives, including zero, for each octagon.

## Coordinates and generators

Write $(u,v)=((x-y)/10,-(x+y)/10)$. An octagon centred at
$10(-a,-b)$ has label $(b-a,a+b)$. For a truncated octagon the label
still denotes the centre of its full parent. These are exactly the checks.

| Type | Permitted labels |
|---|---|
| Full octagon $O$ | $u\equiv v\pmod2$ and $\lvert u\rvert\le v<L$ |
| Hypotenuse half $H$ | $u\equiv L\pmod2$, $\lvert u\rvert\le L$, $v=L$ |
| Right half | $u$ odd, $1\le u\le L+1$, $v=u-2$ |
| Top half | $u$ even, $-L-1\le u\le-2$, $v=-u-2$ |
| Square $S$ | $u\not\equiv v\pmod2$ and $\lvert u\rvert-1\le v<L$ |

The octagon type is $2(v\bmod 2)+[v<L-1]$. Here and below $F$ means any
of the four octagon types of face, including the three truncations.
An absent $F$ contributes no bit.

Use transformed parity $p$, the XOR of raw parity and all square syndrome
bits. The squares are disjoint. Thus exactly the sites outside the squares
toggle $p$, and $p$ equals raw parity at zero syndrome. Explicitly the
sites outside squares are the vertices with local indices 2 and 3 on each
hypotenuse half, plus one extra corner. There are $2(L+1)+1=d$ of them.
The count also follows by subtracting all $2(L+1)(L+2)$ square sites from
$(d^2+2d-1)/2$. These identities follow by substituting the eight offsets
of T9.

The following local rules specify every generator in `Strip.row`.

* A square $S(u,w)$ supplies four sites. In addition to its own syndrome,
  the two sites at $u+0.3$ toggle $F(u+1,w)$ and respectively $F(u,w-1)$
  or $F(u,w+1)$. The two sites at $u-0.3$ use $F(u-1,w)$ in place of
  $F(u+1,w)$.
* The two outer vertices of $H(u,L)$ are at $u\pm0.7$. Each toggles $p$,
  its own half, and $F(u\pm1,L-1)$ if present. The extra corner toggles
  $p$ and the right half at $u=L+1$ for even $L$, or $p$ and the top
  half at $u=-L-1$ for odd $L$.
* At a full octagon $O(u,w)$, every site toggles the octagon itself.
  The additional incident faces in local order are in the table below,
  specified as relative offsets in $(u,v)$. A missing square occurs
  only on $v=L$ and toggles $p$ instead. The slot number in the code
  increases when $u$ decreases, so the horizontal offsets to `site`
  have the opposite sign.

| index | $F$ | $S$ |
|---|---|---|
| 0 | $(1,-1)$ | $(0,-1)$ |
| 1 | $(-1,-1)$ | $(0,-1)$ |
| 2 | $(1,-1)$ | $(1,0)$ |
| 3 | $(-1,-1)$ | $(-1,0)$ |
| 4 | $(1,1)$ | $(1,0)$ |
| 5 | $(-1,1)$ | $(-1,0)$ |
| 6 | $(1,1)$ | $(0,1)$ |
| 7 | $(-1,1)$ | $(0,1)$ |

## Strips and shared checks

Set $\epsilon=L\bmod2$, $K=L-1-\epsilon$. Put cuts at the odd integers
$j=K,K-2,\ldots,-K$. Sweep from large to small $u$. The strip labelled
$k$ goes from cut $k$ to cut $k-2$. There are two end strips, $k=K+2$
with no old cut, and $k=-K$ with no new cut.

Each strip takes the individual data sites with $k-2<u<k$ and the full
octagons with centres $u=k,k-1$. At the first strip extend the upper
data-site limit to infinity, and at the last extend the lower limit to
minus infinity. This partitions all sites and octagons. In particular,
$\lvert u\rvert\le L-1$ for every full octagon. Ordinary square centres contributing
sites are $u=k,k-1,k-2$. The first strip includes both pairs of sites
from $u=k$ if that square exists, and the last likewise for $u=k-2$.

A cut $j$ carries the transformed parity and these check bits in descending
$v$ order. Within a row the slots are $(u=j+1,u=j)$.

| Row | Bits |
|---|---|
| $v=L$ | $H$ in the first slot if $L$ is even, second slot otherwise |
| odd $v\ge \lvert j\rvert$, $v<L$ | $A=S(j+1,v)$ and $B=O(j,v)$ |
| even $v\ge \lvert j\rvert-1$, $v<L$ | $C=O(j+1,v)$ and $D=S(j,v)$, except only $D$ at $v=j-1$ for positive $j$ |
| $v=j-2$ for positive $j$ | $R$, the right half at $u=j$ |

To check completeness, a check of horizontal label $u$ can be touched
only by data within $0.7$ of $u$ and block centres $u-1,u,u+1$. Therefore
a check touched on both sides of a cut $j$ must have $u=j$ or $j+1$.
At $u=j$ the table includes every possible check. At $u=j+1$ only a
block centred at $j$ can touch the check from the lower-$u$ side. Its
row is at least $\lvert j\rvert$, and its support reaches at most one row away.
The extra square at $v=-j-2$ and possible top half at $v=-j-3$ for
negative $j$ are therefore internal to the higher-$u$ strip. The table
covers all shared checks. Consecutive cuts use disjoint sets.

In any assignment with zero final syndrome, each shared check gives
identical bits on its two adjacent strips. Checks internal to a strip
must be zero. For a strip, slots $u=k+1,k$ describe the old cut, and
$u=k-1,k-2$ describe the new cut. The fifth slot $u=k-3$ accounts for
the last top half at odd $L$. A slot absent from its cut is required
to be zero. The rules above show there are no other contributions.
The parity on a new cut is the XOR of the old parity and the strip's
parity toggles. Start with parity zero and require parity one at the end.

## Two-bit cut potential

Define $\Phi_j$ by reading cut $j$ from $v=L$ down, accumulating ordinary
integer charges. The two track bits $(r,s)$ start at $(p,p)$. All assignments
in the update column are simultaneous and use XOR. Charges use the updated
bits.

| Input | Update | Charge |
|---|---|---|
| $H$, even $L$ | $s\gets s\oplus H$ | $r+s$ |
| $H$, odd $L$ | $r\gets r\oplus H$ | $r+s$ |
| $A,B$ | $r\gets r\oplus A\oplus B$, $s\gets s\oplus A$ | $r+s$ |
| $C,D$ | $r\gets r\oplus D$, $s\gets s\oplus C\oplus D$ | $r+s$ |
| last $C,D$, $j<0$, $v=-j-1$ | same update | $r-2js$ in place of $r+s$ |
| $D$ alone, $j>0$ | $r\gets r\oplus D$ | 0 |
| $R$, $j>0$ | require $R=r$ | $R$ |

The positive-cut condition $R=r$ is an invariant. The first strip starts
with no such assumption. In every strip the code considers only incoming
states satisfying it, and **fails the check** if an outgoing violation is
reachable. This gives the condition at each cut by induction. Empty slots
must have zero syndrome, and no track charge is assigned to them.

Give the absent initial cut potential zero and the absent final cut
potential $d$. For every strip the program verifies

$$
\text{strip cost} + \Phi_{\rm old} - \Phi_{\rm new}\ \ge 0.
$$

The potentials on a shared cut use identical check bits and parity.
Summing cancels every internal potential and yields $W\ge d$. The
construction needs only lower bounds. No assertion about equality with
the exact cost of a partial strip or a general upper bound on DD width
is required.

## Why the finite calculation covers every odd distance

All operations use exact integers. At row $v$, the program introduces
generators centred at $w=v-1$, plus the nonsquare data sites on the first
row. Generator masks affect only the three rows $v,v-1,v-2$ and the initial
parity. The program applies each generator to a snapshot by taking the
minimum over its options. It then reads the current row on both cuts,
adds the signed charges, and discards the row. A DP state holds the two
track bits per side, the remaining syndrome mask, and the temporary parity
bit. Equal states have identical continuations, so keeping only the least
cost is exact even when charges are negative.

For each strip read $v=L,L-1,\ldots,B_0$. The bottom row $B_0$ is $k-4$
for the first and positive strips, $-1$ for the middle strip, and $-k-1$
for the negative and last strips. To see these bounds directly, the lowest
square centre for a positive strip is $k-3$ and its new right half is at
$k-4$. In the middle strip the innermost square has $v=-1$, with no face below it. On the
negative side the lowest square centre and the last old cut row are
both $-k-1$. The only possible lower neighbour of that square would have
$u=k$ and $v=-k-2$, where there is no face. The final register must be
empty. In particular no leftover bit is silently dropped.

For both values of $\epsilon$, the following cases cover every strip.
$H,n$ are independent nonnegative integers in these parameters.

| Strip | $k$ | $K$ |
|---|---|---|
| First | $K+2$ | $1+2H$ |
| Positive | $3+2H$ | $k+2n$ |
| Middle | 1 | $1+2n$ |
| Negative | $-1-2H$ | $2-k+2n$ |
| Last | $-K$ | $1+2H$ |

In every case $L=K+1+\epsilon$. For a non-end strip write
$T=\max(|k|,|k-2|)$ so $K=T+2n$. The end strips and the case $n=0$
have a constant number of rows. When $n\ge1$, the row sequence splits
into

1. the $1+\epsilon$ rows from $L$ through $K+1$,
2. $n-1$ pairs of rows starting at $K,K-2,\ldots,T+4$,
3. the rows from $T+2$ through $B_0$.

The class `Form` represents $c+hH+aA+bB$ for arbitrary independent
nonnegative integers $H,A,B$. A comparison returns a Boolean only if
the coefficients prove it for all these values. Otherwise it raises.
Likewise, parity tests require even variable coefficients and fixed
loop lengths require zero variable coefficients. The head and tail use
$n=1+A$. For a repeated pair with $A$ earlier and $B$ later pairs use
$n=2+A+B$ and start at $K-2A$. This constructs one identical pair of
operations valid at every possible position and every possible length.
Thus no inferred periodicity from sample distances enters the argument.

The only varying charges are affine in $H$ on negative and last strips.
Each path has slack $b+aH$, with the feasible paths independent of $H$.
The program minimizes $b$ and $a$ separately. A minimum of zero for each
establishes the inequality for all $H\ge0$, even if the minimizers differ.

For each case and each of these two objectives let $V$ be the state-cost
dictionary after the head and $F$ the operation of a repeated pair.
The program checks the full dictionary equality $F(F(V))=F(V)$. It checks
the tail from both $V$ and $F(V)$. This covers zero pairs and every positive
number of pairs by induction. All 12 instances have 512 finite entries
in the fixed dictionary. The register can have more states inside a row. The number and size
of all calculations are bounded independently of $d$ for these four fixed
profiles.
