## A weaker timing assumption

The [strip argument](FIXED_STRIP.md) extends to more interleavings
under the crossing condition of T6. For example any interleaving of
whole gadgets works when their relative order is repeated each round.
Their internal orders may still change, subject to the same local
passing tests.

For $Z$ memory use the tracked rows $g\in\{F_i,S_{i+1},H_{i+1}:0\le i<L\}$.
For each full $X$ octagon $f$ meeting such a $Z$ row $g$, require in
round $t$ that **all** shared data qubits have the same relative order of
these two CNOTs. Put $b_{t,fg}=1$ when the $X$ CNOT on each shared
qubit precedes its $Z$ CNOT, and zero when the opposite order holds.
Require $b_{t+1,fg}\le b_{t,fg}$. In particular constant order is sufficient.
For distinct faces the common direction within a round follows from
crossing, since they have at most two shared qubits. The only extra
within-round order conditions are for the full $F_i$ and its matching
$Z$ row. Weight-four gadgets need no extra condition.

To see this, account for ordinary points as in the strip proof and
consider a tracked row with none of them. Each non-data location
column in an $X$ pulse contributes its data at the corresponding $X$
data CNOTs. This includes the location obtained by projecting a
simultaneous ancilla and target error on such a gate to the suffix
including that gate. Thus the visible contribution of a pulse to a
measurement of $g$ in the same round is its mask restricted to the
shared sites where the $X$ CNOT came first. In every later round
the whole intersection contributes. A weight-four pulse whose
ordinary replacement misses $g$ has either empty intersection with
$g$ or the entire shared set. The latter is even by self-orthogonality,
and its visible portion in the same round is even by crossing.
This argument also covers two identical weight-four supports.

Write $a_{t,fg}$ for the parity of the intersection of the pulse at
$f$ with $g$ in round $t$. Let $\mu_{t,g}$ be the parity of direct
measurement changes from faults with no data on the $Z$ side. The
change of the check outcome equals

$$
\mu_{t,g}\ \oplus\!
\bigoplus_{f\text{ full},\ f\cap g\ne\emptyset}
\left(\bigoplus_{r<t}a_{r,fg}\ \oplus\ b_{t,fg}a_{t,fg}\right).
$$

If exactly one block is active, its first two toggles occur at rounds
$r<s$. Such a pair exists by final even syndrome on $g$. If $b_{r,fg}=1$,
the data contribution at $r$ is one. Otherwise $b_{s,fg}=0$, so the
data contribution at $s$ is one. Either way the row needs a
measurement change. This re-establishes exactly the charge used in
the strip proof. Every subsequent argument uses only aggregate
masks, the final ordinary multiset, and these row charges.

Exchange $X$ and $Z$ for $X$ memory. To guarantee both results, apply
the two sets of order conditions to their respective ordered pairs.
Constant relative directions for all pairs of overlapping $X,Z$ gadgets
are a simple common sufficient condition.
