# Direct recovery of the spin representation

Use the coordinates in [the chain proof](../chain.tex), with $L=(d-3)/2$. Let $y$ be any
binary vector of zero syndrome. The following construction uses only the
face incidences and the fact that each pair of check rows, including equal
rows, has even overlap. It works for either parity of $y$.

Write the four values at $S_{ab}$ in the order

$$
y_0=U.0=V.5,\quad y_1=U.1=W.4,\quad
y_2=W.2=Z.7,\quad y_3=V.3=Z.6,
$$

where $U=(a,b)$, $V=(a-1,b)$, $W=(a,b-1)$ and $Z=(a-1,b-1)$.
These denote values of $y$ on shared sites. Addition below is binary.

## Recover the coefficients

1. For $s=0,\ldots,L$, traverse row $s-1$ from $B_s=(-1,s)$ to
   $A_s=(s,-1)$. Start at zero. For $a=0,\ldots,s$, put $b=s-a$ and set
   $x_W=x_V+y_0+y_1$ using $S_{ab}$. For even $s$, add the resulting
   $x_{A_s}$ to the entire row. This sets the virtual endpoint to zero
   and preserves each adjacent sum. For odd $s$ the initial $B_s$ is
   already virtual. Set all other virtual coefficients to zero, including
   $x_{-1,-1}$.
2. For $a+b=L$ set $x_U=x_Z+y_1+y_2$ using $S_{ab}$. Here $Z$ has row
   $L-2$ and was assigned in step 1 or is the virtual corner.
3. For every square set $\delta_{ab}=y_0+x_U+x_V$.

Add to $y$ the check rows with these coefficients and call the result
$r$. Every added row has zero syndrome and even weight. Thus $r$ has
zero syndrome and the same weight parity as $y$. Steps 1 and 3 make the
first two sites of every square zero. Its parity then gives
$r|_{S_{ab}}=(0,0,t_{ab},t_{ab})$. Step 2 gives $t_{ab}=0$ for $a+b=L$.

## Prove the residual is fixed

For $a+b\le L-2$, the octagon $(a,b)$ has zero values in slots
$0,1,4,5$. Slots $6,7$ both carry $t_{a+1,b+1}$. The check therefore
equates $t_{a,b+1}$ and $t_{a+1,b}$. This makes each row $s<L$ constant.
For even $s<L$ the right leg $B_s$ has values
$(t_{0,s},0,t_{0,s+1},t_{0,s+1})$ in slots $3,5,6,7$.
For odd $s<L$ the top leg $A_s$ has
$(t_{s,0},0,t_{s+1,0},t_{s+1,0})$ in slots $2,4,6,7$.
The actual leg check forces the row constant to vanish.

The remaining sites are the pairs $u_a,v_a$ at slots $2,3$ of
$H_a=(a,L-a)$ and one endpoint $e$. Each $H_a$ equates $u_a,v_a$.
For $0\le a<L$, slots $6,7$ of $(a,L-1-a)$ are $v_a,u_{a+1}$,
respectively. All its other slots are zero, so $v_a=u_{a+1}$.
For even $L$, the final leg $B_L$ equates $e=B_L.6$ with $u_0=B_L.7$.
For odd $L$, the final leg $A_L$ equates $e=A_L.7$ with $v_L=A_L.6$.
Hence the $d$ remaining sites are all equal to the original parity $p$.

Reversing the row additions gives, at every site with octagons $f,g$,

$$
 y_q=x_f+x_g+
 \begin{cases}
 \delta_{ab} & q\in S_{ab},\\
 p & q\text{ outside all squares}.
 \end{cases}
$$

For an odd logical $p=1$, which is the claimed spin representation.
The recovery uses $O(d^2)$ bit operations. Each octagon row needs only
its two neighboring rows, so coefficients can be streamed from
random-access input with $O(d)$ working bits and coordinate counters.

## Small boundary check and reproduction

For $d=5$ the rows in step 1 are $B_0,A_0$ and $B_1,(0,0),A_1$.
The virtual endpoints are $A_0$ and $B_1$. Step 2 sets both hypotenuse
coefficients using row $-1$. The only residual square below that row
of squares is $t_{00}$, forced to zero by $B_0$. The five remaining
values occur in the chain $u_0,v_0,u_1,v_1,e$, where $e=A_1.7$.
For $d=3$ the corner supplies $x_Z$ in step 2 and $B_0$ is the final leg.

Run `python3 reconstruct.py 101` with Python 3.10 or later. The script
independently eliminates the physical check matrix over the binary field.
It packs all kernel basis vectors into integer bit columns, executes the
recovery by XOR, performs the actual row additions and checks every
residual identity. All operations in recovery are linear, so testing the
basis covers every vector in each tested kernel. Elimination is only a
test oracle for the explicit recovery equations.
