# Three self tests in the strip and one at its left endpoint

Use the hypotheses of [the partial-order argument](PARTIAL_ORDER.md), including
crossing. Take coordinates in the reflected frame of [the strip proof](FIXED_STRIP.md).
For each measured check below impose the [distinct-face timing rule](ROW_TIMING.md)
on each different full octagon meeting it. In particular a constant direction on each
such ordered pair of faces suffices. The ordinary replacements of weight-four
gadgets still work by crossing.

For the self-overlap of a boundary block, use the test in the partial-order argument
only for pairs of weak unit triples $U,V$ whose XOR appears in the following list.
Hexadecimal masks use bit $i$ for local index $i$.

| Block | Required $U\oplus V$ |
|---|---|
| $F_i$ with $1\le i<L$ | `17`, `47`, `53` |
| $F_0$ | `53` |

More precisely, for each pair of adjacent rounds and each listed XOR require
$|K_t\cap U|\bmod 2\ge |K_{t+1}\cap V|\bmod 2$ whenever the two rounds can supply
the respective triples at cost one up to complement. Here $K_t$ denotes the
sites at which the full block's $X$ CNOT precedes its $Z$ CNOT.
For constant $K_t=K$, it suffices that $K$ have even intersection with the listed
masks. Exchange the roles of $X$ and $Z$ for the other memory basis.

The tracked rows are those of the strip proof, together with
$S_0,H_0,B_{L-1}$ and $S_{F_0}$. The last symbol denotes the northeast square of
$F_0$ at $(0,L-1)$, distinct from the squares at the hypotenuse.
The extra row contacts in the following table specify where the distinct-face rule
is used. The $I_0$ entry applies only for $L\ge2$.

| Measured check | Full source | Local source indices |
|---|---|---|
| $S_0$ | $F_0$ | $2,4$ |
| $H_0$ | $F_0$ | $4,6$ |
| $B_{L-1}$ | $F_0$ | $0,2$ |
| $S_{F_0}$ | $F_0$ | $0,1$ |
| $S_{F_0}$ | $I_0$ | $2,4$ |

Under these assumptions the distance is $d$. The first part of the proof gives a
three-mask rule also at $F_0$, requiring just $S_0,H_0$ beyond the original
tracked rows. The second part uses the two remaining measured checks to reduce
the left endpoint to one mask. The argument also applies at $L=1$.

## Three masks

Use [the explicit strip potential](fixed_order.pdf) with two changes.
Keep the symbols $l,r,t,p,B,U,\sigma,h$ of that argument. Put
$$
 N=[p>0,\ (l=0000\ \text{or}\ (t=1,B=1,k=1))],\qquad P=2B+U-N,
$$
$$
 Q=\sigma\left([z_3=z_5=z_7=0]-(1+h)[r=1111]\right).
$$
Thus the negative correction at $l=0000$ is available for either value of $t$.
The positive correction in the middle ignores $z_1$.

On $F$, if $E=0$, the argument excluding a positive $Q$ used only
$b=|v\cap\{3,5,7\}|=0$, so it still holds. If $E<0$ the two weak triples
have the same point in $\{3,5,7\}$ and disjoint pairs in $A=\{0,1,2,4,6\}$.
The XOR is $A$ minus a single label. The omitted label is the unique element
of $A$ present in $v$, since $|v\cap A|=1$ and $v$ contains $3,5,7$.
If $l=0000$, the term $N$ now pays whenever $p>0$. If $p=0$ the active
left test supplies a singleton charge instead. Thus the self charge is needed
only when $B=1,k=1$. The missing point then lies in $\{2,4,6\}$, giving
exactly the three masks listed. As in the partial-order argument, if the actual
cost on $F$ exceeds the repriced two, one unit of its surplus may replace the
self charge.

On $I$ the only new case to justify is $l'=0000$, $p'>0$ with either value
of $t'$. Retain the normalization of each pulse at bit 7, so the aggregate
$q$ satisfies $q_5=q_7=0$ and $q_6=Z_6$. We have
$$
 E\ge w-J,\qquad J=|q\cap C|-q_2-q_4-q_6,\qquad C=\{0,1,3,5\}.
$$
If $j=0$, every pulse avoids bit 6, giving $Z_6=0$. Both hypotenuse bits
are zero and $p'>0$ requires $\sigma=1$. Thus $Q=1$, which suffices.
If $j=1$, at least one pulse sets bit 6. We show $w>J$.

* At cost one the only units with bit 6 set are the singleton 6 and the
  complement of 7. Only the former has $q_5=0$, and it gives $J=-1$.
* At cost two and $q_6=1$, equality or worse requires
  $q=(C\setminus\{5\})\cup\{6\}$, a critical four-set of toll four.
  At cost two and $q_6=0$ both units must set bit 6. They are identical
  since $q_5=0$, giving $J=0$.
* At cost three we need check only $q=C\setminus\{5\}$. At least two
  pulses must set bit 6, one of them a unit. Removing either possible
  unit leaves a critical four-set of toll four, exceeding the remaining
  budget of two.
* Higher costs exceed $J$ automatically.

The right end is unchanged. At the left end write $x$ for the spin of
$B_{L-1}$ and $u,v$ for the two bit values on $H_0$. With
$n=1\oplus u\oplus v$ we have $l=(1-x,x\oplus n,u,v)$. The three sites
outside $F_0$ on $S_0,H_0$ have net ordinary data bits $x\oplus n,u,v$.
The first two can exempt $S_0$ and the latter two can exempt $H_0$.
Use incoming counts zero on unexempted checks, and choose zero or one
on exempted ones to avoid any charge. The only new negative potential
at the entrance needs $l=0000$, which gives $x=n=1,u=v=0$.
All three net bits are zero. Either both counts are zero or an ordinary
site was used with positive even multiplicity and its surplus pays the unit.
This proves the three-mask rule.

## One mask at the first block

We now dispense with the self test at $F_0$ for masks `17` and `47`,
which omit labels 6 and 4 respectively. A possible missing unit in the
first inequality requires $E<0$, $B=1,k=1$ and $h=0$. Here $t=0$ at the
left endpoint. We can assume that the true cost on $F_0$ is two. Thus no
ordinary point occurs on $F_0$ and precisely two unit weak triples supply
the conflicting pair. The variables satisfy
$$
 x=m=n=0,\qquad u+v=1,\qquad l=(1,0,u,v),\qquad r=1111.
$$
The additional rows below are used only for this single possible missing
unit. Whenever a needed exterior site has net bit zero but positive even
multiplicity, use one surplus unit instead. This does not compete with
the previous entrance correction, which requires $l=0000$.

The other two sites of the real leg $B_{L-1}$ beyond its contact with
$F_0$ have indices 3 and 6. At index 3 both incidence bits are one,
since $m=x=0$. At index 6 both are zero, since $x=n=0$.
Thus neither needs an exterior exemption. If labels 0 and 2 occur in
different triples, $B_{L-1}$ sees a single active source and pays the
missing unit. It remains to consider triples with labels 0 and 2 together.

* If 6 is omitted, labels 2 and 4 are in different triples. The left
  square $S_0$ is unexempted since $u=0$ and $x\oplus n=0$.
  Its existing left charge already pays the unit.
* If 4 is omitted, labels 0 and 1 are in different triples. Use
  $S_{F_0}$. Besides its two contacts on $F_0$, one site is the index 3
  leg site just treated. The other pairs $I_0.2$ with $B_{L-2}.7$,
  using $I_0=A_0$ virtual and $B_{-1}$ the corner at $L=1$.
  The odd incidence bit is $1-m=1$. If the even incidence bit is zero,
  the qubit penalty is two. This pair is outside all charged chain
  prefixes and the right endpoint. Otherwise the net ordinary bit is
  zero. Unless $I_0$ is real and active on the pair $2,4$, the square
  has just one active source and supplies the unit.

In the remaining case there is a real $I_0$ with $Z_2=1$ active on
$2,4$. We use one extra unit in the second inequality of the hand proof.
Since $r=1111$, the aggregate on $I_0$ has $v_2=v_4=v_6=0$.
Normalize each pulse at bit 6. The assumption $h=0$ means no pulse sets
bit 4, so the activity on $2,4$ requires at least two pulses setting bit 2.
In the all-ones calculation of the hand proof,
$$
 E\ge w-J,\qquad J=v_2-v_7-c+2[c>0]\le1.
$$
Thus $E\ge2$ when $w\ge3$. At cost two both pulses must be unit
singletons at 2, as every other unit setting bit 2 also sets bit 4 in
this normalization. Then $J=0$ and again $E\ge2$. Only one unit was
needed at this interface since $h=0$ and $Q=-1$. This supplies the extra
unit for $F_0$ and completes the proof.
