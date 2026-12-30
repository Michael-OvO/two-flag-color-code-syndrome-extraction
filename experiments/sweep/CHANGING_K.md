# Exact distance for an arbitrarily timed circuit at d = 5

Use the literal $D_5$ indexing of [the fixed-pattern proof](CROSSING_COUNTEREXAMPLE.md).
Take $R\ge1$ noisy rounds of T6 with private flags, all individual X flags
detected, all Z-check differences from $m_0=0$, the final comparison to
the data syndrome and the final parity observable. Use the T6 Pauli and
measurement faults and the standard weight-four gadgets. The X octagon
has any schedule in $V_5$ in each round. The Z sector follows the dual
gadget rules. Require crossing in each round. The first result allows
the order on **every** shared site to change between rounds.

## A formula for a single prescribed circuit

Write $F$ for the octagon and $H$ for the check matrix. For a local mask
$A$ let $u(A)=H\iota_F A$. Let $v_t(A)$ be the eight-bit vector whose
entry at Z check $j$ counts modulo two the sites in $A$ at which the
X octagon CNOT precedes that check's CNOT in round $t$. Both vectors are
invariant under complementing $A$, by even overlap and crossing.

Let $p_t(A)$ be the minimum neutral cost of $A$ or its complement in
the X octagon of round $t$, using ancilla suffixes and flag flips.
Consider the 90 ordered pairs of weak triples $A,B$ such that
$T_0(A\oplus B)=4$. Each triple consists of two labels in
$\{0,1,2,4,6\}$ and one in $\{3,5,7\}$. The latter label is shared and
the two pairs are disjoint. The following table follows by taking the
XORs of columns of $H$. In each case $q$ is the unique physical qubit
outside $F$ with $H e_q=u(A\oplus B)$.

| $A\oplus B$ in hex | $q$ | Z checks containing $q$ |
|---|---:|---|
| `17` | 12 | 3 |
| `47` | 8 | 2, 3 |
| `53` | 4 | 1, 2 |
| `55` | 1 | 0 |
| `56` | 0 | 0, 1 |

For rounds $t,t+1$ list in chronological order the Z-check CNOTs on $q$.
Label each by its round and check. Let $S_t(q)$ contain the 16-bit
incidence vectors of all suffixes of this list, including the empty one.
Concatenate two eight-bit vectors using parentheses. Set

$$
w_t(A,B)=
\min_{s\in S_t(q)}
\operatorname{wt}\bigl((v_t(A),u(A)\oplus v_{t+1}(B))\oplus s\bigr).
$$

**Theorem.** For the given Z memory the exact distance is

$$
\min\left\{5,\quad
\min_{1\le t<R,\ A,B}
\bigl(p_t(A)+p_{t+1}(B)+1+w_t(A,B)\bigr)\right\}.
$$

The inner minimum ranges over the 90 pairs above and is infinite for
$R=1$. One pass takes $O(R)$ time and $O(1)$ auxiliary space, since all
local sizes are fixed. Exchange X and Z for the other memory basis.

### Proof

Suppose at most four faults are silent and flip the observable. Project
onto X components. Record each X octagon execution as a neutral data
pulse. A simultaneous ancilla and target error at a CNOT is the suffix
including that event. In particular it injects every data flip at its
own X data CNOT. Keep isolated data faults as ordinary points, counting
multiplicity. Replace each neutral X weight-four pulse by points on
the cheaper of its support and complement at the original data CNOTs.
This does not increase cost. Adding the full check in such a replacement
has zero visible parity in its own round by crossing, and zero syndrome
in later rounds. The weight-four cost bound and accounting are detailed
in [the fixed-pattern proof](CROSSING_COUNTEREXAMPLE.md).

A Z gadget fault leaving a data flip counts as one ordinary point. A
Z gadget fault without a data flip can affect at most one Z measurement,
since the ancilla is a target and its flag is private. Let $c$ count the
octagon pulse faults, $D$ the ordinary points and $M$ the latter
measurement-only faults. If $E$ is the total octagon mask, then

$$
 c+D+M\le4,\qquad 5\le D+T_0(E),\qquad c<T_0(E)\le4.
$$

The second inequality is the single-block bound. Empty and whole pulses
can be ignored, since their visibility and syndrome vanish. One nontrivial
pulse cannot have a deficit by the local passing criterion. Three would
all have unit cost, hence odd masks, so their XOR has toll at most three.
With two, at least one is a unit odd mask. For $c=2$ the aggregate has
even toll strictly above two. For $c=3$ its toll must exceed three.
In either case $T_0(E)=4$. Both masks are odd, their individual tolls
are one, and neither can be a singleton up to complement by the one-bit
bound on $T_0$. These give exactly the triples $A,B$ in the formula.

Odd final parity forces $D$ odd. Thus $D=1$ and $M\le1$. The unique
ordinary point misses $F$ by the final parity check on $F$, and its
syndrome fixes $q$ as in the table. In addition to $F$, the two triples
both meet at least one common weight-four check oddly. This follows
from the seven contacts `03,05,14,50,00,28,a0` on $F$, or from the
[90-pair table](CROSSING_COUNTEREXAMPLE.md). Neither common check contains
$q$. A round strictly between the two pulses would see both odd
overlaps in full and require at least two separate measurement changes.
Every Z reading must be zero because $m_0=0$. The pulses are therefore
in consecutive rounds.

Within these two rounds the two pulses alone give exactly
$(v_t(A),u(A)\oplus v_{t+1}(B))$. The single point on $q$ affects a suffix
of its listed Z contacts. This includes a data preparation or readout
flip, a weight-four replacement and a flip outside this time window.
For a fault on a data-to-ancilla Z CNOT, a data X alone starts the suffix
just after that gate. An X on both wires starts it at that gate, since
the extra target X toggles exactly the current check. Thus even the
correlated fault has the stated form and costs only one point.
Every remaining nonzero reading in the window needs a separate
measurement change. This proves the lower bound.

Conversely implement a minimizing pair using the neutral suffix and
flag costs, placing ancilla faults immediately before the corresponding
suffixes. A whole suffix can be omitted modulo complement. For a
nonempty suffix of Z contacts on $q$, put X on both wires immediately
after its first CNOT. For the empty suffix put X on $q$ alone after its
last CNOT in the window. These locations are disjoint from the octagon
faults. Flip each remaining nonzero Z measurement individually. All
earlier rounds are clean. The net data error has zero syndrome and
odd parity, so all later rounds and the final comparison are silent.
Five readout flips on a minimum logical are always available. This
proves equality.

## Exact guarantee for a sequence of octagon precedence masks

Now require the relative order of the X octagon and each **different**
Z check to stay fixed across rounds on their shared sites. Uniformity
on the two shared sites within each round already follows from crossing.
Let $K_t$ be the set of octagon labels where X precedes Z on the octagon
itself. Its size is even. Put $h_t(A)=|K_t\cap A|\bmod2$.

**Corollary.** For fixed $K_1,\ldots,K_R$, every allowed choice of
$V_5$ schedules and all remaining timings have Z-memory distance five
if and only if at every adjacent pair of rounds

$$
 h_t(A)\ge h_{t+1}(B)
 \quad\text{for both orders of }(\mathtt{0b},\mathtt{58})
 \text{ and }(\mathtt{83},\mathtt{d0}).
$$

A violation allows distance four. If the local X and Z octagon circuits
and their interleaving are prescribed, apply only those comparisons for
which $p_t(A)=p_{t+1}(B)=1$. This still quantifies over the remaining
weight-four timings. Use the theorem above if these are fixed too.

Indeed, every common odd weight-four check sees exactly one odd reading
from the two pulses, since its order is constant, and $q$ misses that
check. The 90-pair table leaves only the four ordered pairs above with
just one such check. The budget forces unit costs for both and leaves
no fault for the Z octagon. Its two readings are
$h_t(A)$ and $1\oplus h_{t+1}(B)$, both zero precisely on a violation.

For a violating pair run all X weight-four gadgets before the two
interleaved octagons, then the Z weight-four gadgets. Keep this outer
order throughout. When the octagon schedules are free, use placement
`1DDD12DDDD2D` and the following orders. Put the two sectors' CNOTs
at a given event number together, choosing X first on exactly $K_t$
among the data labels. An X ancilla fault after event 4, counting from
zero, gives the complement of the indicated triple with zero flags.

| Triple | Order | Odd weight-four contacts |
|---|---|---|
| `0b` | `01325467` | 1, 5 |
| `58` | `34605127` | 2, 5 |
| `83` | `01723465` | 1, 6 |
| `d0` | `46703125` | 2, 6 |

When the octagon circuits are prescribed, retain them and realize the
available unit pulses instead. Complementation does not affect visibility.
Put the one of Z checks 1 and 2 with even first-pulse contact first.
Apply X to $q=4$ just after its CNOT in that earlier check in round $t$.
Flip measurement 5 or 6 as indicated by the shared odd contact in that
round. All other measurements vanish as in the theorem. Other rounds
can be fault free. This proves the converse.

## Counting the guaranteed patterns

For both memory bases require constant relative order for the distinct
pairs relevant to each basis. The dual replaces $K_t$ by its complement
and hence reverses each inequality on odd triples. For both guarantees
all four comparisons must be equalities.

For a round define the state
$(a,b,e)=(h_t(\mathtt{0b}),h_t(\mathtt{83}),h_t(\mathtt{53}))$.
Every state contains 16 even masks since these three parities and the
whole-mask parity are independent. For the next state $(c,d,f)$, the
Z comparisons have the following equivalent form.

| $(e,f)$ | Required |
|---|---|
| 00 | $a\ge c,\ b\ge d$ |
| 01 | $a=b=1$ |
| 10 | $c=d=0$ |
| 11 | $c=1-a,\ d=1-b$ |

With no $e=1$ there are $(R+1)^2$ state paths. Otherwise the ones
form one contiguous run, since leaving it forces $a=b=0$ in the next
state and reentry requires $a=b=1$. All preceding states are $110$,
all subsequent states are $000$, and the first two bits alternate
within the run with four choices for its start. There are therefore
$(R+1)(3R+1)16^R$ guaranteed mask sequences for Z memory. For both
memories the next state must be $(a\oplus e,b\oplus e,e)$, giving
$8\cdot16^R$ sequences. For example alternating $K=\{0,2\}$ and its
complement guarantees both bases even though either constant choice
can fail in two rounds.

## Verification

Run with Python 3.10 or later from the repository root.

```sh
python3 experiments/sweep/check_timed_d5.py
python3 experiments/sweep/changing_k.py
```

[The linear scan](timed_d5.py) takes the octagon schedule and actual
CNOT times, assuming valid T6 rounds. [The independent comparison](check_timed_d5.py)
propagates every physical X fault column backwards through complete
gate lists, with all three X choices at each CNOT, then tests through
weight four by meet in the middle. Repeated effects from one location
combine to one allowed Pauli or identity. The 203 circuits include all
90 ordered conflicts, a unit plus cost-two example, timing reversals on
qubit 4 and reproducibly shuffled interleavings of up to four rounds.
The gate search gives 95 cases at distance three, 14 at four and 94 at
five. [The mask check](changing_k.py) verifies the four one-round
schedules, the detector contributions and all 16,384 adjacent pairs
of even masks. Of those, 5,376 guarantee Z and 2,048 guarantee both
bases. These are regression checks. The proof supplies generality in $R$.

## Repeating a timed period

For a nonempty iterable of timed `Round` objects, `distance(rounds)`
uses one pass and constant working space in $R$. The implementation
caches up to 1,024 schedule pairs without their timestamps. It computes
visibility and contact order from the actual adjacent rounds.
`repeated_distance(iter(period), repeats)` uses one pass through the
period and, for at least two copies, one last-to-first comparison.
This is exact for any positive repeat count, including $10^{12}$.

For example use placement `1DDD12DDDD2D` and the period $XZ$ with order
`12305467`, $ZX$ with `12305467`, $ZX$ with `03415267`. One copy has
distance five in both memory bases. Two copies have distance three in the
$Z$ memory because of the new join, and still five in the $X$ memory. (The
shorter period without the middle round has distance five only in the $Z$
memory. In the $X$ memory a single copy already has distance three.)
The gate-level test checks this join explicitly. This scan is specific
to $d=5$.
