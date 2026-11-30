## 7. Structure at d = 11: the per-block conditions (C21, C22, C24) and $V_{11}=V_9$

Notation (report/proof, Section 07). For a weight-8 block $b$ of $D_d$ and $E\in\mathbb F_2^8$,
$\eta_d(E;b):=\mu_d(\mathrm{key}_b(E)+\lambda)$ is the least number of data faults that complete the hook pattern $E$
on block $b$ to a logical operator (the *danger profile*; values $\ge d$ are reported as $d$). Putting $E$ on one
block in Theorem T1 gives the necessary *single-block conditions*
$$\kappa_S(E)\ \ge\ d-\eta_d(E;b)\qquad\text{for all blocks } b \text{ and all } E. \tag{SB$_d$}$$
Let $\mathrm{SB}_d$ be the set of schedules satisfying all of them, and
$$m_d(E):=\min_b\eta_d(E;b)-(d-5),\qquad\text{so that}\qquad \mathrm{SB}_d=\{S:\ \kappa_S(E)\ge5-m_d(E)\ \ \forall E\}.$$
$V_d\subseteq\mathrm{SB}_d$ is proved (Theorem T1). The *oriented profile* of a block is the function
$\eta_d(\,\cdot\,;b)-(d-5)$ on $\mathbb F_2^8$ (no relabelling: the schedule acts on local indices).

**Fact 7.1 (danger profiles of $D_{11}$). VERIFIED BY COMPUTATION, two implementations.** All $10\times256$ values
$\eta_{11}(E;b)$ were computed by `kdp11` (C++, hash table + branching) and by `pyoracle.py` (numpy, sorted table +
breadth-first branching); the 2,560 values agree. The same Python code reproduces the repo's dense-table profiles for
$d=5,7,9$ (1 + 3 + 6 blocks), and `kdp11` does too (`checks11.py`).

| blocks of $D_{11}$ | histogram of $\eta_{11}$ over the 256 patterns |
|---|---|
| rows 2, 4, 6, 12, 13, 14 = oct$(a,b)$, $a+b\le2$ | $\{7:18,\ 8:80,\ 9:108,\ 10:48,\ 11:2\}$ |
| rows 19, 20, 21, 22 = oct$(a,b)$, $a+b=3$ | $\{7:10,\ 8:52,\ 9:116,\ 10:76,\ 11:2\}$ |

**Fact 7.2 (two block types, the same tolls: C22 at $d=11$). VERIFIED BY COMPUTATION.** Let
$\mu_{\rm bdry}:=\eta_5(\,\cdot\,;7)$ (the D5 octagon) and $\mu_{\rm int}:=\eta_7(\,\cdot\,;2)-2$ (the repo's two
reference profiles). For every block $b$ of $D_{11}$ there is a relabelling $\sigma_b\in S_8$ with
$\eta_{11}(\sigma_bF;b)-6=\mu_{\rm type}(F)$: type *interior* for the six blocks oct$(a,b)$, $a+b\le2$, and type
*boundary* for the four blocks oct$(a,b)$, $a+b=3$ (the octagons adjacent to the hypotenuse). No third type occurs,
and the required tolls $5-\mu_{\rm type}$ are those of $d=5,7,9$.

More precisely, exactly four oriented profiles occur for $d\le11$. Write $p_0:=\mu_{\rm bdry}$,
$p_1:=\mu_{\rm int}$, and let $\rho:=(1,0,3,2,5,4,7,6)$ be the reflection of the octagon in the diagonal of the
triangle (it swaps the local labels $0\leftrightarrow1$, $2\leftrightarrow3$, $4\leftrightarrow5$, $6\leftrightarrow7$).
Put $p_2:=p_0\circ\rho^{-1}$ and $p_3:=p_1\circ\rho^{-1}$ ($=p_i\circ\rho$, $\rho$ is an involution). Then

| | oct(0,0) | oct(0,1), oct(1,0) | oct(0,2), oct(1,1), oct(2,0) | oct$(a,b)$, $a+b=3$ |
|---|---|---|---|---|
| $D_5$ | $p_0$ | | | |
| $D_7$ | $p_1$ | $p_2$ | | |
| $D_9$ | $p_1$ | $p_3$ | $p_0$ | |
| $D_{11}$ | $p_1$ | $p_3$ | $p_1$ | $p_2$ |

i.e. a block is of boundary type iff it touches the hypotenuse ($a+b=t-2$), and its orientation is the standard one
($p_0$ resp. $p_1$) iff $a+b$ is even and the mirrored one ($p_2$ resp. $p_3$) iff $a+b$ is odd. ($\rho$ is the only
one of the 16 dihedral symmetries of the octagon with $p_3\circ\rho=p_1$.)

```
$ $PY structure11.py     (extract)
d=11: PyOracle profiles == kdp11 (C++) profiles for all 10 blocks (2560 values): True
D11 block row 2 ('oct', 0, 0): type ('interior', (0, 1, 2, 3, 4, 5, 6, 7))        ... rows 4, 6: ('interior', (0, 1, 3, 2, 5, 4, 6, 7))
D11 block row 12, 13, 14: ('interior', (0, 1, 2, 3, 4, 5, 6, 7));  rows 19, 20, 21, 22: ('boundary', (0, 1, 3, 2, 5, 4, 7, 6))
d=5: oriented profile ids [0]        (rows: {0: [7]})
d=7: oriented profile ids [1, 2]     (rows: {1: [2], 2: [4, 6]})
d=9: oriented profile ids [0, 1, 3]  (rows: {1: [2], 3: [4, 6], 0: [12, 13, 14]})
d=11: oriented profile ids [1, 2, 3] (rows: {1: [2, 12, 13, 14], 3: [4, 6], 2: [19, 20, 21, 22]})
```

**Lemma 7.3 (the interior profiles dominate). VERIFIED BY COMPUTATION (256 patterns).**
$\min(p_1,p_3)\le p_0$ and $\min(p_1,p_3)\le p_2$ pointwise. Consequently
$$m_9=\min(p_0,p_1,p_3)=\min(p_1,p_3)=\min(p_1,p_2,p_3)=m_{11},$$
whereas $m_7=\min(p_1,p_2)$ exceeds $\min(p_1,p_3)$ on exactly 4 patterns and $m_5=p_0$ exceeds $m_7$ on 54.
The function $m_\infty:=\min(p_1,p_3)$ takes the values $1,2,3,4,5$ on $28,92,98,36,2$ patterns and is invariant under
$\rho$.

```
$ $PY structure11.py     (extract)
  m_7 == m_5: False;  m_7 <= m_5 pointwise: True;  #E with m_7 < m_5: 54
  m_9 == m_7: False;  m_9 <= m_7 pointwise: True;  #E with m_9 < m_7: 4
  m_11 == m_9: True;  m_11 <= m_9 pointwise: True; #E with m_11 < m_9: 0
```

**Lemma 7.4 (lifting from $D_9$ to $D_{11}$). VERIFIED BY COMPUTATION ($6\times256$ patterns).** For the six octagons
common to $D_9$ and $D_{11}$ (the faces oct$(a,b)$, $a+b\le2$; rows 2, 4, 6, 12, 13, 14 in both codes, with the same
local order) and all $E$: $\eta_{11}(E;b)\le\eta_9(E;b)+2$, with equality for all 256 patterns on rows 2, 4, 6 and for
220 of 256 on rows 12, 13, 14.

**Corollary 7.5 ($V_{11}\subseteq V_9$). COMPUTER-ASSISTED PROOF** (the status of the repo's Cor. nest97; it does not
use the $d=11$ multi-block search). Let $S\in\mathcal S\setminus V_9$. By the repo's Fact singleblock for $d=9$
(exhaustive computation over $\mathcal S$) $S$ violates a single-block condition of $D_9$: $\kappa_S(E)+\eta_9(E;b)\le8$
for some block $b$ of $D_9$ and some $E$. By Lemma 7.4 (or by Lemma 7.3), $\kappa_S(E)+\eta_{11}(E;b')\le10$ for a block
$b'$ of $D_{11}$, and by Theorem T1 for $D_{11}$ this is a bad set of at most 10 faults. $\square$

What is **not** proved: a direct lifting of arbitrary (multi-block) bad sets from $D_9$ to $D_{11}$, i.e. a proof of
$V_{11}\subseteq V_9$ that does not go through the exhaustive $d=9$ fact. None of the $d=11$ counts in Section 6 relies
on Corollary 7.5: the sweep of Section 6.3 treats every one of the 38,465,280 schedules on its own.

**Fact 7.6 (per-block locality at $d=11$: C21). VERIFIED BY COMPUTATION.** On $\mathcal S$,
$\mathrm{SB}_{11}=V_{11}$: the 14,592 schedules passing all $10\times256$ single-block conditions (computed by A in C++
and by the Python script, identical lists) have no bad set of at most 10 faults of any shape (Methods A and B on all
of them; Section 6.1). Multi-block bad sets lower $w^*$ of invalid schedules (Section 6.4) but never decide validity.

**Theorem 7.7 ($V_{11}=V_9$). COMPUTER-ASSISTED.** On $\mathcal S$: $V_{11}=\mathrm{SB}_{11}=\mathrm{SB}_9=V_9$, and
$|V_{11}|=14{,}592$.

*Proof.* $\mathrm{SB}_{11}=\mathrm{SB}_9$ for every gadget whatsoever, because $m_{11}=m_9$ (Lemma 7.3; a finite exact
computation of 4,096 coset weights). $V_d\subseteq\mathrm{SB}_d$ by Theorem T1. $\mathrm{SB}_9\cap\mathcal S=V_9$ is the
repo's Fact singleblock, and $\mathrm{SB}_{11}\cap\mathcal S\subseteq V_{11}$ is Fact 7.6. $\square$

The only heavy ingredient is Fact 7.6 (no multi-block bad set of $\le10$ faults for 14,592 schedules, 10 blocks each).

**C24 (flag windows) and C23 (symmetries) at $d=11$.** Since $V_{11}=V_9$ as sets of schedules: the placements that
admit a valid order at $d=11$ are the same 128 placements as at $d=9$, each has one flag window starting in gap 0-1
and one ending in gap 7-8 (re-checked on the list: `placements with a D11-valid order: 128; ... True`); the
validity-preserving label group and its orbits are those of $d=9$ (order 32; $224\times64+8\times32$ orbits under
$\langle L_9,\text{reversal}\rangle$), and $\rho\in L_9$ because $m_\infty$ is $\rho$-invariant.

### 7.1 Why the histogram of Section 6.3 is the $d=9$ histogram shifted by two

For every schedule, $\min_{b,E}\kappa_S(E)+\eta_d(E;b)=(d-5)+\min_E(\kappa_S(E)+m_d(E))$. Since $m_{11}=m_9$, the
single-block minimum at $d=11$ equals the one at $d=9$ plus 2, schedule by schedule. (PROVED from Lemma 7.3.)
