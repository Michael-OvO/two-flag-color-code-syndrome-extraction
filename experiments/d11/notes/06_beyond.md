## 9. A coarser invariant: 160 classes of valid schedules

**Lemma 9.1 (data-closed toll table). PROVED.** For a schedule $S$ let
$$\hat\kappa_S(E):=\min_{E'\in\mathbb F_2^8}\ \min\bigl(\kappa_S(E'),\kappa_S(E'+\mathbf 1_8)\bigr)+|E+E'| .$$
For every code of the family for which Theorem T1 holds (in particular $D_5,\dots,D_{13}$),
$$w^*(S)=\min_{(E_b)}\ \sum_b\hat\kappa_S(E_b)+\mu_d\Bigl(\lambda+\sum_b\mathrm{key}_b(E_b)\Bigr).$$
Hence $w^*(S)$, at every distance, depends on $S$ only through $\hat\kappa_S$.

*Proof.* "$\le$": $\hat\kappa_S\le\kappa_S$ (take $E'=E$), so the right-hand side is at most the expression of
Theorem T1. "$\ge$": given $(E_b)$, choose for each $b$ a pattern $F_b\in\{E'_b,E'_b+\mathbf 1_8\}$ with
$\hat\kappa_S(E_b)=\kappa_S(F_b)+|E_b+E'_b|$. Since $\mathrm{key}_b(\mathbf 1_8)=\mathrm{key}(h_b)=0$,
$\mathrm{key}_b(F_b)=\mathrm{key}_b(E_b)+\mathrm{key}_b(E_b+E'_b)$, and $\mu_d(\mathrm{key}_b(D))\le|D|$. By
subadditivity of $\mu_d$,
$\mu_d(\lambda+\sum_b\mathrm{key}_b(F_b))\le\mu_d(\lambda+\sum_b\mathrm{key}_b(E_b))+\sum_b|E_b+E'_b|$, so
$\sum_b\hat\kappa_S(E_b)+\mu_d(\lambda+\sum_b\mathrm{key}_b(E_b))\ge\sum_b\kappa_S(F_b)+\mu_d(\lambda+\sum_b\mathrm{key}_b(F_b))\ge w^*(S)$. $\square$

(This is the invariant used by `twoflag/analysis/common.py::closed_table`; the lemma is stated there in a docstring.)

**Fact 9.2. VERIFIED BY COMPUTATION.** The 14,592 valid schedules have 10,048 distinct toll tables, 3,352 distinct
complement-symmetrised tables and exactly **160** distinct data-closed tables $\hat\kappa_S$
(`v9_closed_reps.txt`: one schedule per class).

None of the $d=11$ results of Section 6 uses this reduction (A ran on all 10,048 tables, B and Stim on all 14,592
schedules). It is used for Method C (one plain meet in the middle per class, Section 6.1) and for $d=13$ below.

## 10. Beyond d = 11: evidence at d = 13 and a conjecture

The generator gives $D_{13}$: $n=97$, 48 checks, 15 octagons (`d13_code.txt`). The extended oracle of Method A
(branching for every $R$, Section 3) was run on it. Everything in this section was computed with **Method A only**
unless stated; it is supporting evidence, not a two-method result.

**Fact 10.1 ($D_{13}$, one implementation).** `kdp11` checks commutation, $n$ odd and $k=1$ for $D_{13}$; its oracle
finds no logical operator of weight $\le12$, and the 13 qubits of the last layer form one: $D_{13}$ is $[[97,1,13]]$.
All 15 blocks have an oriented profile in $\{p_0,p_1,p_3\}$, exactly as the rule of Fact 7.2 predicts (boundary type
iff $a+b=t-2=4$; mirrored iff $a+b$ is odd), and $m_{13}=\min(p_1,p_3)=m_\infty$.

```
$ ./kdp11 --code d13_code.txt --distance 13 --profiles --threads 1 > d13_profiles.txt ; $PY d13.py 13
{"tool": "kdp11", "distance": 13, "n": 97, "r": 48, "blocks": 15, "leader_entries": 48928628, "mu_lambda": 99}
row 6 ('oct', 0, 0): oriented profile p1; histogram {9: 18, 10: 80, 11: 108, 12: 48, 13: 2}     (p1: oct(0,0), (0,2), (1,1), (2,0))
row 7 ('oct', 0, 1): oriented profile p3; ...                                                    (p3: oct(0,1), (1,0), (0,3), (1,2), (2,1), (3,0))
row 10 ('oct', 0, 4): oriented profile p0; histogram {9: 10, 10: 52, 11: 116, 12: 76, 13: 2}    (p0: oct(a,b), a+b = 4)
m_13 == min(p1, p3): True
prediction (boundary iff a+b = t-2; mirrored iff a+b odd) holds for all blocks: True
```

Consequences. (i) $\mathrm{SB}_{13}=\mathrm{SB}_9$, hence $V_{13}\subseteq V_9$ (as Corollary 7.5).
(ii) **Fact 10.2 ($V_9\subseteq V_{13}$, one implementation).** One representative of each of the 160 classes of
Fact 9.2 has no bad set of at most 12 faults at $D_{13}$; by Lemma 9.1 the same holds for all 14,592 schedules.

```
$ ./kdp11 --code d13_code.txt --distance 13 --list v9_closed_reps.txt --threads 1 --out d13_reps.out
{"mode": "list", "distance": 13, "max_weight": 12, "n_schedules": 160, "distinct_tables": 160, "n_valid": 160,
 "min_weight_histogram": {">=13": 160}, "dfs_nodes": 25139466529, "dfs_nodes_max": 1660455759, "time_check_s": 461.79}
```
So, by Method A alone, $V_{13}=V_9$ on $\mathcal S$. D13_CROSS

**Conjecture 10.3.** For every odd $d\ge9$, the two-flag schedules of $\mathcal S$ that preserve the distance of the
4.8.8 triangular code $D_d$ are exactly the 14,592 schedules of $V_9$.

It would follow from two statements, each open:

* **(profiles)** for every $d=2t+1\ge9$ and every octagon oct$(a,b)$ of $D_d$,
  $\eta_d(\,\cdot\,;\mathrm{oct}(a,b))-(d-5)$ is $p_0$ or $p_2$ if $a+b=t-2$ and $p_1$ or $p_3$ otherwise (the mirrored
  one iff $a+b$ is odd). Verified for $d=7,9,11$ (two or three implementations) and $d=13$ (one). Then
  $m_d=\min(p_1,p_3)$ by Lemma 7.3, i.e. $\mathrm{SB}_d=\mathrm{SB}_9$.
* **(locality)** $\mathrm{SB}_d\cap\mathcal S\subseteq V_d$: multi-block bad sets never decide validity. Verified
  exhaustively for $d=7,9$ (repo), $d=11$ (this work, two methods), $d=13$ (one method, via Lemma 9.1).

No proof of either statement for general $d$ is known to us. The second one is the hard one: a multi-block bad set
could in principle appear only at large $d$, when many blocks are available.
