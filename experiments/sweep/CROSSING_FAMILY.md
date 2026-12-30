# Exact loss of one unit at the end of the boundary strip

This extends the [distance-five examples](CROSSING_COUNTEREXAMPLE.md)
to every odd $d\ge5$. The model is the project's T6 experiment in
$Z$ memory. Use the [strip coordinates](FIXED_STRIP.md), reflected
when $L=(d-3)/2$ is even. All masks and permutations below use these
normalized local labels. In the reflected case the corresponding
original labels are obtained by toggling the low bit.

## Layout and result

Use fixed weight-four gadgets and fresh private flags. On every full
block except $F=F_0=(0,L-1)$ use placement `12DDD1DDDD2D` with order
`06723145` throughout. On $F$ choose independently in
each round from the five schedules below. All pass the $T_0$ criterion.
Use the same local order for the two sectors. Run the other $X$ gadgets first, then interleave
$X_F$ and $Z_F$, then run all other $Z$ gadgets. The order within
each outer group is free. In round $t$ let $K_t$ be the set of
local labels at which $X_F$ acts first. It must have even cardinality
by crossing. Any such set is possible by executing gates with equal
event numbers consecutively, in the specified order on data gates.

For a fixed schedule sequence and prescribed $K_t$, the **minimum
over these layouts** of the circuit distance is $d-1$ exactly when
some adjacent rounds $t,t+1$ can each supply, at unit gadget cost
with no flag, the respective triples $A,B$ or their complements, where

$$
\{A,B\}\in\{\{\mathtt{58},\mathtt{0b}\},
                \{\mathtt{d0},\mathtt{83}\}\},\qquad
|K_t\cap A|\equiv0,\quad |K_{t+1}\cap B|\equiv1\pmod2 .
$$

Masks are hexadecimal and bit $i$ denotes local slot $i$. In every
other case the distance is $d$ for every allowed layout. In particular
for fixed even-size $K$ the guarantee over this menu and all
numbers of rounds is equivalent to $|K\cap\mathtt{53}|$ even.
A witness when this parity is odd needs only two rounds. Every physical
shared-qubit precedence can stay unchanged between rounds.

| Placement | Order | Unit mask | $X$ ancilla fault after event, zero based |
|---|---|---|---:|
| `1DDD12DDDD2D` | `34605127` | `a7` | 4 |
| `1DDD12DDDD2D` | `01325467` | `f4` | 4 |
| `1DDDDD12DD2D` | `45627103` | `0b` | 6 |
| `1DDD12DDDD2D` | `46703125` | `2f` | 4 |
| `1DDD12DDDD2D` | `01723465` | `7c` | 4 |

These schedules realize all four triples. Since $A\oplus B=\mathtt{53}$,
odd intersection with that mask gives a unique successful ordering
of either pair. The first and third schedules at $K=\{0,2\}$ even
allow the same event priority in both rounds, with $X$ first exactly
for events 4, 6 and 9.

## Construction

Write $C=B_{L-1}$ for the right leg adjacent to $F$. Let $q$ have
offset $(8,-5)$ from $F$ and let $U$ consist of slots 6 and 7 at the
centres $(j,L-3-j)$ for $0\le j\le L-2$. The pair for each $j$ is
on the complete square northeast of $F_{j+1}$. The $d-5$ points of
$U$ are distinct and off $F$ and $q$. Each pair toggles precisely
$I_j,I_{j+1}$ on the infinite tiling. The last $I_{L-1}=A_{L-1}$ is
virtual, so the syndrome of $U$ is just $I_0$ for $L>1$. For $L=1$
omit $U$, $I_0$ and $F_1$ throughout.

The point $q$ touches just $C,S_0$. For common triple label 3 set
$W=S_1$. For common label 7 set $W=H_1$. Direct substitution gives
these syndrome supports, unchanged on complementing a mask.

| Mask up to complement | Syndrome |
|---|---|
| `58` | $F,S_0,W,I_0$ |
| `0b` | $F,C,W$ |
| `d0` | $F,S_0,W$ |
| `83` | $F,C,W,I_0$ |

Use the two unit faults on $F$. In the unique one of their rounds
whose triple touches $I_0$ oddly, inject every point of $U$ immediately
after its data CNOT on its own $X$ square. The first $Z_F$ outcome
sees even parity and the next sees one prior odd parity plus a new
odd parity. The other $Z$ rows in the first round would see just
$W$ and one of $C,S_0$. Run the unflipped one of $C,S_0$ earlier,
and inject $X_q$ after its CNOT on $q$, cancelling the later outcome.
Flip the measurement of $W$ once. All later checks see zero syndrome.
All flags are silent and the final parity is odd. The fault count is
$2+(d-5)+1+1=d-1$.

## Lower bound

Apply the T6 projection separately per execution. Use the accounting
of [the strip proof](FIXED_STRIP.md) for ordinary points, measurement
changes and neutral pulses, retaining ordinary points with multiplicity.
All weight-four $X$ gadgets precede the $Z$ measurements, so replacing
their masks modulo checks by ordinary points preserves these measurements.
The fixed schedule on other blocks has subadditive neutral cost $k$
covering its threshold. Thus its pulse budget pays at least the
threshold of its aggregate mask.

A detector-silent logical history cheaper than $d$ must underpay the
threshold of the aggregate at $F$ by the [simultaneous bound](chain.tex).
Ignore empty and full pulses there. Neither affects a measurement, since
each $K_t$ is even. As the toll never exceeds four, at most three faults
remain at $F$. Each nontrivial unit pulse is odd, hence three such
pulses have odd aggregate with toll at most three. There must be exactly
two nontrivial pulses. Up to complements they are weak triples with
critical XOR by the [local conflict criterion](LOCAL_MENUS.md).
Indeed a singleton changes the toll by at most one, and an even partner
of a unit pulse costs at least two and gives odd aggregate. The weak
triples consist of disjoint pairs in $\{0,1,2,4,6\}$ and a common
point in $\{3,5,7\}$.

Replace the two anchor pulses in the final-error inequality by four
ordinary points on their critical XOR or its complement. Either choice
gives an odd logical after the other contributions are added, since the
choices differ by the whole check. Let $B$ be the budget for the
ordinary multiset and all nonanchor pulses, excluding measurement
changes. The simultaneous bound gives $B\ge d-4$. As the two anchor
pulses cost at least two, $B-(d-4)\le1$. No ordinary point can be on
$F$. Choosing the representation containing that point cancels two
units and would give a construction below $d$ in the simultaneous bound.

### Extraction of ordinary points

The following finite inequalities concern only the one fixed background
cost table $k$. At a block with some pulse meeting an edge oddly, write
$x$ for this pulse and $y$ for the XOR of all its other pulses.
Subadditivity gives an available price $c=k(x)+k(y)$ bounded by the
actual block budget. Put $u=x\oplus y$. A pull of slot $a$ replaces
$u$ by $u\oplus e_a$ and adds an ordinary point at $a$. We use this
only for the final-error inequality. The remaining mask can be paid
at threshold by the simultaneous bound.

1. On $I_0$ the edge touching $F$ is $(4,6)$. When $x,y$ both meet it
   oddly and $c\le T_3(u)+1$, at least one slot $a$ of that edge has
   $1+T_3(u\oplus e_a)\le c$.
2. For the following edges at equality $c=T(u)$ let $h$ count how
   many of $x,y$ meet the edge oddly. One may pull $h$ distinct slots
   of the edge at no increase. For $h=1$ the minimum over its two
   slots of $1+T(u\oplus e_a)$ is at most $c$. For $h=2$ the value
   $2+T(u\oplus e_a\oplus e_b)$ is at most $c$.

| Block | Edge | Check containing edge | Toll |
|---|---|---|---|
| $I_0$ | 6, 7 | $S_1$ | $T_3$ |
| $F_1$ | 2, 4 | $S_1$ | $T_0$ |
| $I_0$ | 2, 4 | northeast square of $F$ | $T_3$ |
| $F_1$ | 4, 6 | $H_1$ | $T_0$ |

[The finite check](crossing_family.py) verifies both statements on
every pair of eight-bit masks. The first has 28 applicable pairs and
the four rows of the second have 16, 26, 16 and 18 respectively.
The two-mask formulation covers any number of rounds by the grouping
above. To apply the inequalities note that the sum over nonanchor
blocks of their budgets minus their aggregate tolls is at most
$B-(d-4)$ by the simultaneous bound with the four anchor points.

### Forced measurements

Only $I_0$ can contribute another full block to the check $F$.
The final parity on it is zero and ordinary points cannot touch $F$,
so if $I_0$ is active for $F$ both $x,y$ above are odd there.
The first inequality would pull an ordinary point onto $F$, again
impossible. Consequently the $Z_F$ measurement sees just the two
anchor pulses apart from direct measurement changes.

At $B=d-4$ consider any weight-four row $g$ meeting both anchor
pulses oddly. Its two slots in $F$ are both in or both out of the
aggregate, and we can choose the four-point representation containing
both. The table lists every possible additional full-block contact
on such rows. Apply the second inequality to each active background
block for this row. The remaining masks all meet $g$ evenly, so the
ordinary points on $g$ apart from the four anchor points, including
the newly pulled ones, have even total multiplicity. None may be on
$F$ or repeated by the cancellation argument. The only positive
possibility is therefore both sites of $g$ outside $F$. But then we
can remove the entire check $g$ from the ordinary points, preserving
syndrome and parity and contradicting the simultaneous bound. Thus
there are no other active blocks or ordinary points on $g$.

The six weight-four contacts of $F$ are the edges of the paths
$1,0,2,4,6$ and $3,5,7$. On the second path every edge incident to
the common triple label meets both pulses oddly. On the first path
every edge joining the two disjoint pairs does so. There is at least
one such row in total. Exactly one occurs precisely when the common
label is 3 or 7 and deleting the unused point of the first path leaves
the two assigned pairs as its two connected components. This forces
the two pairs in the theorem.

At equality $B=d-4$ each of these rows needs a separate measurement
change because it sees the first pulse before the second arrives.
This excludes total cost $d-2$. At total cost $d-1$ the only other
possibility is $B=d-3$, both anchor pulses of unit cost and no
measurement changes. In this latter case the schedule table matters.
Each schedule supplies only the indicated triple up to complement at
unit cost. Thus a critical XOR of two such unit
pulses already forces one of the two pairs in the theorem, regardless
of the weight-four outcomes. In the case $B=d-4$ the mandatory
measurement change has left room for just two unit pulses on $F$ as
well. In both cases there is no measurement change available for $F$
itself.

If the pulses have a round strictly between them, the $F$ measurement
there sees odd parity. They must therefore be adjacent. The first
$F$ outcome sees precisely the first mask on $K_t$. The second sees
the full earlier odd mask plus the second mask on $K_{t+1}$. The
two vanishing outcomes give the stated parity condition.
Complementing a mask leaves these parities unchanged by crossing.
Finally the usual $d$ readout flips on a logical always attain the
upper bound $d$.

The lower bound $d-1$ did not require the five-schedule restriction
on $F$ and holds for all $T_0$-passing schedules there, with the same
fixed background and layout assumptions. The exact test for $d$
versus $d-1$ above is asserted for the displayed menu only.

## Reproduction

From the repository root use Python 3.10 or newer.

```sh
PYTHONPATH=. python3 -BOO experiments/sweep/crossing_family.py
PYTHONPATH=. python3 -BOO experiments/sweep/crossing_family.py --stim
```

The first command uses only the standard library. It checks the
local prices, all 90 ordered conflicts and the four ordered pairs
with one common weight-four row, and replays 814 witnesses through
the CNOTs. There are 192 two-round cases at each of $d=5,7,9,11$
using every conflicting even precedence mask, six each at
$d=13,15,21,31,51,101$, and one four-round case at each of those
ten distances. The optional second command also samples eight shots
on 28 injected Stim circuits. These finite replays test the construction.
The all-distance lower bound uses the proof and finite price checks.
