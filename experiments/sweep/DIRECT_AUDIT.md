# Direct construction and audit of a T9 frontier

The constructor uses the standard library, Python 3.11 or later. It
implements the default high-to-low $u$ Plan, transformed parity first,
the unchanged T9 tables and any of the three move filters. The result
is the exact prefix DD after one whole item, assuming the strip and
exact-cut certificates.

Each call takes $L=(d-3)/2$ and the physical position of the last processed
item as $(U,V)=(x-y,-x-y)$. A data position represents a data flip, and
a full-octagon centre represents the entire block. The result's variables
start with `'p'` and continue with integer face labels $(u,v)$. The first
two node IDs are infinity and the constant zero terminal. Every other node
is a pair of outgoing (child ID, cost) edges for input bits zero and one.
The root is a single edge. `value(bits)` returns an integer or `None`.

```python
from direct_dd import construct
d = 10001
L = (d - 3) // 2
g = construct(L, (0, 0))
print(len(g.variables), len(g.nodes) - 2, g.width)
print(g.value([0] * len(g.variables)))
print(g.value([1] + [0] * (len(g.variables) - 1)))
print(g.value([int(f in {'p', (1, L), (0, L - 1)}) for f in g.variables]))
```

Expected first line is `10002 52500 7`, followed by `0`, `10001`, and
`1`. The last assignment comes from the already processed outside-square
site $(U,V)=(3,10L-3)$, touching the indicated two faces. The test
constructs one intermediate DD. It does not traverse the whole patch.

To process every item in order without retaining earlier diagrams use
`stream(L,mode)`. For example, `python3 direct_dd.py 7` reports 34 items,
550 finite nonterminal nodes summed across separate diagrams, peak width
8, and final odd value 7.

## Complexity

At each face, invert the fixed vertex offsets on its data sites to
enumerate all incident full octagons. A face is active exactly when
the current key lies between its earliest touch, inclusive, and latest
touch, exclusive. There are at most five potential slots per row. The
forward pass computes all normalized vectors for active target words.
The backward pass interns nodes on each bit level, using a separate
dictionary for each level. The closure in `POLYNOMIAL_WIDTH.md` bounds
both the number of states per row and the size of each dictionary by
constants. The caches have fixed capacity. Thus a specified diagram
takes $O(d)$ word operations and $O(d)$ working words. Sorting one
strip of $O(d)$ items at a time costs $O(d^2\log d)$ in total. Generating
all the separate diagrams takes $O(d^3)$ word operations.

That exponent is tight for separately writing full, unshared diagrams
without skipping finite levels. For each of the $\Theta(d)$ central odd
strips $|k|\le L/2-2$, take every odd $w$ with
$\max(|k|,|k-2|)\le w<L$. The three faces
$O(k,w),S(k-1,w),O(k-2,w)$ form a chain with data sites shared by
successive faces. The first has an already processed data site $u>k$.
The third has a future data site $u<k-2$. If none was active, neighboring
faces would have to agree on being entirely processed or entirely future,
a contradiction. Thus each of $\Theta(d)$ rows contributes at least
one active variable throughout this strip. Each strip also has
$\Omega(d)$ data items. The all-zero input follows a finite path through
every variable, giving $\Omega(d^3)$ nonterminal nodes summed over the
separate diagrams. This lower bound does not apply to shared storage,
a single query, or a calculation of only the final answer.

## Independent C++ comparison

From the repository root run

```sh
D=experiments/sweep
R="$D/strip_review"
dir=$(mktemp -d)
c++ -std=c++20 -O2 "$R/snapshot.cpp" -o "$dir/snapshot"
PYTHONPATH=".:$D" python3 "$R/verify_direct.py" "$dir/snapshot" 7 9 11 13 15 17 19 21
```

This comparison additionally uses NumPy and `twoflag.family`. It reconstructs
the schedule from the coordinates of each data site, computes active
variables from actual incidence and compares both programs' variables.
It translates every direct node to its exact C++ snapshot ID by checking
the two child IDs and edge costs, and finally checks both the root ID and
root cost. All three modes on these distances passed for all 3,420 diagrams.
This amounts to structural equality on 713,439,312 assignments, counted by
summing powers of two over the diagrams. No individual enumeration of all
those assignments was necessary. The comparison stores its reference
snapshots and the whole small Plan. Its memory usage is separate from
the streamed constructor's bound.
