# Exact schedule verification by sparse geometric separation

This algorithm computes the optimal weight for one schedule, or for a
different positive toll table at each octagon. It gives a worst-case bound
independent of how well a decision diagram compresses the frontier. The
Python implementation illustrates the recurrence at small distances. The
constants in the time bound are large.

## The optimization problem

Write $H$ for the check matrix of the triangular 4.8.8 patch $D_d$ and
$\iota_b E$ for local pattern $E$ embedded on octagon $b$. Each data
qubit has a binary variable of costs zero and one. Each octagon has one
variable with all 256 values $E\subseteq[8]$, of costs
$c_b(\varnothing)=0$ and $c_b(E)\in\mathbb Z_{>0}$ for all nonempty
$E$. The inputs need not be identical, symmetric, or subadditive. Let

$$
Y=X\oplus\bigoplus_b\iota_b E_b,\qquad
w^*=\min_{\substack{HY=0\\ |Y|\bmod 2=1}}
\left(|X|+\sum_b c_b(E_b)\right).
$$

Here $X$ is the mask of the selected data flips. Setting $c_b=\kappa_S$
recovers the minimum bad-set weight for a schedule $S$ under the model
of the repository, by Theorem T1 and the weight-four dominance lemma in
[the reduction](../../report/proof/03_reduction.tex). A local table with
zero cost on the full octagon can also be handled by first deleting that
choice. Its syndrome and parity are both zero. No other zero-cost actions
are needed in this result.

**Theorem.** On $D_d$, the value $w^*$ can be computed deterministically
in $2^{O(\sqrt d)}$ time and $O(d^2\log^2 d)$ working bits after reading
and capping the costs. Equivalently, for $n=\Theta(d^2)$ data qubits the
time is $2^{O(n^{1/4})}$. If the tables contain arbitrarily long binary
integers, add the input scanning time. The bound is for the abstract
algorithm with sparse local incidence lists.

**Proof.** A data-only logical of weight $d$ gives $w^*\le d$.
Every nonzero variable costs at least one, so a solution improving on
this upper bound occupies at most $d-1$ sites. Costs at least $d$
can be omitted when searching for a strict improvement. Put each data
variable at its qubit coordinate and each octagon variable at its center,
using the integer coordinates of [the family](../../twoflag/family.py).
All these sites are distinct. Every data qubit affected by a variable
is at Chebyshev distance at most 5 from its site. Every real check has
diameter at most 10. Thus sites influencing any one real check have
pairwise Chebyshev distance at most $\Delta=20$. The global parity bit
will be handled separately.

### A separator for an unknown support

Consider a set $U$ of available sites with an occupancy budget $m\ge5$.
Set $q=\max(2,\lceil m/5\rceil)$. Suppose a particular assignment
occupies between $q$ and $m$ sites. Take a smallest closed axis-aligned
integer square containing at least $q$ occupied sites. Its side length
$\ell$ is a coordinate difference and is at least one. Expand the square
on all four sides by the same integer $t$ from 0 through
$\lfloor(\ell-1)/2\rfloor$. The resulting closed square $I$ has side
$R=\ell+2t\le 2\ell-1$. Its lattice points can be covered by four squares
of side $\ell-1$, since each coordinate takes at most $2\ell$ integer
values. By minimality each smaller square has at most $q-1$ occupied
sites. Consequently $I$ contains at most $4(q-1)\le\lfloor4m/5\rfloor$
occupied sites and at least $q$. All sites outside $I$ together contain
at most $m-q\le\lfloor4m/5\rfloor$ occupied sites.

Let $S$ be the outer ring of width $\Delta$ immediately outside $I$.
For each occupied site, at most $\Delta$ choices of $t$ put that
site in the ring. Averaging over $\lceil\ell/2\rceil$ choices shows that
for some expansion the number of occupied ring sites is at most

$$
\frac{2\Delta m}{\ell}\le\frac{4\Delta m}{R}.
$$

Write $O$ for the sites outside both $I$ and $S$. No real check
depends on a variable in $I$ and a variable in $O$. If desired, ring
sites that share no real check with $I$ can be moved into $O$. The
same balance bounds hold because all sites outside $I$ together were
already bounded.

### The recurrence

Let $F(U,s,p,m)$ be the minimum cost to realize real syndrome $s$ and
parity $p$ using at most $m$ nonzero variables from $U$, with
infeasible value $+\infty$. The desired answer is

$$
\min\{d,F(U_{\rm all},0,1,d-1)\}.
$$

For $m\le4$ use direct enumeration. Otherwise first consider
$F(U,s,p,q-1)$. This handles assignments too small for the separator.
Then enumerate all candidate squares and expansions. A minimum square can
be anchored at the two coordinate minima of the $q$ enclosed sites.
Its side can be taken as the larger of their two coordinate spans.
The anchor coordinates, side length, and expansion therefore admit
polynomially many trials in $d$.

For each expanded square, set
$B=\min\{m-q,\lfloor4\Delta m/R\rfloor\}$. Enumerate assignments
$\sigma$ on the ring using $j\le B$ nonzero sites. All unselected ring
variables are fixed to zero. Subtract their contributions, by XOR, from the
target to obtain $(s',p')$. Reject if a nonzero syndrome bit has no
incident variable on either remaining side. Split $s'$ into $s_I,s_O$
according to which side can affect each check. Consider the candidate

$$
c(\sigma)+F(I,s_I,u,h)+F(O,s_O,p'\oplus u,m-j-h)
$$

for each $u\in\{0,1\}$ and each split with $h\ge q$ and both budgets in
$[0,\lfloor4m/5\rfloor]$. Return the minimum of the small-support branch
and all candidates.

The sum always combines assignments on disjoint variable sets. Each real
check and the parity requirement are satisfied, and at most $m$ sites
are occupied. Conversely an optimum with at least $q$ occupied sites
has a separating square as above. Its ring assignment is tried. Its two
occupied counts can be padded to budgets adding to $m-j$, since each
count is within the child bound, the inner one is at least $q$, and
$2\lfloor4m/5\rfloor\ge m$. Its inner parity is tried as well. Induction on
$m$ proves equality. In particular, the parity of a block value need not
equal the parity of its cost.

### Complexity

Let $A$ be the number of available ring sites. Lattice packing gives

$$
A\le(R+2\Delta+1)^2-(R+1)^2=O(R),\qquad AB=O(m).
$$

There are at most $\binom{255A+B}{B}$ assignments. Indeed, pad the
selected site-value pairs with a blank symbol to obtain a multiset of
size $B$ on at most $255A+1$ symbols. For positive integers $a,b$,
the binomial theorem and $\ln(1+x)\le\sqrt x$ for $x\ge0$ give

$$
\ln\binom{a+b}{b}
 \le a\ln(1+b/a)+b\ln(1+a/b)
 \le 2\sqrt{ab}.
$$

When $A$ or $B$ is zero there is a single assignment. Thus the number
of ring assignments is at most $\exp(O(\sqrt m))$. This estimate uses
the tradeoff between the length of a ring and the number of occupied
sites on it. Counting each selected position as an arbitrary index among
all $O(d^2)$ sites would introduce an unnecessary logarithmic factor in
the exponent.

Each node has $\operatorname{poly}(d)\exp(O(\sqrt m))$ work and at most
that many children, including all geometric trials, budget splits, and
the two recursive evaluations per candidate. Each child budget is at
most $4m/5$. Over a path of $O(\log d)$ levels the square roots of the
budgets sum to $O(\sqrt d)$. The polynomial factors together contribute
$\exp(O(\log^2 d))$, absorbed by the claimed bound. Enumerate ring
assignments in depth-first order with a mutable residual syndrome,
undoing each sparse XOR before proceeding to its sibling. Position lists,
local incidences, the current ring assignment, syndrome and counters take
$O(d^2\log d)$ bits per frame. Keeping just one active recursion path
gives $O(d^2\log^2 d)$ working bits. $\square$

The theorem concerns an exact algorithm for each finite input. It does
not establish equality of the valid sets at all distances.

### Streaming the recursion

A tighter space bound is possible if only the root value is needed. Assume
read-only access to the capped costs and generate the integer lattice of the
patch from $d$. For a shared schedule the cost table itself has constant
size. For arbitrary block tables, including their capped representation
would add $O(d^2\log d)$ bits.

Use the full geometric ring and enumerate anchors, side lengths and
expansions over the entire coordinate range. A site belongs to the current
$U$ iff it is a site of the patch and satisfies each ancestor's inside or
outside test. This takes a scan of the active path. Generate the sites in a
fixed order, choosing the next nonzero ring assignment by scanning from
the successor of the last chosen site. Per frame, store just the square,
the chosen side, the parity and budget parameters, the best cost so far,
the loop counters, and the chosen nonzero site-value pairs with enumeration
cursors. The number of pairs is at most
$\min(A,B)\le\sqrt{AB}=O(\sqrt m)$. An unrolled loop or a depth-first
enumerator with one cursor per chosen pair needs
$O((1+\sqrt m)\log d)$ bits. The small-support branch introduces no
boundary, and leaf assignments use at most four sites.

Here is why full syndrome vectors can be omitted. A check is active if
some site in the current $U$ can affect it. Checking activity requires
only a scan of sites and their choices. The target syndrome bit of an
active check is the XOR of the contributions to this check by the chosen
ring assignments at all ancestors. Indeed the root syndrome is zero.
A check active in a child was active in its parent, and the opposite child
cannot affect it. Thus its required value is the parent value XOR the
contribution from the current ring. This also proves the invariant when
taking the small-support branch, which contributes nothing. At a split,
scan all currently active checks that become inactive in both children.
For each, recompute the target from the path and require that the ring
meets it. This discharges each check precisely as it loses its last
available variables. At a leaf, enforce the recomputed values for all
remaining active checks. Parity is handled independently by the same
choice of $u$ as before.

The extra scans cost only a polynomial factor per trial. Since $m$ decays
geometrically along each active path, the sum of the frame sizes is
$O(\sqrt d\log d)$ auxiliary bits. The running time remains
$2^{O(\sqrt d)}$. This refinement applies to the abstract algorithm.
The Python demonstration materializes sites and syndrome masks.

## Reproduction

From the repository root, with the project Python environment active, run

```sh
PYTHONPATH=. python experiments/sweep/sparse_separator.py 7 34 06723145
PYTHONPATH=. python experiments/sweep/check_separator.py
```

The first command gives 7. The second compares eight actual schedules
with the original verifier at d = 5 and 7. It also compares different
positive tolls per block, with and without local pruning, against an
independent dense DP over the literal code tables. At d = 7 every case
uses the separator recurrence. The command-line implementation is an
algorithmic demonstration intended for small examples.

`Solver.run(d, tables, prune=False)` accepts one length-256 list of integer
costs for each octagon, indexed by its face name in `family.build(d).faces`.
The unpruned path combines duplicate keys by taking the minimum, omits
positive-cost zero keys, and omits choices that already cost at least d.
With pruning enabled, a choice E can additionally be discarded at the root
if a strictly cheaper choice A in that block plus ordinary data flips on
the symmetric difference costs no more. This replacement preserves the
key, repeated data flips cancel, and any chain of replacements strictly
decreases the local cost.

The prototype tests an unexpanded square only if it contains at least
$q$ available sites, with sites on both coordinate minima and at least
one opposite edge. One of the minimum squares for an optimal support
has these properties by anchoring it at the two coordinate minima.
For a fixed square it suffices to try $t=0$ and the expansions at which
a site enters the ring or the inner square. Between these events the
partition is constant and the earliest expansion permits the largest
ring occupancy. If the patch diameter is at most $4\Delta$, the trial
with $t=0$ permits every ring assignment within budget.

When $q=2$, try each possible closest occupied pair. Discard sites strictly
closer to an endpoint than the pair distance, and enumerate the two
endpoint choices explicitly. Equal keys cancel, so no optimum would pay
for such a pair. Subtract both costs from the strict cost bound and XOR
both keys into the target. The two sites stay charged to the inner budget,
leaving $h-2$ positions there. If the inner region is now empty the ring
moves entirely outside, and the remaining budget $m-2\le8$ permits
direct enumeration. This does not require all enumerated solutions to
use the trial pair as a closest pair. It suffices that each optimal
assignment is included in a trial for one of its actual closest pairs.

At any trial the current strict cost bound limits the total occupancy.
If the ring cost plus the number of still guaranteed inner sites reaches
the bound, the trial cannot improve the optimum being sought. This number
is $q$ normally and zero after explicitly committing the closest pair.
Direct enumeration branches on an unsatisfied target bit and removes
the chosen site. At least one selected choice must toggle that bit.

For readability the Python prototype stores materialized syndrome masks
as arbitrary-precision integers. Its peak working memory remains polynomial
but can exceed the sparse-list bound in the theorem. Python recursion limits
can also be reached on larger instances. The high-distance measurements of
the decision-diagram engine are separate from this demonstration.
