# Additional cost bounds for schedules below threshold

Let $f$ range over blocks and $E$ over eight-bit masks. Assume the one-round
model with private flags and neutral weight-four checks. Let $w^*$ be the
minimum fault cost. For each block define

$$
\Delta_f=\max_E\bigl(T_f(E)-\kappa_f(E)\bigr)\ge0.
$$

The simultaneous bound and the single-block witnesses imply

$$
d-\sum_f\Delta_f\ \le\ w^*\ \le\ d-\max_f\Delta_f.
$$

Indeed the lower bound replaces each actual toll by $T_f-\Delta_f$.
The upper bound takes the maximizing pattern on one block with largest
deficit. In particular, if at most one block violates its toll condition,
these formulas determine the exact optimum.

## A complementary lower bound for multiple failing blocks

Write $x$ for the ordinary data part after the local gadget choices. For any
admissible reduced solution, the simultaneous bound implies

$$
n=|x|+\sum_f T_f(E_f)\ge d,\qquad n\equiv d\pmod2.
$$

The parity holds because $T_f(E)\equiv |E|\pmod2$ and the final logical
has odd weight. Each toll belongs to $\{0,1,2,3,4\}$. Omit zero contributions
and define four positive integer prices

$$
c_k=\min\left(k,\min_{f,E:\ T_f(E)=k}\kappa_f(E)\right)
\qquad (k=1,2,3,4).
$$

An empty inner minimum means infinity. Each item of value $k$ costs at
least $c_k$, and the fallback price $k$ represents ordinary data faults.
The actual one-round model requires at least one fault for every nonzero
pattern and hence $1\le c_k\le k$. Let $F(n)$ be the minimum cost of
obtaining total value $n$ with unlimited items at these four prices. The
following bound is independent of the number of blocks after the prices
are known.

$$
w^*\ge\min(F(d),F(d+2)).
$$

To prove it, relax the physical problem to the four unlimited item types
and the two conditions on $n$. If $n\ge d+4$, remove any even item.
When all values are odd, replace a 3 by a 1, or remove two 1s if no 3
is present. These operations reduce $n$ without increasing cost and keep
the two conditions valid. Repeat until $n=d$ or $n=d+2$.

Choose $m$ minimizing $c_m/m$. Any collection of $m$ items other than $m$
contains a nonempty subcollection of value divisible by $m$. This follows
by comparing $m+1$ prefix sums modulo $m$. Replace those items by copies
of $m$ of equal total value at no greater cost. Repeating leaves at most
$m-1$ items other than $m$. Thus one can compute both minima by checking
at most twenty multisets of at most three exceptional items, filling each
remaining divisible value with the best type. This takes a constant number
of operations on $O(\log d)$-bit words. A uniform schedule needs only the
distinct local table types to construct the prices.

For arbitrary schedules, take the maximum of this lower bound and the
deficit lower bound above. Coincidence with the upper bound certifies the
exact answer. The relaxation discards geometry and may leave a gap.

## Test

Run `python3 toll_bounds.py`. The script compares against a dynamic program
over all nonnegative sums up to $4d_{\max}$, including every feasible
overshoot in that range. Positive prices and the all-data solution of
cost $d$ ensure this suffices. The test covers all 24 price tables and every
odd distance from 5 through 1001, giving 11,976 matches.
