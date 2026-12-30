# A sufficient test for partial interleaving on a boundary block

Assume the geometry, physical model and one-round local prices in
[the strip proof](FIXED_STRIP.md). Retain the T6 crossing condition
and the [row timing condition](ROW_TIMING.md) for **distinct**
faces meeting a tracked row. This note weakens the timing condition
on a full octagon and its own check. Everything is stated for
$Z$ memory. Exchange the two letters for $X$ memory.

Use local labels in the reflected frame of the strip proof. At each
boundary block $F$ let $K_t$ be the subset of the eight sites at which
its $X$ data CNOT precedes its $Z$ data CNOT in round $t$. Thus $|K_t|$
is even by crossing. Write $A=\{0,1,2,4,6\}$ and $D=\{3,5,7\}$.
A weak triple consists of two points of $A$ and one of $D$. For
each pair of consecutive rounds, take any weak triples $U,V$
realizable up to complement by one flag-neutral gadget fault on
$F$ in round $t$ and round $t+1$, respectively. Require
$$
 |K_t\cap U|\bmod 2\ \ge\ |K_{t+1}\cap V|\bmod 2
 \quad\text{whenever}\quad T_0(U\oplus V)=4.
$$
No such condition applies to interior blocks. Then the distance is
$d$ for every odd $d\ge5$ and every positive number of rounds.

## Why the test works

In [the hand proof](fixed_order.pdf), the only use of the charge
for the $Z$ check on $F$ itself occurs at $E<0$ in the last-row
inequality. Equivalently the finite strip check still works if it
ignores the self charge except when the minimum local price is two
and the aggregate has toll four. All other tracked charges follow
from the distinct-face timing argument.

In that case the local budget on $F$ is at least two. If the true
budget is larger, one reserved unit on $F$ already pays for this
single charge. It cannot be needed at another block. Otherwise the
two faults must produce two weak triples on $F$, with no ordinary
data on $F$. In fact one pulse of cost two cannot give toll four.
A unit ordinary datum or a singleton pulse together with another
unit cannot give a critical four-set either, since every weak triple
meets $D$ and lies in neither a critical four-set nor its complement.
Thus there are exactly two nonzero pulses in different executions.
Their representatives $U,V$ use the same point of $D$ and disjoint
pairs of $A$. Their XOR is a four-subset of $A$.

If the self charge is used, no adjacent interior block is active on
this row. A pulse from such a block, even when its own schedule is
interleaved, has zero visible parity because the two shared sites
have the same direction by crossing. The argument for weight-four
gadgets is unchanged. Complementing a boundary pulse does not affect
its visible parity since $|K_t|$ is even.

If the two pulses are separated by an intermediate round, its check
sees the odd parity of the first pulse. For consecutive rounds, the
first check sees $|K_t\cap U|\bmod2$, and the second sees
$1\oplus(|K_{t+1}\cap V|\bmod2)$. The displayed test forces at
least one of these parities to be one. A measurement fault on this row
is therefore necessary. This proves the required charge.

## A schedule-independent choice

In particular it suffices to keep $K_t=K$ constant in time, and
constant on the five sites in $A$. There are eight such even masks.
They include $K=\{3,5\}$ and its complement. Indeed every critical
pair has equal visible parities by the description of its XOR above.
The same local conditions then hold under exchange of the two memory
bases, since this replaces $K$ by its complement.

Constancy on $A$ is equivalent to the **local test for every pair**
of passing schedules when $K$ is fixed. Every weak triple is realized
by some passing schedule, by symmetry and the nonempty unit family
in [the local menu count](LOCAL_MENUS.md). Any four-subset of $A$
can be split into two disjoint pairs and these can be combined with
the same point of $D$. Each order of the two resulting triples can
be chosen. Thus the test requires even intersection with every
four-subset of $A$. Comparing two subsets missing distinct sites
shows that the corresponding two membership bits of $K$ are equal.

This last equivalence concerns a local sufficient test. It does not
assert that the global circuit fails whenever the test fails.
