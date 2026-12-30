# Exact criterion for static same-face precedence

Take the T6 memory circuit on the triangular 4.8.8 patch of odd
distance $d\ge5$, with $L=(d-3)/2$. Use fresh private flags, the
project's weight-four order and any passing local two-flag schedules
on the full octagons. The choices can change by block and by round.
Passing means $\kappa_f(E)\ge T_f(E)$ on all masks, for the local
table of [the chain bound](chain.tex).

For **each** check face $g$, prescribe an even subset $K_g$ of its
support. In each round at each site of $g$, the data CNOT of its $X$
check must precede that of its $Z$ check exactly on $K_g$. These sets
stay fixed across rounds. For two **distinct** faces impose the T6
crossing condition and keep each shared site's relative $X,Z$
precedence fixed across rounds. The fixed directions between distinct
faces are free choices in the universal quantifier below. The row
order, internal schedules and CNOT interleavings must obey the circuit
model. No additional precedence between disjoint operations is assumed.
The construction permits the project's same-order Hadamard-dual $Z$
gadget. A rule forcing the opposite data order would require a separate
necessity proof.

## Theorem

Use the [strip coordinates](FIXED_STRIP.md). Reflect across $x=y$ for
even $L$, including the label permutation $\rho(i)=i\mathbin{\mathrm{xor}}1$.
In this frame $F_i=(i,L-1-i)$ for $0\le i<L$. Write hexadecimal masks
with bit $j$ for local site $j$.

**Every** circuit with the prescribed $K_g$, for every positive number
of rounds and either memory basis, has distance $d$ **if and only if**
the following intersections all have even size.

| Face | Masks to intersect with its $K_g$ | Allowed even subsets |
|---|---|---:|
| $F_0$ | `53` | 64 |
| Each $F_i$ with $1\le i<L$ | `17`, `47`, `53` | 16 |
| Other full octagon | none | 128 |
| Weight-four face | none | 8 |

If any required parity fails, there exists a two-round circuit for
the prescribed vector of sets, with distance exactly $d-1$ in the
chosen memory basis. A bad parity need not spoil every realization
of these same-face orders. The construction can choose the
distinct-face directions and vary the local schedules across rounds.

Indeed on $F_i$ with $i\ge1$ the three parity conditions reduce to
$k_0=k_1$ and $k_2=k_4=k_6$, where $k_j=[j\in K_g]$. The number of
universally safe boundary vectors is $64\cdot16^{L-1}$. Including
all remaining same-face choices gives
$$
 64\cdot16^{L-1}\cdot128^{L(L-1)/2}\cdot8^{(L+1)(L+6)/2}.
$$
These counts concern vectors of even subsets only. They count neither
data permutations nor relative orders between different faces.

## Sufficiency

Use [the row timing proof](ROW_TIMING.md) for distinct contacts.
Each such overlap has at most two sites, so the crossing condition
gives a common direction on the overlap. Its constancy between rounds
implies the required monotonicity for either memory. Use the
[partial-order test](PARTIAL_ORDER.md) with the reduced list of
self tests and the additional endpoint rows of
[the three-shape proof](strip_three_shapes.md).
For each required conflict $U,V$ with $Y=U\oplus V$ the two
visible parities agree because $|K_g\cap Y|$ is even. Complementing
a pulse leaves its visible parity unchanged, since $K_g$ is even.
Exchanging memory bases complements each $K_g$, preserving the tests
since every $Y$ is even. This proves sufficiency.

## A witness for any failed test

Work in $Z$ memory and select one offending $F=F_i$ and mask $Y$.
Put $b=L-1-i$, $G=(i-1,b)$ and $S=S_{i+1}$, the square at $(i+1,b)$.
Thus $G$ is $I_{i-1}$ if $i>0$ and the real leg $B_{L-1}$ otherwise.
Define the triples $U=\mathtt{0b}=\{0,1,3\}$ and $V=U\oplus Y$.

### A logical with a marked external point

We need a weight-$d$ logical formed by $Y$ on $F$ and a disjoint set
$D$ of $d-4$ ordinary points, including a marked point $q_*\in G$.
The seeds below give the external points in strip coordinates.
Their openings on the infinite tiling, in the notation of the
[chain appendix](chain.tex), follow by substituting the vertex offsets.

| Initial $F$ | $Y$ | $D$ | Open faces |
|---|---|---|---|
| $(0,0)$ | `53` | $(8,-5)$ | $A_0,B_1,S_{1,1}$ |
| $(1,0)$ | `17` | $(5,-2),(2,-5),(-5,-12)$ | $A_1,B_0,S_{1,2}$ |
| $(1,0)$ | `47` | $(5,-2),(2,-5),(-5,-8)$ | $A_1,B_0,S_{2,1}$ |
| $(1,0)$ | `53` | $(5,-2),(2,-5),(-2,-5)$ | $A_1,B_0,S_{2,1}$ |

The first seed is for $L=1$ in the standard frame. The other three
are for $L=2$ in the reflected frame.
Use the first seed at $i=0$ and the others at $i\ge1$. The first
listed point is $q_*$. Apply the first-coordinate growth of the
chain appendix until the anchor's first coordinate is $i$, followed
by $b$ second-coordinate steps. Each step translates the old points,
adds two outside the translated support and switches orientation.
In detail, for current openings $A_\alpha,B_\gamma$ a first-coordinate
step translates by $(-10,0)$ and adds $B_\gamma.6,B_\gamma.7$.
A second-coordinate step translates by $(0,-10)$ and adds
$A_\alpha.6,A_\alpha.7$. Both opening indices increase by one.
The anchor intersection stays $Y$ and the new openings are still
absent checks. The marked point translates to $G.2$ if $i>0$ and
$G.6$ if $i=0$. This gives the required logical at every position.

### Realizing the two pulses

Use placement `1DDD12DDDD2D` and the following data orders at $F$,
in both sectors of that round. An $X$ on the $X$ ancilla just after
zero-based event 4 toggles the complement of the indicated triple
and no flag. The two complements cancel in the aggregate.

| Triple | Local data order |
|---|---|
| `0b` | `01325467` |
| `1c` | `24305167` |
| `4c` | `26305417` |
| `58` | `46325017` |

These four orders pass $T_0$. Elsewhere repeat
`12DDD1DDDD2D` with order `06723145`, which passes both $T_1$ and
$T_3$. The accompanying verifier checks the local prices from all
suffix columns and both flag readouts. Reflection maps these choices
to the physical labels when required.

Write $p(W)=|K_F\cap W|\bmod 2$. Since $p(U)\ne p(V)$, execute
first the triple with $p=0$, then the one with $p=1$. In round one
the same-face measurement sees zero. In round two its previous
odd parity is cancelled by the visible parity one. No ordinary
point lies on $F$.

Execute the $X,Z$ pair for $F$ first in each round. Execute each
other face as its own $X,Z$ pair in a fixed order specified below.
Within each pair both copies have the same event list. Execute
the two corresponding CNOTs back to back in the order prescribed
by that face's $K_g$ at data sites. Flag CNOTs can use either
order. This works for **any** prescribed even masks on all faces.
Distinct face pairs run as units and have even intersections, so
all crossing and fixed-precedence conditions are met.

### The remaining faults

Among all checks other than $F$, the triple $U$ meets exactly
$G$ and $S$ oddly. Indeed the contacts of $F$ at pairs $0,2$
and $3,5$ contribute one each. Its other contacts at
$0,1$ and $1,3$ contribute two, and the remaining pairs contribute
zero. A virtual neighbor contributes no measurement. Complementing
$U$ makes no difference on these complete overlaps.

In both orders flip the $Z$ measurement of $S$ in round one.

* If $U$ is first, put $G$ last among the face pairs. At the
  round-one $Z$ CNOT of $G$ from $q_*$, apply
  $X_{q_*}X_{\mathrm{anc}}$ immediately after the gate. This is one
  allowed fault. It masks the odd measurement of $G$ and leaves
  the point $q_*$. At each other point of $D$ apply a data $X$
  immediately after its last round-one data CNOT. No other first
  measurement sees these data changes.
* If $V$ is first, put $G$ immediately after $F$. Apply data $X$
  after preparation at all points of $D$ except $q_*$. Apply
  $X_{q_*}$ alone immediately after its round-one $Z$ CNOT at $G$.
  Every face except $G$ therefore sees the entire correction on
  its support, including $F$ which is disjoint from $D$.
  The parity of $V\oplus D$ on any check is the parity of $U$,
  since $U\oplus V\oplus D$ is logical. Omitting $q_*$ at $G$
  corrects exactly its odd measurement.

Thus all first measurements are unchanged. By the second round
all of $D$ is present, and every check other than $F$ sees the
complete logical. The check on $F$ was handled above. All flags are
unchanged and the final readout error is the odd logical itself.
There are $2+(d-4)+1=d-1$ distinct faults.

For this construction the lower bound is also $d-1$. Every other
boundary block repeats a single passing schedule, so it has no
conflicting unit pair. Indeed two such neutral gadget faults in one
schedule would violate its one-round toll. The strip proof therefore
retains every required charge except possibly the single self charge
at $F$. Each row is charged at most once in that proof. Discarding
this one unit lowers the bound by at most one. This also bounds the
other sector from below. Hadamard duality applied to the construction
for the complemented masks gives a witness in $X$ memory if desired.

## Using the criterion

[timing_masks.py](timing_masks.py) accepts the distance, an octagon's
**physical** coordinates $(a,b)$ and an even X-first mask in the
project's original local labels. It handles reflection internally.
Run the following from the repository root.

~~~sh
python3 experiments/sweep/timing_masks.py 5 0 0 0x05 --replay
python3 experiments/sweep/timing_masks.py 7 0 1 0x09 --replay
python3 experiments/sweep/timing_masks.py 9 0 2 0x03
~~~

The first fails `0x53` and admits distance 4. The second tests `0x2b`,
`0x8b` and `0xa3`, fails `0xa3` and admits distance 6. The last
passes on the specified face. With all masks already known to be even,
testing one octagon costs a constant number of word operations and
testing the boundary costs $O(d)$. Checking a supplied list of **all**
masks for evenness can take $O(d^2)$. Optional `--replay` constructs a
full example circuit and a control for a failed test. Its cost includes
the whole patch. The example demonstrates existence only.

## Checks

Run the standalone [crossing_all_d.py](crossing_all_d.py) with
Python 3.10 or later. It constructs every gate of the two rounds,
propagates a Pauli frame, checks each measurement, each flag, the
readout syndrome and the logical parity. A control changes only the
target's same-face mask to all sites and exposes a flipped measurement.
The default tests both pulse orders at every allowed anchor and
shape through $d=11$. Option `--all-k` tests all 64 offending masks
per shape, a total of 1,408 witnesses and equally many controls
through $d=11$. Option `--stim` samples the ideal and injected circuits
using Stim. The seed and growth argument supplies the unbounded claim.
An [independent check](audit_static_K.py) uses the project's actual
vertex labels and compares another 1,990 witness and control pairs at
eight distances through 31. Run it with
`PYTHONPATH=. python3 experiments/sweep/audit_static_K.py` using the
project's Python environment.

[stim_detectors.py](stim_detectors.py) adds a detector for every
relevant check result, each fresh flag and every final syndrome bit,
and a logical parity observable. It uses a correlated Pauli of
probability one per fault location. It rejects nondeterministic ideal
detectors and checks the net detector and logical sign changes directly
from the Stim detector error model. A witness flips the logical sign
alone. Its control also flips the first measurement of the anchor.
Hadamard duality exchanges the memory preparations and measurements,
reverses CNOTs and exchanges $X$ and $Z$ errors. With `--all-k --max-d 21`
the [Duke run](results/tf-geometry-65280149.log) checked 7,488 witnesses
and 7,488 controls per basis, 29,952 signatures in total. The detector
calculation checks these specific faults. The lower bound on the
distance of the construction comes from the strip proof above.
