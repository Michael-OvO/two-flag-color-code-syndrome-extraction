# Certifying the exact minimum of a listed schedule

Let a data flip cost one. Each octagon permits at most one mask, at its schedule price. Write $D$ for **a certified lower bound** on the minimum with the same patch, all data flips, and the simultaneous per-octagon reference prices $T_f$ from `dd::profiles()`. The profile proof in `experiments/sweep/chain.tex` gives $D=d$ under its stated hypotheses. A separate full reference solve `dd::bounded(dd::Plan(g),g).distance` can also supply $D$. Compute this once per geometry. The single-block test on a particular schedule is insufficient to justify this input.

## Reduction of the schedule

A block and its complement have the same key because the whole octagon is a stabilizer of even weight. On each block, merge complementary prices and take the minimum over a mask and any ordinary data corrections, paying one per correction. The resulting price is the min-plus Hamming transform `dd::data_closure`. A solution at these prices expands into actual block masks plus data flips. Repeated flips cancel, so expansion cannot increase its cost. Conversely every old choice remains available at the same or a lower price. The minima therefore agree.

Drop a mask whenever ordinary data flips suffice at its price, or a strictly cheaper single-bit neighbour exists. The neighbour plus that data flip costs at most the original integer price. Repeating this replacement strictly decreases the block price until an available option remains. Thus an optimum of the full problem exists among the reduced moves. Both the unrestricted solver and the bound use this same reduced list.

## An attainable upper bound

Solve the decision diagram after retaining data sites with $x\ge -5$ or $y\ge -5$ and blocks whose eight sites are all retained. Unused moves are fixed to zero. Checks touched by retained moves are enforced as usual, and every untouched check has syndrome zero. Hence the restricted optimum $U$ is an upper bound on the full optimum. The solver needs no assumption about the shape of a full optimum.

## Excluding cheaper solutions

For a retained move in the **full** reduced list, assign a data flip reference price 1 and an octagon mask reference price $T_f(e)$. Denote its reduced schedule price by $c_m$, reference price by $r_m$, and slack by $s_m=2c_m-r_m$. Abort this certificate if any such slack is negative. A legal solution of price $C$ also defines a legal reference solution by using the identical masks and data flips. Consequently

$$
\sum_m s_m = 2C-\sum_m r_m \le 2C-D .
$$

Here and below sums for a solution run only over its selected moves. Compared with a candidate $C<U$, positive slack can therefore total at most $2C-D$. For the present implementation, decline the certificate if $2(U-1)-D>3$.

For every move form the binary vector

$$
v_m=(\ell_m,\ c_m\bmod 2,\ \sigma_m),
$$

where $\sigma_m$ is the full syndrome and $\ell_m$ is the parity coordinate obtained by XORing physical parity with the square syndromes. At zero syndrome the transformed coordinate agrees with physical parity. A solution must sum to $z_C=(1,C\bmod 2,0)$ over $\mathbb F_2$.

Pass to the quotient by the span of all $v_m$ with $s_m=0$. Sparse Gaussian elimination computes canonical images of the coordinates. In the quotient every zero-slack move disappears. Any legal solution therefore expresses the image of $z_C$ as a sum of images of positive-slack moves within the budget. The converse need not hold. We allow repeated moves and multiple moves on one octagon, so this search deliberately includes every legal solution and possibly extra ones.

For a nonempty residual target, choose any one of its set bits, preferably a bit with few incident moves. A representation must contain at least one move toggling that bit. Branch over all such moves, XOR its image into the residual, and subtract its positive slack from the budget. Induction on the budget proves completeness. A negative budget is impossible, an empty residual with nonnegative budget is possible, and a nonempty residual at budget zero is impossible.

Test only $C=U-1$ and $C=U-2$. Each is the largest smaller candidate of its parity, so its quotient target and budget cover every smaller nonnegative price of that parity. If both searches fail, no solution costs less than $U$, proving the restricted value exact. If slack is negative, the budget is too large, a quotient solution exists, or a resource cap is hit, the wrapper invokes the existing unrestricted exact solver. These cases imply no verdict by themselves.

