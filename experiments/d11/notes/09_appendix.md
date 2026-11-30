## Appendix A. Correctness of Method B (self-contained; LaTeX-ready)

*Setting.* The faults of a schedule are indexed by $I=B\sqcup\bigsqcup_{j}C_j$ ($B$: data faults; $C_j$: the
flag-measurement and ancilla faults of the gadget of row $j$). Fault $i$ has the column
$c_i=(g_i,f_i)\in\mathbb F_2^{1+r}\times\mathbb F_2^{N_f}$. For $X\subseteq I$ write $g(X),f(X)$ for the sums. $X$ is
*bad* iff $(g(X),f(X))=(\lambda,0)$, $\lambda=(1,0,\dots,0)$. Let $P_j\subseteq[N_f]$ be the flag bits of row $j$.

*Hypotheses (checked by the program for every schedule).* (H0) the $P_j$ are pairwise disjoint. (H1) $f_i=0$ for
$i\in B$. (H2) $\operatorname{supp}f_i\subseteq P_j$ for $i\in C_j$.

**Lemma A.1 (decoupling).** Let $X=X_B\sqcup\bigsqcup_jX_j$ with $X_B\subseteq B$, $X_j\subseteq C_j$. Then $X$ is bad
iff (i) $f(X_j)=0$ for every $j$ and (ii) $g(X_B)+\sum_jg(X_j)=\lambda$.

*Proof.* By (H1), (H2) the coordinates in $P_j$ of $f(X)$ are those of $f(X_j)$, and by (H0), (H2) $f(X_j)$ has no
other nonzero coordinates. So $f(X)=0$ iff (i). The $g$-part of the sum is the left side of (ii). $\square$

**Lemma A.2 (table).** $T[v]=\min\{|S|:S\subseteq B,\ g(S)=v\}$ if this minimum is at most 5, and $T[v]=\infty$
otherwise. *Proof.* All subsets of $B$ of size $\le5$ are enumerated once (strictly increasing indices); the list of
pairs $(g(S),|S|)$ is sorted lexicographically and the first pair of each value is kept. $\square$

**Lemma A.3 (`base_find`).** For $R\ge0$, `base_find`$(v,R)$ succeeds iff some $S\subseteq B$ has $g(S)=v$, $|S|\le R$.
*Proof.* "If": if $|S|\le5$ then $T[v]\le|S|\le R$ and the empty $S_1$ succeeds. Otherwise write $S=S_1\sqcup S_2$
with $|S_2|=5$; $S_1$ is enumerated ($|S_1|\le R-5$) and $T[v+g(S_1)]\le5\le R-|S_1|$. The lookup is not skipped by
the popcount guard: $v+g(S_1)=g(S_2)$ has at most $3|S_2|\le3\min(R-|S_1|,5)$ syndrome bits. "Only if": if
$T[v+g(S_1)]=t\le R-|S_1|$, take $S_2$ with $g(S_2)=v+g(S_1)$, $|S_2|=t$; then $S_1\triangle S_2$ has sum $v$ and
size $\le R$. $\square$

For a block $j$ and $v\ne0$ let $\kappa_j(v):=\min\{|Y|:Y\subseteq C_j,\ f(Y)=0,\ g(Y)=v\}$ ($\infty$ if there is none).

**Lemma A.4 (options).** After step (2), block $j$ has an option $(v,c)$ only if $c=\kappa_j(v)\le W$. Conversely, if
$\kappa_j(v)\le W$, then block $j$ has the option $(v,\kappa_j(v))$ or $T[v]\le\kappa_j(v)$.
*Proof.* The Gray-code loop visits every nonempty subset $Y$ of $C_j$ once and keeps the running sums. A record
$(v,|Y|)$ is dropped only if $f(Y)\ne0$, $v=0$, $|Y|>W$, or a lookup returned $T[v]\le|Y|$. If $\kappa_j(v)\le W$
and not $T[v]\le\kappa_j(v)$, a minimum $Y$ passes all filters; no record of $v$ has a smaller size; sorting by
$(v,\text{size})$ makes the first record of $v$ the one of size $\kappa_j(v)$. $\square$

**Lemma A.5 (reduction).** A bad set of at most $W$ faults exists iff there are a set $J$ of blocks, an option
$(v_j,c_j)$ of each $j\in J$ and $S\subseteq B$ with $\sum_{j\in J}c_j+|S|\le W$ and $g(S)+\sum_{j\in J}v_j=\lambda$.
*Proof.* "If": choose $Y_j\subseteq C_j$ with $f(Y_j)=0$, $g(Y_j)=v_j$, $|Y_j|=c_j$; $X=S\sqcup\bigsqcup Y_j$ is bad by
Lemma A.1 and $|X|\le W$. "Only if": let $X$ be bad, $|X|\le W$, decomposed as in Lemma A.1, $v_j:=g(X_j)$; by (i),
$\kappa_j(v_j)\le|X_j|\le W$ whenever $v_j\ne0$. If $v_j=0$, drop block $j$. If block $j$ has the option
$(v_j,\kappa_j(v_j))$, put $j$ in $J$. Otherwise, by Lemma A.4 and A.2 there is $S_j\subseteq B$ with $g(S_j)=v_j$,
$|S_j|\le|X_j|$. Let $S$ be the symmetric difference of $X_B$ and these $S_j$. Then $g(S)+\sum_{j\in J}v_j=\lambda$
by (ii) and $|S|+\sum_Jc_j\le|X_B|+\sum_j|X_j|\le W$. $\square$

**Lemma A.6 (search).** Step (3) tests every pair ($J$, options) of total cost $c\le W$, and for each one decides
exactly whether some $S\subseteq B$ with $|S|\le W-c$ has $g(S)=\lambda+\sum_Jv_j$.
*Proof.* A node is a choice of options in strictly increasing blocks; from a node the search extends by every option
of every later block that keeps the cost $\le W$, so by induction every choice of cost $\le W$ is a node (its
prefixes have smaller cost). The test at a node: for $c=0$ the precomputed `base_find`$(\lambda,W)$; for $W-c\le5$
"$T[v]\le W-c$" (exact by Lemma A.2; the popcount guard is sound as in Lemma A.3); otherwise `base_find`
(Lemma A.3). $\square$

Claim 4.1 follows from Lemmas A.5 and A.6. A BAD verdict does not depend on any of this: the witness
$S\sqcup\bigsqcup Y_j$ is assembled and its sum is checked to be $(\lambda,0)$ with at most $W$ distinct faults.
