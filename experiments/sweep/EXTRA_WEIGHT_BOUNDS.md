# Optional certificates for one shared schedule

The single header extra_weight_bounds.hpp builds against the existing project headers. It leaves the frontier recurrence unchanged. One shared context holds the geometry of three narrow strips and two logical-label assignments. Call the context concurrently with distinct schedule tables after constructing it once per distance.

~~~cpp
#include "extra_weight_bounds.hpp"

optional_bounds::Context bounds(g);
auto proof = bounds.try_exact(tolls, verified_profile_distance);
auto result = proof ? proof.result : dd::schedule_minimum(g,tolls);
~~~

Omit the second argument if a verified lower bound for the profile problem on this patch is unavailable. This disables the existing slack method. Run the fallback on every miss. The default-initialized result inside a miss has no meaning. Method numbers in the logs are 0 for a miss, 1 for independent chain bounds, 2 for logical labels, and 3 for the existing slack proof.

## Shared reduction and upper bounds

Merge complementary octagon patterns and apply the project's min-plus Hamming transform. Keep patterns with no cheaper one-bit neighbour. Pricing a closed pattern corresponds to choosing a physical block pattern plus ordinary data flips. Moving those flips into the data set can only reduce cost when duplicates cancel. Conversely the original block price is always available. Removing a pattern with a cheaper neighbour preserves the minimum, since integer prices ensure that the neighbour plus the differing data bit costs no more. Repeating the substitution terminates. The ordinary data flips already represent patterns priced at their minimum Hamming weight.

The first restricted solve retains sites with $x\ge-5$ or $y\ge-5$. Two optional wider solves use $y\ge-15$ alone or $x\ge-15$ alone. Each restricted problem keeps a block only when all eight sites remain. It keeps every incident check on the retained sites with the original logical coordinate. Setting all other moves to zero embeds any feasible restricted assignment into the full patch, so each finite restricted optimum gives a valid upper bound $U$. The wider solves are tried selectively. The exact solver is still needed when no proof closes the gap.

## Independent chain lower bounds

Use the octagon coordinates, spin representation, and $z$ variables of the spins lemma in experiments/sweep/chain.tex. Let $L=(d-3)/2$. A face in row $r$ has colour $c=r\bmod2$. Write $P_i(z)=(z_i,z_{i+2})$ and encode this pair as $2z_i+z_{i+2}$. For a phase $x$ and mask $e$ the local word is

$$
z=\operatorname{transform}(c,e\oplus255x,m,n),
$$

where $m,n$ are its NE and SW square phases. Missing squares have phase one. For blocks, the two complementary closed patterns already cover both choices of octagon phase. A data cost is the XOR of its incident $z$ bits. Keep the exact Hamming costs of all pairs internal to a chain. These pairs run from ports $P_{4+c}$ at colour $c$ to $P_{1-c}$ at the successor in the same chain.

There are two additional links across a neighbouring chain at each face of rows zero through $L$. Their predecessor has outgoing pair $u$ and this face has incoming pair $v=P_{1-c}(z)$. For any function $h_{r-1}$ on two bits with Lipschitz constant one in Hamming distance,

$$
\operatorname{dist}(u,v)\ge(2c-1)(h_{r-1}(v)-h_{r-1}(u)).
$$

This splits the cost into two independent face terms. The signed contribution to the current full block is

$$
 (2c-1)\left[h_{r-1}(P_{1-c}(z))+h_r(P_{5-c}(z))\right].
$$

At a terminal hypotenuse face only the first term remains. The code tests the Lipschitz condition explicitly. It uses the same functions for all rows of a parity except that the last transverse cut can have its own function. Different sets of functions yield separate valid lower bounds. Their maximum is still a lower bound.

The state at the beginning of a row is $(m,a,p)$, where $a$ is the predecessor's SW phase and $p$ is its outgoing chain pair. A full block choosing $n,z$ moves to $(a,n,P_{4+c}(z))$. Its cost is its closed mask price, the signed contribution above and $\operatorname{dist}(p,P_c(z))$. This next-state rule uses that after two steps each chain has moved by $(1,1)$. The final row requires $a=1$ and has a phase but no block mask. Thus each chain has a 16-state backward recurrence. At a given row all chains share this recurrence.

### Boundary terms

For the real leg indexed by $t$ let $c=t\bmod 2$, let $x$ be the leg phase, let $m$ be the first face's NE square phase, and let $n$ be the leg's SW square phase. Use the starting state $(m,n,P_{5-c}(z_{\rm leg}))$, where the leg word is $\operatorname{transform}(1-c,255x,1,n)$. The two individual leg sites cost $(x\oplus m)+(x\oplus n)$. Their indices on the leg are $3-c$ and $6+c$. The predecessor of a real leg supplies the following additional contribution from the virtual boundary. Pair arguments below are shown as two-bit strings.

* At $t=0$ the corner has cost $m$.
* For odd $t$ add $h_{t-2}(1,m)$.
* For positive even $t$ add $-h_{t-2}(0,1-m)$.

The last virtual start contributes $h_{L-1}(1,1)$ when $L$ is even and $-h_{L-1}(0,0)$ when $L$ is odd. These terms follow by substituting virtual octagon phase zero at their physical ports. The previous virtual start uses the same square phase $m$ as the first face on the current chain. Every full block is now counted once, every chain-internal data site is counted exactly, and every transverse site is bounded as a member of one pair. Summing the independent minima therefore gives a lower bound on every full solution.

For the fixed placement 723 and permutation 24567103, the successful functions are $h_r(a,b)=a$ for the interior and $h_{L-1}(a,b)=a+b$. The upper bound in this case uses the top strip $y\ge-15$. No placement identifiers occur in the algorithm.

## Logical labels and the equality search

Construct two covers $v=0,1$. At each site compute

$$
 b=1-\left\lfloor(x+y+5)/10\right\rfloor,\quad i=\left\lfloor(x-y)/10\right\rfloor,
$$
$$
 j_v=(-1)^b(b+1)-\left([x+y+5-10(1-b)\le 5]\oplus v\right).
$$

Each site toggles labels $i,j_v$ in cover $v$. Equal labels cancel. The implementation verifies on the actual patch that each cover has $d+1$ nonempty supports, all of odd weight and zero syndrome. By the rank and self-orthogonality argument of the spins lemma, each such support equals the all-ones vector plus a sum of check rows. It therefore has odd overlap with every odd zero-syndrome physical error. Every label in each cover must be toggled an odd number of times.

Each data move toggles at most two labels per cover. Check separately on every block and reduced mask that a move of price $p$ toggles at most $2p$ labels in each cover. A failed check prevents this certificate. Otherwise summing the charges proves $2C\ge d+1$ for every solution of cost $C$. If $U=(d+1)/2$ the value is exact.

If $U=(d+3)/2$, only equality in the lower bound needs to be excluded. Equality forces every selected move to toggle exactly $2p$ labels in each cover. No two selected moves may share a label within either cover. Keep only moves satisfying both equalities. Search for a zero syndrome while covering all labels exactly once, using at most one choice per owner. If an unsatisfied check exists then at least one remaining move must toggle it. Otherwise branch on an uncovered label. Try every compatible move that could supply this toggle, forbidding earlier alternatives in later branches at the same recursion level. Every completion contains a first such move in the branch order. The search is therefore complete unless its explicit budget is exhausted. Only exhaustive failure rules out equality. This argument covers placement 0 with permutation 01234567 at the tested distances congruent to three modulo four.

## Scope and checks

The chain recurrence takes linear work in $d$ per fixed potential tuple once the schedule table is available. Each strip has constant physical width. The explicit geometry and label validation require quadratic space and preprocessing. The equality search is budgeted, and its worst-case search tree can be exponential. The proofs certify individual answers only. A failed proof says nothing about validity. For placement 264 with permutation 31254067 the optional branch misses at $d=51$ with lower bound 39, and the unrestricted solver returns 50.

Build from the repository root. The [Duke audit](../../hpc/audit_extensions.sbatch) runs both drivers on one CPU.

~~~sh
c++ -std=c++20 -O3 -pthread experiments/sweep/check_identity.cpp -o /tmp/check-identity
/tmp/check-identity
c++ -std=c++20 -O3 -pthread experiments/sweep/check_extra.cpp -o /tmp/check-extra
/tmp/check-extra 0 11 21 31 35 51 101 151 201 301
/tmp/check-extra 500 5 7 9 11 13 15 17 31 35 51
~~~

The identity test samples 4,200 concrete assignments and checks 890,400 site incidences, including all endpoints, the exact difference between the original and separated costs, and the lower DP inequality. The random schedules driver compares all 500 seeded choices per distance through $d=17$ against the unrestricted solver. At larger distances it tests every successful certificate with the full frontier, trying both orders if needed. A double overflow is counted in `skipped` and excluded from `checked`. For every completed comparison the search must also reject a deliberately false lower bound of $w^*+1$.

For the six fixed examples, `setup` measures the shared context once per distance. `cost` measures only the certificate attempt, excluding geometry construction and the common profile verification. The optional `speed` ratio compares that attempt against the unrestricted solver. Use separate process timings to measure application speed.
