# Fixed precedence on each shared qubit can lose distance

Use the two-round Z memory of T6 with the literal $D_5$ check order,
all checks, all individual X flags, and zero-based qubit, check, target
and event numbers. The examples use three schedules from $V_5$. Both have
circuit distance **4**. Both obey crossing in each round, and for each
triple (X check, Z check, shared data qubit) the order of its two CNOTs is
the same across the rounds.

The sufficient rule in [the timing argument](ROW_TIMING.md) asks for uniform
precedence across all shared sites of each relevant pair. The examples
violate this condition on exactly one pair.
They also change schedules between rounds. They leave intact the
fixed-schedule T6 theorem and the mixing theorem for $V_9$.

## Circuits

Run every weight-four X gadget first in ascending check order. Next run
the X and Z octagon gadgets, interleaved as specified below. Finish with
every weight-four Z gadget in ascending check order. Each octagon uses
the same schedule for its two sectors in a given round. Each flag is
fresh and private. Every weight-four gadget has order
$D_0 F D_1 D_2 F D_3$ in the listed support order.

| Round | Placement | Data order | X ancilla fault after event | Data suffix mask |
|---|---|---|---:|---|
| 1 in both examples | `1DDD12DDDD2D` | `34605127` | 4 | `a7` |
| 2 in example A | `1DDD12DDDD2D` | `01325467` | 4 | `f4` |
| 2 in example B | `1DDDDD12DD2D` | `45627103` | 6 | `0b` |

For each event number $k=0,\ldots,11$, perform both octagon CNOTs with
that number before advancing to $k+1$. In A, perform the X gadget's CNOT
first on local data labels 0 and 2 and on all flag events. In B, perform
it first exactly for event numbers 4, 6 and 9. For all other events do the
Z gadget's CNOT first. Thus A keeps the placement fixed. B keeps the
X versus Z event order fixed, even before resolving the data labels.

In both examples the X octagon CNOT precedes its Z counterpart exactly on
local data labels $K=\{0,2\}$. The other six data labels have Z first.
All distinct intersecting X and Z checks have X first everywhere.
All crossing counts are therefore 0 or 6.

## Four explicit faults

Apply an ancilla X after the specified X octagon event in each round.
Also, in round one, apply X to data qubit 4 after its CNOT with Z check 1,
and flip the measurement of Z check 5.

Both X ancilla faults come after the first flag closes and before the
second opens, so all flag bits stay zero. In round one, the Z octagon
sees only the bits of `a7` in $K$, whose number is two. In round two it
sees the five earlier flips on the octagon plus one new flip in $K$.
Thus both octagon readings are zero.

In the first Z weight-four subround the parity vector from `a7` on
checks 0 through 6 is $(0,0,1,0,0,1,0)$. The extra X on data 4 misses
check 1, which already interacted with that site, and cancels the flip
on check 2. The measurement fault cancels the flip on check 5.
The final data error is the XOR of both octagon masks and data qubit 4.

| Example | Local XOR | Global support | Intersections with checks 0 through 7 |
|---|---|---|---|
| A | `53` | $\{2,3,4,9,13\}$ | $(2,2,2,2,0,0,0,4)$ |
| B | `ac` | $\{4,5,6,10,14\}$ | $(0,2,2,0,0,2,2,4)$ |

Hence the second round's remaining checks and the final syndrome are
zero. Both differences $m_1\oplus m_0$, $m_2\oplus m_1$ and the comparison
$Hr\oplus m_2$ vanish. The readout parity flips.

## Exact distances and controls

[The standard-library check](crossing_counterexample.py) propagates all
single-fault X effects through the actual CNOTs. A preparation has at most
one X component, a CNOT has three nonzero X choices, and a Z measurement
can flip. Z components and X-measurement flips cannot change any detector
or the observable in this memory. Record all Z-check outcomes, all X-check
flags, the final syndrome and final parity. Vanishing check outcomes and
syndrome are equivalent to vanishing differences and readout comparisons
because $m_0=0$.

Let $C$ contain the single-fault effects including zero and $P=C\oplus C$
all pair XORs. For the target $g$ of a parity flip only, testing
$g\notin C\oplus P$ excludes all sets of at most three faults. Testing
$g\notin P\oplus P$ excludes all sets of at most four. Allowing repeated
locations in these exclusion checks is safe since every physical fault
set is included. Upper bounds come from the four explicit faults above
or from five readout flips on a logical.

The controls put the X CNOT first at every octagon event in both rounds.
Then the first-round Z octagon sees all five flips. No other change
is needed. The two controls have distance **5**.

| Circuit | Distinct effects including zero | Distinct pair XORs | Exact distance |
|---|---:|---:|---:|
| A | 184 | 14,955 | 4 |
| A control | 184 | 14,927 | 5 |
| B | 184 | 14,961 | 4 |
| B control | 184 | 14,930 | 5 |

Run from the repository root with Python 3.10 or later. The optional
Stim pass samples the four ideal circuits and their four injected
versions with the chosen faults applied at probability one.

```sh
python3 experiments/sweep/crossing_counterexample.py
python3 experiments/sweep/crossing_counterexample.py --stim
```

## Exact distance-five classification for a fixed self-overlap pattern

Let $F$ denote the octagon. Fix $K$ to be the set of its local data labels
at which the X CNOT precedes the Z CNOT. Crossing requires $|K|$ even.
On every pair of X and Z checks and every shared data qubit assume the
precedence on that qubit is unchanged across rounds. Impose the T6
crossing condition, and record each X-check flag separately as before.

**Theorem.** The following guarantee over *all* positive round counts
holds exactly when

$$
|K\cap\{0,1,4,6\}|\equiv0\pmod2.
$$

The guarantee is that every choice of schedules in $V_5$ and every
permitted interleaving with that $K$ has Z-memory distance 5. Here the
precedence on the other pairs is universally quantified, subject to
crossing and constancy across rounds. When the guarantee fails there is
a two-round example of distance 4. Particular schedules or extra timing
constraints may still give distance 5. For the dual memory exchange the
roles of X and Z. Complementing $K$ preserves the same parity test.

Thus 64 of the 128 even choices of $K$ are safe. Requiring the five
labels $C=\{0,1,2,4,6\}$ to have a common precedence is sufficient but
unnecessary. For example $K=\{0,1\}$ is safe.

### Reduction of a potential failure

Suppose at most four faults are silent and flip the logical observable.
Project each faulty location onto its X component. Use the following
disjoint accounting.

* Put X octagon suffixes and compensating flag flips in the execution
  where they occur. Each execution has a neutral pulse, the XOR of its
  local data parts. Let $c$ count all faults so assigned. A correlated
  X on control and target is a single suffix including the affected gate.
* Keep ordinary data flips as separate occurrences, including preparation
  and readout flips. Replace a neutral X weight-four gadget's suffixes
  and flag flips by ordinary points on the cheaper of its data mask and
  complement, at most as many as the faults replaced. Place each point at
  its original data CNOT. Replacing by the complement toggles all four
  positions. Every Z check sees an even number of these additional flips
  in the current round by crossing, and an even number in later rounds
  by even overlap. This replacement preserves the detector history up to
  changing the final data error by an even check row. Let $D$ count the
  resulting multiset of points.
* A Z gadget fault leaving data X at $q$ counts as just one ordinary
  point. It can also affect Z readings only on rows containing $q$,
  including its own row when the fault was correlated. A fault in a Z
  gadget with no data effect can change at most one Z outcome, since
  each flag couples to just its own ancilla and X on the target ancilla
  never spreads to data controls. Count those faults separately as $M$.

Thus $c+D+M\le4$. Let $v$ be the XOR of octagon pulses. The final error
up to stabilizers is an odd logical. The single-block bound gives
$5\le D+T_0(v)$, so $c<T_0(v)\le4$.

An execution with an empty or whole-block pulse can be ignored. The
latter changes no measured Z outcome even within that round by crossing.
At least two nontrivial executions are needed, since each schedule passes
$T_0$. With three, each costs one, so each mask is odd and their XOR has
toll at most three. This is impossible. With two, a unit mask is odd.
For $c=2$ the XOR is even, and for $c=3$ its toll must exceed three.
Consequently $T_0(v)=4$ in either case. Both masks are odd and of toll
one by the local condition, since neither costs more than two. A singleton
up to complement is impossible by the one-bit bound. Hence both give weak
triples $A,B$ up to complement, with $T_0(A\oplus B)=4$.

The final error has odd weight, so $D$ is odd since $v$ has even weight.
We have $c\ge2$ and $c+D+M\le4$, giving $D=1$. Its one point is outside
$F$ by even parity on $F$.

### Other rows force the unique critical mask

For each ordered pair $A,B$ count the number $g$ of weight-four rows
with odd overlap with both triples. Complementing either triple leaves
these parities unchanged. Each such row misses the ordinary point by
the zero final syndrome. On these rows the order relative to $F$ is
uniform across their two shared qubits, by crossing, and constant across
rounds by hypothesis. The first odd pulse must thus be observed before
the second reaches the row, either in its own round or in the following
round. Each such row needs a distinct measurement-only fault. Hence
$M\ge g$.

The weak triples consist of a pair from $C$ and a point from $\{3,5,7\}$.
A conflicting pair shares this last point and uses disjoint pairs in $C$.
There are $30\cdot3=90$ ordered pairs. The seven row contacts on $F$
in physical row order are the hexadecimal masks
`03,05,14,50,00,28,a0`. The counts obtained by testing the two overlap
parities against each contact are

| $A\oplus B$ | $g=1$ | $g=2$ | $g=3$ | $g=4$ | $g=5$ |
|---|---:|---:|---:|---:|---:|
| `17` | 0 | 4 | 6 | 6 | 2 |
| `47` | 0 | 8 | 8 | 2 | 0 |
| `53` | 4 | 2 | 8 | 4 | 0 |
| `55` | 0 | 4 | 6 | 6 | 2 |
| `56` | 0 | 8 | 8 | 2 | 0 |

Every row of the table sums to 18. Therefore $c=2$, $M=g=1$ and
$A\oplus B$ is `53`. The four possibilities are the two orders of
`0b,58` and of `83,d0`. No measurement-only fault is left on the Z octagon,
and the data point misses it. In the round of the first pulse its
Z reading requires $|K\cap A|$ even. In the round of the second pulse
the first is fully present and odd, so it requires $|K\cap B|$ odd.
These equations ignore pulse complementation since $|K|$ is even.
Hence $|K\cap\{0,1,4,6\}|$ must be odd. This proves the guarantee for
even intersection. Five readout flips on a logical always suffice.

### Constructions for all remaining choices

For odd intersection use the two schedules of example A. At each data
label put the X CNOT first exactly on $K$. Choose the order of the two
schedules so the first suffix has even overlap with $K$ and the second
has odd overlap. This is possible since their XOR is `53`. If this is
the original order, use the four faults of A unchanged. If reversed,
also exchange the measurement order of weight-four Z checks 1 and 2
in **both** rounds. Apply the first-round data-4 fault immediately after
its CNOT in Z check 2, before its CNOT in Z check 1. Keep the first-round
measurement flip on Z check 5. The new first pulse has odd contacts
exactly on checks 1 and 5 among the weight-four rows. The same point
and measurement now cancel these contacts. All other verification is
unchanged.

To verify the table and one explicit two-round circuit for each of the
128 masks, run the following command. The proof above supplies the
universal quantifier over histories.

```sh
python3 experiments/sweep/crossing_counterexample.py --all-k --stim
```
