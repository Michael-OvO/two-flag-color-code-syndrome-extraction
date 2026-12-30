# Counting the schedules with a graph on triples

[The joint bound](chain.pdf) reduces distance preservation to inequalities
on a single octagon. Here is a way to count their solutions without a
loop over the $8!$ data orders or a table of minimum fault weights.
[The implementation](motifs.py) uses the Python standard library.

## Which four-sets matter

For one placement, number the data events chronologically from 0 to 7.
A mask $Y$ of size four is *cheap* if at most three faults produce it or
its complement with both flags zero. Include the eight single data flips
in this test. The remaining faults are eleven ancilla suffixes and two
flag readout flips. The initial suffix complements the data without
touching the flags and can be omitted. Duplicate uses of a fault cancel.
Thus each placement needs at most
$21+\binom{21}{2}+\binom{21}{3}=1561$ XOR tests.

For a required shape $Y$, the local inequality fails exactly when $Y$
is cheap. Indeed its score at $E$ is $4-|E\mathbin{\triangle}Y|$.
Given a violation, complete the gadget mask to $Y$ by data flips.
Conversely, remove the data flips from a cheap realization. The remaining
gadget cost is strictly less than that score. Shapes come in complementary
pairs, so either representative suffices. This argument also explains how
a test using ordinary data flips detects violations of a gadget-only
inequality.

## Safe triples and their edges

Take the 56 three-subsets of time slots. Delete a triple $B$ if any cheap
four-set contains it or avoids it entirely. Equivalently, for every cheap
four-set delete all four triples in it and all four in its complement.
Join two surviving triples if they meet in two slots. This is an induced
subgraph of the Johnson graph $J(8,3)$.

A profile from a five-set $C$ requires all four-subsets of $C$ and their
complements. Its data order passes exactly when the preimage of the three
labels outside $C$ is a vertex. In particular, define the following sets
of time slots by the labels assigned to them by the order.

| Name | Labels |
|---|---|
| $S$ | 0, 1 |
| $P$ | 2, 4 |
| $Q$ | 3, 5 |
| $r$ | 6 |
| $t$ | 7 |

Write $Qr$ for $Q\cup\{r\}$, and likewise for other pairs.

| Profile | Vertices required |
|---|---|
| $T_0$ | $Qt$ |
| $T_1$ | $Qt, Qr$ |
| $T_2$ | $Pr$ |
| $T_3$ | $Pr, Pt$ |

* At $d=5$, each vertex permits $3!5!=720$ orders.
* At $d=7$, orient an edge as $(Qr,Qt)$. Its intersection fixes $Q$ and
  the differences fix $r,t$. Pick two of the four unused slots as $P$,
  leaving $S$. Retain this ordered choice if $Pr$ is a vertex. It gives
  $2^3=8$ orders by permuting each of $S,P,Q$ internally.
* At every odd $d\ge9$, require $Pt$ too. Both exchanges $P\leftrightarrow Q$
  and $r\leftrightarrow t$ act freely on the retained choices. Each orbit
  gives $4\cdot 8=32$ orders.

These constructions are bijective after expanding their stated
multiplicities. A data order uniquely recovers the five named sets, and
hence its vertices and oriented edge. For a single interior block only
one edge is required. It permits $2\cdot 2!\cdot 4!=96$ orders.

## Enumeration

The four flag slots have labels 1122, 1212 or 1221 in first-use order.
Place them in nondecreasing gaps of the eight data events, leaving at
least one data event between the two uses of each flag. This generates
954 distinct placements. Grouping by the four totals above gives the
following histogram. The last column is a zero-based placement ID.

| Vertices | Edges | Ordered choices at 7 | Orbits from 9 | Placements | Example |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 742 | 0 |
| 2 | 1 | 0 | 0 | 60 | 21 |
| 4 | 2 | 0 | 0 | 24 | 45 |
| 6 | 6 | 12 | 3 | 80 | 34 |
| 7 | 6 | 12 | 2 | 24 | 136 |
| 10 | 11 | 36 | 7 | 12 | 214 |
| 10 | 12 | 44 | 7 | 12 | 205 |
| **1,104** | **1,008** | **2,208** | **456** | **954** | weighted totals |

This gives $1104\cdot720=794880$ shared schedules at five,
$2208\cdot8=17664$ at seven and $456\cdot32=14592$ from nine onward.
The single interior count is $1008\cdot96=96768$. Only the final
expansion is proportional to the size of the output lists.

From the repository root run

~~~sh
python3 experiments/sweep/motifs.py
python3 experiments/sweep/motifs.py --verify
~~~

The first command reads no stored counts or outputs. The second independently
expands the sorted schedule streams and compares their hashes and lengths
with the checked-in certificates for $d=5,7,9$. The implication for larger
distances uses the chain proof.
