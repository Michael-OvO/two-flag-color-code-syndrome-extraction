# A finite geometry check for unbounded side length

Run `python3 -B -OO symbolic_geometry.py` from this directory. This
standard-library check uses [the face definitions](chain.tex) with
$L=(d-3)/2\ge1$. It verifies the geometric identities used to connect
the [chain state calculation](audit_chain.py) to the patch. Its 206
cases are regions in an unbounded integer lattice.

## Why the check terminates

Centre a coordinate chart at octagon $(a,b)$, possibly virtual. Write

$$
(A,B,C)=(a+1,b+1,L-a-b).
$$

Every real octagon has $A,B,C\ge0$. A real square has $A,B\ge1$ and
$C\ge0$. Its vertices touch only octagons at relative offsets in
$\{-1,0\}^2$, which keep all three coordinates nonnegative. At a
physical incidence of any real octagon the program checks that the
other octagon also has nonnegative coordinates. This covers every
physical site because the patch is the union of its actual faces.

Thus it suffices to cover nonnegative triples with $A+B+C\ge3$.
They specify $L=A+B+C-2$. Use the six classes

$$
0,\quad 1,\quad 2,\quad 3,\quad 4+2u,\quad 5+2u,\qquad u\ge0
$$

independently on each axis. Exactly ten triples of classes have sum
below three. In each of the remaining $216-10=206$ cases the program
uses the least value of each class. Translation by a fixed relative
offset $(r,s)$ adds $(r,s,-r-s)$ to the triple. The function `coords`
requires every translated unbounded class to have minimum at least
two. All queries about translated coordinates are therefore invariant
under increasing any free parameter. They use only parity, signs, and
comparisons with $-1,0,1$. The only query involving a sum of all three
coordinates after choosing a chart is the parity of $L+1$. All face
and square names compared for equality are **relative offsets**, so
these comparisons are exact. These facts justify the entire execution
on representatives by induction on its branch decisions.

## What is checked

* Residues modulo ten recover both octagons at a qubit and a unique
  potential square. Physical sites partition into the real squares,
  two sites per hypotenuse face and the exceptional leg endpoint.
  This agrees with the occupied layers in [the family generator](../../twoflag/family.py).
  Inclusion also gives equality by counting. Both descriptions have
  $4\binom{L+2}{2}+2(L+1)+1$ distinct sites.
* An actual octagon contains all its physical incidences. Its nonempty
  overlaps with every other actual check have size two. The four
  square links used by the row-independence argument are tested
  directly. Squares are disjoint by their residues. The two local
  indices at each site have opposite parity, as do the two rows,
  and exactly one index is in $\{0,1,6,7\}$.
* For $p=(a+b)\bmod2$, the chain advances by $(p,1-p)$ and the
  predecessor lies at $(p-1,-p)$. These maps are inverse between
  blocks or real legs and blocks or hypotenuse faces. Every step
  decreases $C$ by one, giving disjoint paths from legs to the
  hypotenuse. Each real leg has a virtual predecessor. Every step
  pair and the extra predecessor pair are checked by coordinates.
  A shared qubit would identify the same two octagons and the same
  directed step, since the row increases. The two slots used per
  step differ. The check also identifies the shared square between
  a predecessor and a successor, the forced initial phase, the
  leg outputs and the terminal bit relation. It covers paths with
  no intervening block.
* For every nonblock centre, enumerate the allowed spin and the
  bits on its incident squares, sharing the bit of each square.
  The signed incidence sum is verified to equal

$$
2x_f[f\text{ is a real leg}]
+2[B=0,C>0,A\text{ odd}]
-2[A=0,C>0,B\text{ odd}]
+[B=0,C\in\{0,1\},A\text{ odd}].
$$

Sum over the nonnegative triples at fixed $A+B+C=L+2$, giving zero
to virtual centres without physical incidences. The middle two terms
cancel under $A\leftrightarrow B$. In the final term exactly one
choice of $C$ makes $A=L+2-C$ odd. This gives the boundary contribution
$1+2\sum_{\rm leg}x_f$ for both parities of $L$.

This check complements the mathematical proof. Row independence,
the summation and path arguments, the local cost lemma and the
construction of sharp examples still use their stated mathematical
arguments. The program implements the layer rule independently and
does not verify the source code of the family generator.
