# Exact distance with changing schedules at d = 5

For general gate interleavings see [the adjacent-round formula](CHANGING_K.md).
The [all-distance argument](fixed_order.pdf) covers fixed subround order.

Use the memory experiment of Theorem T6, including its assumption on
allowed faults, with each round split into two complete subrounds. Allow
each round its own schedule from $V_5$ and either subround order. Keep
the standard private flags and weight-four gadgets. Write $X$ and $Z$
for the check types in temporal order.

For $Z$ memory, inspect every pair of successive $X$ subrounds with no
$Z$ subround between them. These pairs occur at boundaries of the form
$ZX$ followed by $XZ$. For each such pair, find the smallest sum of the
two neutral gadget costs of weak triples $A,B$ with $T_0(A\oplus B)=4$,
one supplied by the first schedule and one by the second. Either triple
may be replaced by its complement at its actual cost. Take the smallest
such sum $c$ across all these pairs, or $+\infty$ if there is none.

**The exact circuit distance for this particular ordered sequence is**

$$
d_{\mathrm{circ}}^X=\min(5,1+c).
$$

Exchange $X$ and $Z$ for the other memory basis. In particular, **if
the order stays $XZ$ or stays $ZX$, all 794,880 members of $V_5$ may
be mixed freely in every round**. The [smaller optimal menu](LOCAL_MENUS.md)
covers the stronger requirement that the order may also change.

## Proof

Work with $X$ parts of Pauli faults. Every $Z$ check outcome must
stay unchanged in an undetected history because successive differences
are detectors and $m_0=0$. Final detectors and the flipped observable
require the net readout error to have syndrome zero and odd parity.
All $X$ flags are individually detected in every round.

First suppose a fault set of size at most four has this effect. Apply
the single-fault decomposition of T6 to each $X$ gadget execution.
The residual masks of one execution add within that execution since
all its flags are private. Data-only columns can be set aside. Each
weight-four execution with zero flags can be replaced by ordinary
data errors of no greater cost modulo its even check. This replacement
also preserves the syndrome seen by **each** $Z$ subround since the
whole $X$ subround lies on one side of it. No such replacement inside
a partially overlapping $Z$ subround is required.

If the total gadget cost at the sole octagon covers the toll of the
aggregate mask there, the simultaneous bound gives weight at least
five. A deficit therefore occurs. Ignore zero and full masks, which
have zero syndrome and even parity separately. Every remaining execution
has positive cost covering its own toll. A deficit can only involve
two nontrivial executions with total cost two or three and weak triples
$A,B$ whose XOR is a critical four-set. Indeed the toll is at most
four. Every nontrivial unit contribution is a singleton or a weak
triple up to complement. A singleton changes the toll by at most one,
and three odd masks have odd XOR of toll at most three. For two masks
a unit triple and an even partner already cost at least three and
have odd XOR. This leaves exactly the claimed case. Equivalently see
the [local conflict criterion](LOCAL_MENUS.md).

Let $u=H\iota A$ and $v=H\iota B$, using either representative.
The remaining budget is at most two faults. The aggregate of $A,B$
has even parity, so there is exactly one ordinary point $q$ after
the above replacements, counting data points with multiplicity before
any further cancellations. If a two-fault weight-four execution supplies
that point modulo a check, it already exhausts the remaining budget.
Otherwise at most one additional fault remains with zero data effect
modulo checks. In particular the witness costs at least $1$ plus the
two local prices. Necessarily

$$
H e_q = u\oplus v.
$$

Each qubit of the distance-five patch touches at most three checks,
whereas each of the 30 weak triples has syndrome weight at least
three. These facts follow directly from the eight supports. The
syndrome weights $3,4,5,6,7$ have multiplicities $4,8,11,6,1$
respectively. Consequently

$$
|\operatorname{supp}(u)\cap\operatorname{supp}(v)|
=\tfrac12(|u|+|v|-|H e_q|)\ge 2.
$$

If a complete $Z$ subround lies between the two relevant $X$
executions, both of these common checks, and possibly more, see a
flip from the first triple. The point $q$ belongs to none of the
common checks. It cannot affect them even if its fault happens during
the intervening subround. This remains true for a fault on a data-to-
ancilla CNOT producing **both** $X_q$ and an ancilla $X$. The directly
affected check contains $q$, and every subsequent check to which
$X_q$ propagates also contains $q$. A data fault elsewhere has the
same incidence restriction. A weight-four replacement made above
applies only to a complete $X$ subround. Its discarded check contributes
no syndrome to the intervening measurements.

A fault with no data effect can change at most one $Z$ check outcome
there. A syndrome ancilla is a target of data and flag CNOTs, so an
ancilla $X$ cannot propagate to another check. An $X$ on a $Z$ flag
can reach only its own ancilla. Preparations and measurement flips
satisfy the same bound. Direct $X$-gadget realizations with the same
final mask have identical effects on every later $Z$ subround.
There is thus no way to silence two common checks. This proves that
the two $X$ executions must be adjacent and the witness costs at least
$1+c$.

Five final readout flips on a minimum logical always suffice. If
$c<4$, realize the two neutral masks in the chosen adjacent $X$
subrounds. The actual XOR is a critical four-set with either choice
of representatives. Complete it to a weight-five logical by one
point outside the octagon. Inject this data fault after the first
$X$-check CNOT on the point during the first of the two $X$ subrounds.
Its location is separate from the gadget faults. All $Z$ subrounds
see either no error or the complete logical, all $X$ flags stay
silent, and the observable flips. This attains $1+c$.

## Independent finite checks and examples

Run `python3 fixed_d5.py` using Python 3.10 or later. It uses the eight
literal supports, verifies the weight-four replacement and the list of
possible aggregate deficits, and checks all 45 conflicting unordered
pairs of weak triples. The intersection sizes $2,3,4,5,6$ occur
$2,13,18,10,2$ times. Each completing point lies outside the octagon.

For example, in $Z$ memory run $ZX$ then $XZ$. Use placement 235 with
order `03145267` in the first round. Inject $X$ on the octagon $X$
ancilla at suffix index 5, counted from zero, which gives mask
`0xf4`. Also inject the data fault just described on qubit 12 at
$(5,-12)$. Two choices for the second round attain both possible
distances below five.

| Placement | Order | Suffix indices | Mask | Circuit distance |
|---:|---|---|---|---:|
| 235 | `23405167` | 5 | `0xe3` | 3 |
| 21 | `05132476` | 6, 9 | `0x1c` | 4 |

A suffix of index $k>0$ is realized after event $k-1$. Placement 235 is
`1DDD12DDDD2D` and placement 21 is `12DD1DDDDD2D`. For the latter
choice the two flips of flag 2 cancel within the execution.
