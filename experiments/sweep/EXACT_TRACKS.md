# Exact frontier values from two binary tracks

Read [the strip certificate](STRIP_CERTIFICATE.md) first. This companion
proposes a stronger result than its lower bound. Run `python3 exact_tracks.py`.
The script imports `all_d_certificate.py` from the same directory and first
runs its lower-bound checks.

## Claim and scope

At an odd cut $j$ in the strip construction, consider the prefix of
generators already processed, starting from the high-$u$ end. Thus
individual data sites have $u(q)>j$ and full octagons have centre $u>j$.
All completed checks have zero syndrome. Prescribe arbitrary transformed
parity and arbitrary bits for the active checks at this cut.

The prefix minimum is exactly $\Phi_j$ whenever the condition $R=r$ on a
positive cut is met. A violation is unreachable. Negative cuts admit all
assignments. This holds for the block-dependent T9 tolls. Moreover there
is a minimizer using only individual data flips and at most one toll-one
triple per octagon, possibly represented by its complement.

The function `cut_value(L,j,bits)` implements the resulting formula directly.
Here $L=(d-3)/2$, $d\ge7$, $j$ is odd and $|j|<L$. The stream contains
transformed parity, then the hypotenuse half, then all other active face
bits in descending $v$, with the larger $u$ first within each row. The
function returns `None` for the forbidden right-half bit and raises on a
malformed bit stream. For example, cut $j=1$ of $d=7$ uses
$(p,H,A,B,D,R)$. The inputs $(0,0,0,0,0,0)$ and $(0,0,0,0,0,1)$ give
zero and `None` respectively.

Reading an odd row can be split into two bit transitions. At $A$, toggle
both tracks by $A$ and charge the resulting $s$. At $B$, toggle $r$ by $B$
and charge the resulting $r$. On an ordinary even row first toggle $s$ by
$C$, then toggle both tracks by $D$ and charge the prescribed sum. Thus
the ordered edge-valued decision diagram has width at most four finite
nodes per level, plus a rejecting terminal. A requested entry uses
$O(d)$ bit transitions, two track bits, and $O(\log d)$ bits for the
coordinate counters and total. The width claim concerns these complete
odd cuts and these tolls. Intermediate cuts inside a strip, arbitrary
perturbations, and general decoding problems have separate complexities.

## Verifying attainability of every output

For one strip, label a path by the full new-cut output. A path consists
of the selected generators and parity choices, subject to the internal
checks and input and output conditions of the lower-bound test. Each
path has slack $b+aH$. That test proves $b\ge0$ and $a\ge0$ separately.
Here the program minimizes $b+a$. A zero path therefore attains equality
for every value of $H$. The upper-bound pass restricts the mask list to
zero and the toll-one triples. This is a subset of the choices checked
for the lower bound.

Maintain the minimum $V(x)$ of partial slack $b+a$ at every register state
$x$, minimizing over all output prefixes. A row transition $x\to y$
of cost $c$ is tight when $V(x)+c=V'(y)$. Store for each destination and
emitted symbol the set of all tight sources. During the generator updates
these sets are combined by union on ties. The cell syndrome and transformed
parity remain in the register until the symbol is read. As a result,
merging ties at this stage preserves the emitted label.

For every permitted output prefix $w$ let $S_w$ be the set of states
reachable along tight transitions emitting $w$. Initialize the family of
sets with the singleton start state. Extend **each** current set by
**each** permitted next symbol. Its image is the set of destinations whose
tight sources intersect the set. Reject any empty image. Equal subsets
have identical allowed continuations and can be merged. At the right
half, the required output bit is the current new-cut track $r$. The
program checks that this bit is uniquely determined within a subset.
The first symbol includes new parity, recovered from the track that
the hypotenuse action left unchanged.

The augmented state is the whole minimum vector together with the family
of subsets, encoded as bit sets in sorted register order. For every strip
type and orientation run the same symbolic decomposition into a head,
an arbitrary number of repeated pairs and a tail. Check equality of the
whole augmented state after one and two repeated pairs. The six augmented
fixed points each have 448 finite register entries and 17 distinct subsets
with the triple restriction. Both tail checks and all finite cases end
in the singleton register at cost zero. Consequently, every permitted
output has a realization by a tight path of total slack zero.

Finally induct over strips. The initial cost is zero. The incoming
assignment of any tight realization can be supplied at exactly its old
potential by the induction hypothesis. Appending the realization gives
the selected new assignment at exactly its new potential. The strip
inequalities exclude any lower value, and the invariant at positive
cuts excludes any other assignment. This proves the claim.
