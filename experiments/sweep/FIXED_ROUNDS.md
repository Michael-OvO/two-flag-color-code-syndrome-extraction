# State-vector certificate for changing schedules at d = 5, 7 and 9

**Claim.** Under the T6 assumptions on the memory experiment, suppose
all rounds consist of two complete subrounds in the same order, $XZ$
or $ZX$. Allow every octagon in every round to use any two-flag schedule
passing its own [local toll](chain.tex), with the standard fixed
weight-four gadgets. In either memory basis the distance is $d$, for
$d=5,7,9$ and **every** number of rounds $R\ge1$. This permits the full
local passing sets of 794,880 boundary choices and 96,768 interior
choices, including schedules that cannot be used uniformly on a patch.
For $Z$ memory the argument only requires a complete $Z$ subround
between any two $X$ subrounds. For $X$ memory exchange the letters.

This is a finite fixed-point calculation in the length of the history.
For the extension to all odd $d\ge5$ see [the strip proof](fixed_order.pdf).
The [distance-five argument](FIXED_D5.md)
also gives exact distances when the subround order changes.

## States and transitions

Consider the $Z$ memory experiment. Project the faults to $X$ parts.
The measured $Z$ syndromes must each be unchanged because the detectors
compare consecutive outcomes starting from zero. All $X$ flags vanish
separately. The final readout error must have zero syndrome and odd
parity. Use the state

$$
s=(H x, |x|\bmod2)
$$

of the residual data error $x$. A cost vector is indexed by all binary
states. Truncate every cost at $d$, since only weights below $d$ can
refute the claim. Let $e$ be zero on the identity state and $d$ elsewhere.

### Between Z subrounds

The gap contains at most one $X$ subround. In each gap, including the
initial gap after data preparation and the last gap through readout,
give the adversary a complete $X$ subround and arbitrary individual
data flips. This includes a possibly empty gap. Let $A$ map an incoming
vector to the new minimum costs. For each block in turn allow one
of its masks $E$, adding the state of its data and paying $T_f(E)$.
The types are $T_0$ for $d=5$, $T_1,T_2,T_2$ for $d=7$, and
$T_1,T_3,T_3,T_0,T_0,T_0$ for $d=9$. At $d=9$ strengthen the two
interior types by charging two for any weak triple of the form
$C+C+D$ in [the local menu proof](LOCAL_MENUS.md), or its complement.
For $T_3$ reflect the labels first. These triples cannot have neutral
cost one in a passing interior gadget. All other tolls stay unchanged.
Then process the individual data flips at unit cost. Each step uses the
old array for all options of the same group, including doing nothing.
Multiple flips of the same datum need only their parity. Complementary
masks have the same state and toll, so one representative suffices.
Any mask costing at least its minimum weight up to complement can be
omitted, as the corresponding data flips are always available.

This transition is a relaxation. By the single-fault decomposition in
T6 a gadget execution supplies suffix columns and flag columns, or data
flips. Zero flags hold in each execution and its neutral cost covers
the prescribed toll. A weight-four execution can be replaced by ordinary
data flips up to an even stabilizer at no extra cost. Only the residual
syndrome and parity are needed because $Z$ subrounds are entirely
outside this gap.

### During a Z subround

A projected fault can give one data-qubit error on $q$, possibly
altering the current outcomes of checks touching $q$. This includes
the simultaneous data and syndrome-ancilla error from a single CNOT
fault. Allow arbitrary changes to **every** current outcome touching
$q$ in return for that one unit of cost. The data flip is retained
for all later layers. A fault with no data effect can change at most
one current check outcome. Syndrome ancillas are targets of their CNOTs
and an $X$ on a flag control can reach only its own syndrome ancilla.
Allow any individual outcome flip at unit cost.

Write $Q$ for the multiset of data errors in this subround, $h_Q$ for
the XOR of their states, and $M_Q$ for the union of their incident
checks. For incoming vector $V$ the relaxed transition $B$ takes the minimum of

$$
V(s)+|Q|+|\operatorname{supp}(s_{\rm syndrome})\setminus M_Q|
\quad\text{at output state}\quad s\oplus h_Q.
$$

Each initially nonzero syndrome bit outside the union requires an
additional measurement change. Inside the union any changes are free,
even for repeated faults whose data flips cancel. For $d=5,7$ the code enumerates
nondecreasing sequences of qubit indices, including repeats, and
all incoming states with $V(s)+|Q|< d$. Every omitted term has cost
at least the cap.

The independent program [fixed_rounds.cpp](fixed_rounds.cpp) uses the
literal face supports and constructs the tolls from the five-point
sets. It checks that each row has zero state. At $d=5,7$ it forms
$F=A(e)$ and exhaustively verifies $A(B(F))=F$ entry by entry.
This costs 97,224 and 338,459,799 trials respectively. All three
distances are also checked by the following method, which avoids
enumerating data-fault multisets.

## A cheaper check of the induction step

It suffices to find a vector $L$ satisfying the pointwise inequalities

$$
L\le F,\qquad L\le A(B(L)),\qquad L(0,1)=d.
$$

Both transitions are monotone. Thus $L$ is a lower bound after any
number of complete $Z$ subrounds, including the gap after the last one.
The actual experiment cannot cost less. The $d$ final readout flips
along a minimum logical supply the upper bound.

Define the additional cost required at the input of the next gap by

$$
E(t)=\max_z\{L(z)-F(z\oplus t)\}=d-A(d-L)(t).
$$

In fact $A$ convolves with the fixed cost array $F$ on the XOR group
using minimum and addition. The cap does not affect this equality since
$0\le L\le d$ and the zero change is free. Including ordinary data
flips in $A$ ensures that $F$, and hence $E$, changes by at most one
on XOR with the state of any individual datum. The desired inequality
$A(B(L))\ge L$ is equivalent to $B(L)(t)\ge E(t)$ for all $t$.

For every incoming state $s$, search for a violation. Start with
$h=s$, the set $U$ of nonzero syndrome rows in $s$, and $p=L(s)$.
Here $h$ tracks the provisional outgoing state, $U$ the old syndrome
rows still needing coverage, and $p$ the cost already paid.

* If $p\ge E(h)$, stop this branch. One further data fault can raise
  $E$ by at most one and costs one. Additional measurement changes
  only raise the cost.
* If $U$ is empty and $p<E(h)$, record a violation at $h$ of cost $p$.
* Otherwise choose the first row $i\in U$. Either pay one measurement
  error and remove $i$, or choose any datum $q$ on this row, pay one,
  XOR its state into $h$, and remove every row touching $q$ from $U$.

Every violating multiset has a path. At a pivot choose a still unused
member covering that row if one exists, otherwise the measurement change
is mandatory. Unused data faults when $U$ becomes empty can be dropped
since removing one of them saves one and lowers $E$ by at most one.
Conversely every recorded path realizes a cost at most $p$ under the
relaxation. A measurement error paid earlier may become unnecessary.
The recursion depth is bounded by the number of rows. A measurement
branch with $E(h)-p=1$ is skipped because its new cost reaches $E(h)$.

The initial trial uses $L=F$. At $d=9$ it records five outgoing states
with violations. Put their best recorded prices into a vector $J$,
using $d$ elsewhere. Retry with $L\leftarrow\min(L,A(J))$, which lowers
21 entries. The argument only needs that the new vector still satisfies
$L\le F$. The second pass verifies the induction inequality anew on
**all** 33,554,432 incoming states, and no violations remain.
The algorithm stores a constant number of arrays with $2^{1+\#\text{checks}}$
bytes each. This finite calculation grows exponentially in the number of
checks.

## Reproduction

From the directory containing the C++ source run

```sh
dir=$(mktemp -d)
c++ -std=c++20 -O3 fixed_rounds.cpp -o "$dir/fixed_rounds"
"$dir/fixed_rounds"
```

The expected output is

```text
d=5 states=512 consecutive=3 direct=97224
pass=1 visits=1032 violations=0 fixed=5
d=7 states=65536 consecutive=5 direct=338459799
pass=1 visits=124230 violations=0 fixed=7
d=9 states=33554432 consecutive=7
pass=1 visits=16884603 violations=5 lowered=21
pass=2 visits=16789098 violations=0 fixed=9
```

Here `fixed` is the inductively guaranteed odd zero-syndrome cost.
The negative control `consecutive` removes the whole intervening $Z$
subround and evaluates $A(F)$ at that same state. Its smaller answer
is a property of the relaxed model. Circuit witnesses are needed to
establish attainability in that case.
