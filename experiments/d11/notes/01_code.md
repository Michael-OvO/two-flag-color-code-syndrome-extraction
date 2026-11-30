## 1. The d = 11 code

### 1.1 The family (definition)

The repository's D3, D5, D7, D9 are truncations of one infinite pattern in the 4.8.8 tiling. Octagons are centred at
integer points, squares at half-integer points.

**Definition 1.1 (family).** For $k\ge0$ and $0\le j\le k$ let $\mathrm{sq}(k,j)$ be the square centred at
$(\tfrac12-j,\ \tfrac12-(k-j))$, with vertices $R,T,B,L$ (right, top, bottom, left). Qubits are the vertices of these
squares, in *layers*:

* layer $0$: $R,T,B,L$ of $\mathrm{sq}(0,0)$;
* layer $2k-1$ ($k\ge1$): $R,T$ of $\mathrm{sq}(k,0)$, then $R,T$ of $\mathrm{sq}(k,1)$, ..., $\mathrm{sq}(k,k)$ ($2k+2$ qubits);
* layer $2k$ ($k\ge1$): $B,L$ of $\mathrm{sq}(k,0)$, ..., $\mathrm{sq}(k,k)$ ($2k+2$ qubits).

For $d=2t+1$ the code $D_d$ has the layers $0,\dots,2t-2$ and the layer $2t-1$ with one corner qubit removed: $R$ of
$\mathrm{sq}(t,0)$ if $t$ is even, $T$ of $\mathrm{sq}(t,t)$ if $t$ is odd. Qubits are numbered layer by layer in the
order just given, so $n=4+2\sum_{k=1}^{t-1}(2k+2)+(2t+1)=(d^2+2d-1)/2$. The checks (each used as an X and as a Z check,
support listed in increasing qubit order) are

| face | condition | qubits |
|---|---|---|
| square $\mathrm{sq}(k,j)$ | $k\le t-1$ | $R,T,B,L$ of $\mathrm{sq}(k,j)$ |
| octagon $\mathrm{oct}(a,b)$, centre $(-a,-b)$ | $a,b\ge0$, $s:=a+b\le t-2$ | $B,L$ of $\mathrm{sq}(s,a)$; $T$ of $\mathrm{sq}(s{+}1,a)$; $R$ of $\mathrm{sq}(s{+}1,a{+}1)$; $L$ of $\mathrm{sq}(s{+}1,a)$; $B$ of $\mathrm{sq}(s{+}1,a{+}1)$; $R,T$ of $\mathrm{sq}(s{+}2,a{+}1)$ |
| right half-octagon $(1,-b)$ | $b$ even, $b\le t-1$ | $R,B$ of $\mathrm{sq}(b,0)$; $T,R$ of $\mathrm{sq}(b{+}1,0)$ |
| top half-octagon $(-a,1)$ | $a$ odd, $a\le t-1$ | $T,L$ of $\mathrm{sq}(a,a)$; $R,T$ of $\mathrm{sq}(a{+}1,a{+}1)$ |
| hypotenuse half-octagon $(-a,-b)$ | $a+b=t-1$ | the first four qubits of $\mathrm{oct}(a,b)$ |

The eight qubits of $\mathrm{oct}(a,b)$ are listed above in increasing qubit order; local index $i$ of a weight-8 check
is the $i$-th of them. Hence local indices $0,\dots,7$ sit at the same eight geometric positions of every octagon
(right-upper, top-right, right-lower, top-left, bottom-right, left-upper, bottom-left, left-lower), and the cyclic order
around the octagon is $(0,1,3,5,7,6,4,2)$, the repo's `OCTAGON_CYCLE`.

Counts: $t(t+1)/2$ squares, $t(t-1)/2$ octagons, $\lceil t/2\rceil$ right, $\lfloor t/2\rfloor$ top and $t$ hypotenuse
half-octagons: $r=(n-1)/2$ checks. For $d=11$: $n=71$, $r=35$ ($15+10+3+2+5$), ten weight-8 and 25 weight-4 checks,
$25+2\cdot10=45$ flags, so a fault column has $1+35+45=81$ bits.

**Row order of D11 (a convention, not a result).** The repo's row order is historical and not monotone in any
coordinate. D11 keeps the D9 order for the 24 faces D9 already has (its four hypotenuse half-octagons become the full
octagons in place, exactly as D7 $\to$ D9 did with rows 12, 13, 14) and appends the five squares $\mathrm{sq}(4,j)$, the right
half-octagon $(1,-4)$ and the five hypotenuse half-octagons. The qubit labels of D9's last layer shift by one in D11
(D9's qubits $40..48$ are D11's $41..49$), as they did from D5 to D7; D7 $\to$ D9 needed no shift because for odd $t$ the
removed qubit is the last one.

```
D11 rows (0-based):
 0 (0,1,2,3)   1 (0,2,4,5)   2 (2,3,5,6,9,10,14,15)   3 (4,5,8,9)   4 (8,9,13,14,19,20,26,27)   5 (6,7,10,11)
 6 (10,11,15,16,21,22,28,29)   7 (7,11,16,17)   8 (14,15,20,21)   9 (12,13,18,19)   10 (12,18,24,25)   11 (16,17,22,23)
 12 (18,19,25,26,33,34,42,43)   13 (20,21,27,28,35,36,44,45)   14 (22,23,29,30,37,38,46,47)
 15 (24,25,32,33)   16 (28,29,36,37)   17 (26,27,34,35)   18 (30,31,38,39)
 19 (32,33,41,42,51,52,62,63)   20 (36,37,45,46,55,56,66,67)   21 (34,35,43,44,53,54,64,65)   22 (38,39,47,48,57,58,68,69)
 23 (31,39,48,49)   24 (40,41,50,51)   25 (42,43,52,53)   26 (44,45,54,55)   27 (46,47,56,57)   28 (48,49,58,59)
 29 (40,50,60,61)   30 (50,51,61,62)   31 (52,53,63,64)   32 (54,55,65,66)   33 (56,57,67,68)   34 (58,59,69,70)
weight-8 rows (blocks 0..9): 2, 4, 6, 12, 13, 14, 19, 20, 21, 22
  = oct(0,0), oct(0,1), oct(1,0), oct(0,2), oct(1,1), oct(2,0), oct(0,3), oct(2,1), oct(1,2), oct(3,0)
```

**Proposition 1.2 (the choices do not matter). PROVED.** Whether a schedule is valid at $D_{11}$, and its minimum
bad weight, do not depend on (i) the order of the rows, (ii) the listed order of the four qubits of a weight-4 check.
They do depend on the listed order of a weight-8 check, which is fixed by Definition 1.1.

*Proof.* (i) Permuting rows permutes the syndrome bits and the flag labels, a bijection of fault sets that preserves
"zero syndrome, zero flags, odd parity". (ii) By Theorem T1 (which holds for $D_{11}$, Section 2), $w^*(S)$ is a
function of $\kappa_S$, of the block keys and of $\mu_{11}$ only; the weight-4 gadgets enter only through Lemma w4
($M_d=\mu_d$), whose proof uses the inequality $\kappa_4(E)\ge\min(|E|,4-|E|)$. The right-hand side is invariant under
permutations of the four positions, so the inequality, and with it Lemma w4, holds for every assignment of the four
qubits to the positions $d_0,\dots,d_3$ of the gadget. $\square$

### 1.2 Validation

**Fact 1.3 (the generator reproduces the repo). VERIFIED BY COMPUTATION.** Definition 1.1 gives exactly the repo's
supports for $d=3,5,7,9$ (as sets of rows; for $d=9$ also in the repo's row order).

```
$ cd work && PYTHONPATH=../tree $PY gen488.py ../tree
d=3: n=7 (repo 7), faces=3 (repo 3), supports identical as a set of rows: True
d=5: n=17 (repo 17), faces=8 (repo 8), supports identical as a set of rows: True
d=7: n=31 (repo 31), faces=15 (repo 15), supports identical as a set of rows: True
d=9: n=49 (repo 49), faces=24 (repo 24), supports identical as a set of rows: True
D9_ORDER reproduces the repo's D9 rows in order: True
d=11: n=71, rows=35, weight-8 rows=[2, 4, 6, 12, 13, 14, 19, 20, 21, 22]
```
(`$PY` = `/Users/michael/Documents/Github/two-flag-color-code-syndrome-extraction/.venv/bin/python`.) The three C++ tools
carry the D11 supports as a literal; `./kdp11 --distance 11 --dump-code | cmp - d11_code.txt` is silent (identical to
the generator's output).

**Proposition 1.4 ($D_{11}$ is a self-dual CSS code $[[71,1,11]]$). VERIFIED BY COMPUTATION (three exact methods for the
distance).** The 35 supports have even weight and pairwise even overlaps, $n=71$ is odd, $\operatorname{rank}H=35$, so
$k=71-70=1$, $\ker H=\operatorname{row}(H)\oplus\{0,\mathbf 1\}$, and the nontrivial logical X (or Z) operators are
exactly the odd-weight vectors of $\ker H$. The minimum weight of such a vector is exactly $11$. There are exactly
$11{,}481$ logical operators of weight 11; one of them is the hypotenuse layer $\{60,\dots,70\}$.

*Method 1 (meet in the middle, Python/numpy, `validate_code.py`).* Lemma: if no syndrome is shared by a set of even
size $\le 4$ and a set of odd size $\le5$, then no odd-weight vector of weight $\le 9$ has zero syndrome. Proof: such a
vector $x$ splits into $S_1\sqcup S_2$ with $|S_1|=\lceil|x|/2\rceil\le5$, $|S_2|=\lfloor|x|/2\rfloor\le4$ of
different parities and $Hs_1=Hs_2$. The script enumerates all $\binom{71}{\le5}=14{,}051{,}256$ subsets.

```
$ $PY validate_code.py 60,61,62,63,64,65,66,67,68,69,70
{"n": 71, "rows": 35, "weight8": 10, "weight4": 25, "commute": true, "even_weights": true, "n_odd": true, "rank": 35, "k": 1}
qubit degree histogram (number of faces per qubit): {1: 3, 2: 27, 3: 41}
subsets of size 0..5: [1, 71, 2485, 57155, 971635, 13019909] total 14051256
distinct syndromes: even-size sets 723986 odd-size sets 7812488 common 0
=> no odd-weight zero-syndrome vector of weight <= 9: distance >= 11
distinct syndromes of all sets of size <= 5: 8536474 of 14051256 sets
explicit logical of weight 11 verified (zero syndrome, odd weight): [60, ..., 70] => distance <= 11
```

*Method 2 (complete weight enumerator, C++, `dist11.cpp`).* Gray-code enumeration of all $2^{35}$ stabilizer words
(the rows are checked to be independent); the logical coset is the complement coset, with weights $71-w$.

```
$ perl -e 'alarm 1500; exec @ARGV' ./dist11 d11_code.txt 5
stabilizer words enumerated: 34359738368 (2^35 = 34359738368)
stabilizer weight enumerator (w: count): 0:1 4:47 8:1561 12:43695 16:1094853 20:25763067 24:351994509 28:2558500203
   32:9088606467 36:13350657901 40:7107930731 44:1671588685 48:190452087 52:12575529 56:517551 60:11481
logical coset weight enumerator (w: count): 11:11481 15:517551 19:12575529 23:190452087 27:1671588685 31:7107930731
   35:13350657901 39:9088606467 43:2558500203 47:351994509 51:25763067 55:1094853 59:43695 63:1561 67:47 71:1
distance = 11, number of minimum-weight logicals = 11481
one minimum-weight logical: 60,61,62,63,64,65,66,67,68,69,70
```
The same program gives distance 5, 7, 9 with 51, 337, 2035 minimum-weight logicals for the repo's D5, D7, D9. All
stabilizer weights are multiples of 4 (the code is doubly even), so all logical weights are $\equiv 3 \pmod 4$.

*Method 3.* Both checkers re-derive "no logical of weight $\le10$" on their own tables at start-up (`mu_lambda: 99` in
kdp11 means no pair of table entries $x, x+\lambda$ exists; `base_alone_bad: false` in blk11 is its own meet in the
middle with $|S_1|\le5$, $|S_2|\le5$).

**What is not proved.** No structural (hand) proof of $d=11$ is given; the statement rests on the exact computations
above. (For the 4.8.8 triangular family the distance equals the side length; this standard fact is not re-proved here
and is not used.)
