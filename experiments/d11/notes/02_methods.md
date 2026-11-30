## 2. What carries over from the written proof (report/proof) to d = 11

The fault-column model, the bad-set criterion and the reduction are stated in report/proof for $d\in\{3,5,7,9\}$, but
their proofs use the code only through the following properties, all of which hold for $D_{11}$ by Proposition 1.4:
$H h_j=0$ for every row $h_j$ (pairwise even overlaps), even row weights, $n$ odd, $k=1$, every flag private to one
gadget.

**Proposition 2.1 (carry-over). PROVED (same proofs).** For $D_{11}$ and every schedule $S=(\pi,P)$:

1. (Lemma decomp, private flags) holds verbatim.
2. (Lemma w4) $M_{11}=\mu_{11}$: the fixed-part table equals the coset-leader weight of the data code.
   *Proof as in the repo:* for a weight-4 row $j$, $\mathrm{key}_j(E+\mathbf 1_4)=\mathrm{key}_j(E)$ because $Hh_j=0$ and
   $|h_j|=4$; hence $\mu_{11}(\mathrm{key}_j(E))\le\min(|E|,4-|E|)\le\kappa_4(E)$ (table of Def. kappa), and
   subadditivity of $\mu_{11}$ gives $M_{11}\ge\mu_{11}$; the converse is trivial.
3. (Theorem T1) $w^*(S)=\min_{(E_b)\in(\mathbb F_2^8)^{10}}\ \sum_{b}\kappa_S(E_b)+\mu_{11}\bigl(\lambda+\sum_b\mathrm{key}_b(E_b)\bigr)$,
   where $b$ runs over the ten weight-8 rows, $\lambda=(0,1)$ and $\mu_{11}(v)=\min\{|x|:\mathrm{key}(x)=v\}$.
4. (Theorem T2(a), Lemmas subadd, cap, dominance, perkey) hold verbatim.

In addition to the proof, item 2 was checked numerically for $D_{11}$: $\mu_{11}(\mathrm{key}_j(E))\le\kappa_4(E)$ for
all $25\times15$ pairs (Section 9, `checks11.py`), and Method B below does not use items 2-4 at all.

Throughout, *valid at $d$* means $w^*(S)\ge d$: no set of at most $d-1$ faults of one noisy round has zero syndrome,
zero flags and odd data parity. $V_d$ is the set of valid schedules in $\mathcal S$ = 954 placements $\times\ 8!$ orders
(38,465,280 schedules).

The obstacle at $d=11$ is only computational: the repo's generator stores $\mu_d$ (as $M_d$) densely on
$\mathbb F_2^{r+1}$, which is $2^{36}$ bytes = 64 GiB at $d=11$, and the repo's independent checker enumerates all
subsets of at most $(d-1)/2$ columns, which is $\binom{281}{\le5}=1.4\times10^{10}$ per schedule at $d=11$ and needs
keys of 81 bits.

## 3. Method A: toll tables with an exact coset oracle (`work/kdp11.cpp`)

Method A evaluates Theorem T1. It differs from `twoflag/cpp/twoflag.cpp` in three places.

**(A1) Leader table.** $L[v]=\min\{|S|: S\subseteq[n],\ \mathrm{key}(S)=v\}$ for all $v$ with this minimum $\le5$,
stored in an open-addressing hash (complete enumeration of all $\binom{n}{\le5}$ subsets; 14,051,256 subsets,
8,536,474 distinct keys at $d=11$).

**(A2) Oracle `mu_le(v,R)`** ("is $\mu(v)\le R$?"):
if $v=0$: yes. If $v=\lambda$: yes iff $\min_x(L[x]+L[x+\lambda])\le R$ (for $R\le10$; none exists at $d=11$).
If $|\mathrm{syn}(v)|>3R$: no. If $v\in L$: yes iff $L[v]\le R$. If $R\le5$: no. Otherwise pick the unsatisfied
check $c$ of lowest index and return $\bigvee_{q\in c}$ `mu_le`$(v+\mathrm{key}(e_q),R-1)$.

**Lemma 3.1 (oracle). PROVED.** For $0\le R\le10$, `mu_le(v,R)` is true iff $\mu(v)\le R$.

*Proof.* (table) Every subset of size $\le5$ is enumerated, so $L[v]=\mu(v)$ if $\mu(v)\le5$ and $v\notin L$
otherwise. ($\lambda$) A set $S$ with key $\lambda$ and $|S|\le10$ splits into two parts of size $\le5$ with keys $x$
and $x+\lambda$, both in $L$; conversely two such entries give a set of key $\lambda$ and size $\le L[x]+L[x+\lambda]$.
(popcount) A qubit lies on at most 3 faces (computed: `maxdeg` = 3), so $R$ qubits flip at most $3R$ checks.
(branching) Let $\mathrm{syn}(v)\ne0$ and let $c$ be an unsatisfied check. If $\mathrm{key}(S)=v$, $|S|\le R$, then
$|S\cap c|$ is odd, so some $q\in S\cap c$ exists and $S\setminus\{q\}$ has key $v+\mathrm{key}(e_q)$ and size $\le R-1$.
Conversely, if $S'$ has key $v+\mathrm{key}(e_q)$ and $|S'|\le R-1$, then $S'\triangle\{q\}$ has key $v$ and size $\le R$.
The recursion ends at $R\le5$, where the table decides. $\square$

(For $R>10$, used only for the $d=13$ profiles of Section 10, the case $v=\lambda$ branches over the support of a fixed
logical operator $\ell_0$: every logical operator $x$ has odd overlap with $\ell_0$, because
$x,\ell_0\in\operatorname{row}(H)+\mathbf 1$ and $\langle s+\mathbf 1,s'+\mathbf 1\rangle=\langle s,s'\rangle+|s|+|s'|+n\equiv1$.)

**(A3) Search.** Per block $b$ and pattern $E\ne0$ the program has $\mathrm{key}_b(E)$, $\mu(\mathrm{key}_b(E))$ (exact
from the table, it is $\le4$) and $\eta(E;b)=\min(\mu(\mathrm{key}_b(E)+\lambda),d)$ (exact, by `mu_le` for increasing
$R$). For a toll table $\kappa$ (256 bytes, obtained from the base table of the placement by Theorem T2(a)):

1. `best` := $\min(d,\ \mu(\lambda),\ \min_{b,E}\kappa(E)+\eta(E;b))$ (the *single-block minimum*).
2. *Moves* of block $b$: the pairs $(g,c)=(\mathrm{key}_b(E),\kappa(E))$ with $c<$ `best` and $c<\mu(g)$ (Lemma
   dominance removes the others), one per key (the cheapest; Lemma perkey).
3. Depth-first enumeration of all choices of at most one move from each block, blocks in increasing order. At a node
   with cost $c$ and key sum $x$: if $\mu(x+\lambda)\le$ `best` $-1-c$ then `best` := $c+\mu(x+\lambda)$. The subtree
   below the node is skipped if $c+\mathrm{lb}(x+\lambda)-\sum_{b'>b}G_{b'}\ge$ `best`, where $b$ is the last block
   used, $\mathrm{lb}\le\mu$ is a lower bound ($L[v]$ if $v\in L$; otherwise $\max(6,\lceil|\mathrm{syn}(v)|/3\rceil)$;
   11 for $v=\lambda$ at $d=11$), and $G_{b'}=\max(0,\max\{\mu(g)-c:(g,c)\text{ a move of }b'\})$.

**Lemma 3.2 (search). PROVED.** The value returned is $\min(w^*(S),d)$.

*Proof.* By Theorem T1 and Lemmas cap, dominance, perkey of the repo, $\min(w^*,d)$ is the minimum of $d$ and of
$\sum_{b\in J}c_b+\mu(\lambda+\sum_{b\in J}g_b)$ over all sets $J$ of blocks and all choices of one move $(g_b,c_b)$
per $b\in J$. The enumeration visits every such choice whose prefixes are not skipped; a move with $c\ge$ `best` cannot
be part of a choice of value $<$ `best` ($\mu\ge0$). Skipping rule: an extension of a node by moves $(g_o,c_o)$ on a
set of later blocks has value $c+\sum c_o+\mu(v+\sum g_o)$ with $v=x+\lambda$. By subadditivity,
$\mu(v)\le\mu(v+\sum g_o)+\sum\mu(g_o)$, so the value is at least $c+\mu(v)-\sum_o(\mu(g_o)-c_o)\ge c+\mathrm{lb}(v)-\sum_{b'>b}G_{b'}$.
If this is $\ge$ `best`, no extension improves `best`. The three lower bounds are valid by Lemma 3.1 and its proof.
$\square$

**Sweep mode.** For all $954\times8!$ schedules: the single-block minimum (a pass over $10\times256$ sums per
schedule); the schedules whose single-block minimum is $\ge d$ ("survivors") get the full search, once per distinct
table. With `--stream` every schedule gets a line: `V`, or `W` with an explicit bad set (for a single-block violation
$(b,E)$: a minimum data set of key $\mathrm{key}_b(E)+\lambda$, computed once per $(b,E)$, plus a cheapest realisation of
$E$ in the gadget of block $b$ with its flag-measurement faults).

**Validation of Method A at $d\le9$ (VERIFIED BY COMPUTATION).**
```
$ for d in 5 7 9; do ./kdp11 --distance $d --sweep --threads 5 --out sweepA_d$d.txt; \
    gzip -dc ../tree/certify/results/d${d}_valid.txt.gz | sort > cert_d$d.txt; sort sweepA_d$d.txt | cmp - cert_d$d.txt; done
d=5: "single_block_min_histogram": {"2": 1670400, "3": 13962240, "4": 22037760, "5": 794880}, "n_valid": 794880   (list identical)
d=7: "single_block_min_histogram": {"4": 4008960, "5": 23105344, "6": 11333312, "7": 17664},  "n_valid": 17664    (list identical)
d=9: "single_block_min_histogram": {"6": 4677120, "7": 23633152, "8": 10140416, "9": 14592},  "n_valid": 14592    (list identical)
```
The $d=7$ histogram is the one quoted in report/proof (Fact singleblock). The witness streams of Method A at
$d=5,7,9$ are accepted by the repo's own `certify/certcheck.cpp` (built from the private tree): `"ok": true`,
`witnesses_verified` 37,670,400 / 38,447,616 / 38,450,688, `valid_list_sha256` 418f3cd9..., f28b3a49..., d9a6ef0a...
(the certified hashes of RESEARCH_LOG C11; at $d=9$ with `--defer-exhaustive`).

## 4. Method B: block decoupling on the fault columns (`work/blk11.cpp`)

Method B is the algorithm of `scratchpad/design_algebraic/METHOD.md` (Lemmas 1-6 there), re-implemented for $d=11$.
It works on the fault columns produced by propagating each fault CNOT by CNOT (the problem statement of
`certify/certcheck.cpp`); it uses no toll table, no pattern space $\mathbb F_2^8$, no relabelling by $\pi$, no
Theorem T1, no Lemma w4 and none of Method A's pruning.

A column is a pair $(g,f)$: $g$ = parity $|$ syndrome $\ll1$ (36 bits), $f$ = flags (45 bits). A set of faults is bad
iff its XOR is $(1,0)$. *Base* = the $n$ data faults ($f=0$). *Block* of a check row = its flag-measurement faults and
its ancilla faults (7 columns for weight 4, 14 for weight 8).

Hypotheses checked at run time for every schedule: (H0) the flag bits of different rows are distinct single bits;
(H1) base columns have $f=0$ and $g$ inside the 36 global bits; (H2) every column of the block of row $j$ has $f$
inside the flag bits of row $j$.

Algorithm: (1) table $T[v]$ = minimum number of data faults with XOR $v$, exact for values $\le5$; (2) per block, all
$2^{k}$ subsets in Gray-code order; keep $(v,|Y|)$ if $f(Y)=0$, $v=g(Y)\ne0$, $|Y|\le W$ and not $T[v]\le|Y|$; per
$v$ the smallest $|Y|$ (*options*); (3) depth-first enumeration of all choices of at most one option per block with
total cost $c\le W$; at each node with XOR $u$ test "some set of at most $W-c$ data faults has XOR $u+1$"; BAD at the
first success, with a witness that is XOR-checked in the program; VALID if none.

Changes relative to METHOD.md, each with its correctness argument:

* **(B1) Split keys.** METHOD.md packs a column into 64 bits; 81 bits are needed. The pair $(g,f)$ is the same vector
  in two words. Lemma 3 (decoupling) of METHOD.md uses only (H0)-(H2), which are checked on the pair.
* **(B2) $T$ is a sorted array, not a dense array.** All subsets of size $\le5$ are enumerated, the list of
  $(g,\text{size})$ is sorted, and the first entry of each $g$ is kept; a bucket index on the top 22 bits makes the
  lookup a short scan. Lemma 1 of METHOD.md (exactness of $T$ up to the cap) is unchanged: the enumeration is
  complete and sorting by $(g,\text{size})$ puts the minimum first.
* **(B3) Popcount guard.** A lookup $T[x]\le\rho$ is skipped if $|\mathrm{syn}(x)|>\mathrm{maxdeg}\cdot\min(\rho,5)$,
  where maxdeg (= 3) is the largest number of syndrome bits of a base column, computed from the columns. If
  $T[x]=t\le\min(\rho,5)$ then $x$ is the XOR of $t$ base columns and has at most $\mathrm{maxdeg}\cdot t$ syndrome
  bits; so a skipped lookup could not have succeeded. In the domination filter of step (2) a skipped lookup keeps the
  record, which is always allowed (dropping is the optimisation; Lemma 5 of METHOD.md needs "dropped $\Rightarrow
  T[v]\le|Y|$" only).
* **(B4) `base_find(v,R)` for $R$ up to 10.** As in METHOD.md Lemma 2: a set $S$ of size $\le R$ splits into $S_1$
  ($|S_1|\le\max(0,R-5)$, enumerated) and $S_2$ ($|S_2|\le5$, looked up). At $d=11$ this is used for nodes of cost
  $c\le4$ ($R\ge6$) and once per run for $c=0$ (a data-only logical of weight $\le10$; none).
* **(B5) Record packing.** Records are 128-bit integers $v\ll32\,|\,\text{size}\ll24\,|\,\text{mask}$ with mask $<2^{20}$
  ($k\le20$ enforced) and size $\le W\le20$; sorting orders by $(v,\text{size})$.

**Claim 4.1. PROVED (METHOD.md Lemmas 1-6 with (B1)-(B5)).** Under (H0)-(H2), `no_bad_set_upto` returns VALID iff no
bad set of at most $W$ faults exists. BAD answers carry a witness that is re-verified by direct XOR (in the program
and by the independent `pyverify11.py`).

`blk11 --verify-stream` is the analogue of certcheck's stream mode: it verifies every `W` line by direct XOR of the
columns of the named faults (distinct faults, at most $d-1$, result $(1,0)$), re-proves every `V` claim with the block
method, and counts coverage of the $954\times8!$ space (each schedule exactly once).

**Validation of Method B at $d\le9$ (VERIFIED BY COMPUTATION).**
```
$ ./blk11 --distance 9 --check-list v9.txt --threads 5                      -> "n_valid": 14592, "n_bad": 0     (W = 8)
$ ./blk11 --distance 9 --check-list v7not9.txt --threads 5 --max-weight 7   -> "n_valid": 3072,  "n_bad": 0
$ ./blk11 --distance 9 --check-list v7not9.txt --threads 5                  -> "n_valid": 0,     "n_bad": 3072  (W = 8)
$ ./blk11 --distance 7 --check-list v7.txt --threads 5                      -> "n_valid": 17664, "n_bad": 0     (W = 6)
```
(`v9.txt`, `v7.txt` = the certified lists `certify/results/d{9,7}_valid.txt.gz`; `v7not9.txt` = their difference.)
The statistics equal those reported for the prototype (`options_max` 78, `nodes_max` 101291 on the D9 list). The
streams of Method A at $d=5,7,9$ are accepted by `blk11 --verify-stream` with the same counts as certcheck
(`"certified": true`; at $d=5,7$ certcheck also re-proved every `V` claim by its own meet in the middle).

## 5. Method C: plain meet in the middle on the columns (`work/mitm11.cpp`)

This is the argument of certcheck's exhaustive stage, the one with the shortest trusted reasoning: deduplicate the
81-bit columns and drop zero columns; no bad set of at most $2h$ faults exists iff the family
$F_h=\{\mathrm{xor}(A):|A|\le h\}$ contains no pair $\{x,x\oplus1\}$. At $d=11$, $h=5$ and a valid schedule has 386
faults, 281 distinct nonzero columns and $|\{A\}|=\binom{281}{\le5}=14{,}344{,}756{,}918$ subsets.

To keep the memory small the family is processed in $2^t$ passes ($t=10$): a fixed $\mathbb F_2$-linear map
$L:\mathbb F_2^{81}\to\mathbb F_2^t$ that ignores the parity bit sends $x$ and $x\oplus1$ to the same pass. Pass $\tau$
enumerates exactly the subsets with $L(\mathrm{xor})=\tau$: sizes 0 and 1 directly, and size $k+2$ as a $k$-subset
$a_1<\dots<a_k$ with XOR $y$ followed by every pair $i<j$, $i>a_k$, with $L(c_i)+L(c_j)=\tau+L(y)$ (pairs pre-sorted by
class). Every subset of size $\le h$ is produced in exactly one pass; the program reports the number produced, which
must equal $\binom{N}{\le h}$. Within a pass a 63-bit fingerprint $\mathrm{hash}(x\gg1)\ll1\,|\,(x\&1)$ is stored; an
*alarm* is a pair of fingerprints that differ only in the last bit. A genuine pair always raises an alarm, so "no
alarm" is a proof; an alarmed pass is repeated with the exact 128-bit values, sorted and scanned (false alarms are
counted).

Validation at $d=9$: verdicts equal `blk11` on 40 random schedules at $W=4,6,8$ (40/0, 6/34, 0/40 valid/bad) and on
D9-valid and gap schedules; `members_enumerated` = 50,422,494 = $\binom{187}{\le4}$.

Cost at $d=11$ (measured): 274 s on one thread per schedule. For all 14,592 schedules: about 1,100 core-hours. It was
therefore run on a sample only (Section 6.1).

## 5b. Stim: the repo's physical-circuit check at d = 11 (`work/stim_d11.py`, `work/stim_shard.py`)

The repo's `twoflag_stim` package builds the physical Stim circuit (Experiment A: noiseless round, one noisy round,
noiseless round, noiseless readout; X sector, X-projected circuit noise on every CNOT, idle location, reset and
measurement), extracts the full hyperedge detector error model and finds the exact minimum number of mechanisms that
are undetectable and flip the observable (`dem_mindist.cpp`, complete search). It shares nothing with Methods A-C
except the check supports, which are injected at run time (`CODES[11]`); the package itself is unchanged. At $d=11$
the circuit has 186 qubits, 345 detectors and 496 distinct mechanisms; one valid schedule takes about 3.6 s.
