# R5: all-d proof attempt (Fable, 2026-12-06)

**Status: research notes of one agent, reviewed on 2026-12-23.** Part (A) has a gap: Proposition I uses a finite machine range for all d, and (L5) has no argument for all d. The complete proof is `report/proof/08_alldistances.tex`. Part (B) was checked and is correct. The runs of part (C) were reviewed with separate programs (`../review/`).

Run the scripts from this directory with `PYTHONPATH=../scripts:../../..:.` and the project `.venv` Python; shared modules are in `../scripts/`. `ft1.cpp` is `../scripts/ft1.cpp` (sha256 b6523d77…dadb).

## Verdict

PARTIAL. Conjecture SUB is not proved for all d, and no bounded collar computation that would certify all d was found. New results:

- **(A) Lemma L (L1–L5) for all odd d.** Machine base for 3 ≤ d ≤ 61, plus an induction step d → d+4 by period insertion (Lemma W and gluing). See the status note: this proof has a gap and is superseded.
- **(B) SUB in a one-triple form.** SUB is equivalent to a cleaner statement that uses one bad triple per block (Proposition B, proved).
- **(C) Faster frontier DP.** Sweeping the DP along the hypotenuse (cuts perpendicular to it) instead of by anti-diagonal rows cuts the state space from about 2^(2d-2) to 2^(d+3). This was regression-tested for d = 5..17: results d, controls d−1, and the same results as the old order. Under the new order, d = 21 needs 2^24 states and d = 33 needs 2^36. Run on DCC 2026-12-06 for d = 17..33 (see below): result d and control d − 1 at every distance.
- **(D) Negative results.** The natural strip induction at the level of logicals is false, even for tight configurations (Failed approaches 1–2).

## Statements and proofs

### Lemma W (period insertion; proved by hand, machine-checked for 5 ≤ d ≤ 61)

A face descriptor is (kind, (i,j)). F_d is the set of descriptors of D_d, and L = (d−3)/2. For every odd d ≥ 5:

- (W0) if i+j ≥ −L+1, then (k,(i,j)) ∈ F_d ⇔ (k,(i,j)) ∈ F_{d+4};
- (WR) if j ≤ 0, then (k,(i,j)) ∈ F_d ⇔ (k,(i,j−2)) ∈ F_{d+4};
- (WT) if i ≤ 0, then (k,(i,j)) ∈ F_d ⇔ (k,(i−2,j)) ∈ F_{d+4}.

Proof: read off the defining predicates with L replaced by L+2. The predicates are:
- oct: i, j ≤ 0 and i+j ≥ −(L−1);
- hyp: i, j ≤ 0 and i+j = −L;
- sq: i, j ≤ 0 and i+j ≥ −L;
- rgt(1,j): j even and −L ≤ j ≤ 0;
- top(i,1): i odd and −L ≤ i < 0.

The mirror patch and the shifted copies used in triples T and R inherit the three statements by reflection (WR and WT swap) and by translation. The embedding shifts (0,0), (0,−10) and (−10,0) do not depend on d.

### Proposition I (insertion)

Work in the coordinates of P' = D_{d+2}, with zone Z_d := N ∪ r0. The side coordinate c and the two windows are:

| strip | c | W1 | t1 | W2 | t2 |
|---|---|---|---|---|---|
| H | y − x | c ≤ 0 | (0,−20) | c ≥ 0 | (−20,0) |
| T | −x | c ≤ 40 | (0,0) | c ≥ 40 | (−20,0) |
| R | −y | c ≤ 40 | (0,0) | c ≥ 40 | (0,−20) |

For d ≥ 17 and i = 1, 2, take a zone point z' of the (d+4)-structure in W_i, and every point within face-distance 2 of z'. The faces of P' and of P through these points, and the points' status (N, r0 or other), are the t_i-translates of the same data of the d-structure at z' − t_i. Conversely, every zone point p of the d-structure with p + t_i in W_i has p + t_i in Z_{d+4}.

Proof: apply Lemma W to P' and P, after checking that the face centres near the ball lie in its domain of validity. Window W2 for strips T and R relies on the machine range 17 ≤ d ≤ 61 together with (W0) for 40 ≤ c < 150. The statement was also verified directly for 17 ≤ d ≤ 61 (`window_explicit.py`). It fails only for d ≤ 13, and for R at d = 15.

### Lemma L for all d

(L1)–(L5) hold for all six strip triples and all odd d ≥ 3.

- **Base:** 3 ≤ d ≤ 61 by machine (`strip_structure.py 61`, `side_checks.py 61`).
- **Step d → d+4, for d ≥ 17.** Assume L(d) and the ladder facts (a)–(d) at d (`ladder_facts.py`, machine-checked for 13 ≤ d ≤ 61):
  - (a) c increases strictly along the path;
  - (b) the plaquettes have distinct centroids; consecutive ones share exactly two qubits and non-consecutive ones are disjoint;
  - (c) the middle window contains exactly 4 points of r0 and 4 points u;
  - (d) the path ends, the four end qubits of the ladder and the exceptional straddling face each lie entirely on one side of the middle range.
- **Local assertions** of (L1)–(L4) are determined by the radius-2 data of Proposition I, so they carry over from d to d+4.
- **Global assertions:**
  - path: degrees 1 or 2 and monotone in c, so there is no cycle, and (a), (c), (d) give exactly two ends;
  - count: |r0'| = d + #(r0 ∩ M) = d + 4, and similarly a single chain of d+5 plaquettes and d+6 columns;
  - (L4): the unique exceptional group has exactly one translate;
  - (a)–(d) themselves propagate to d+4.
- **(L5):** the same argument on the structure of four patches. Window existence for it is machine-checked only for 15 ≤ d ≤ 37 (`window_check5.py`), and this is the least detailed part of the proof.

Consequence: the Strip Theorem, Cor. 1.1, Cor. 1.2 and Theorems 2 and 3 in `../README.md` no longer depend on the machine range d ≤ 21. (Superseded, see the status note.)

### SUB with one bad triple per block (proved)

Notation: μ(X) = min(|X|, 8−|X|), and B_m = {3-subsets t with T_m(t) = 1} are the bad triples.

- **Lemma B1** (`cayley.py`, all 4 × 256 entries): T_m(E) = min(μ(E), 1 + min_{t ∈ B_m} μ(E + t)).
- **Lemma B2** (`bad.py`):
  - B_0 = {t : |t ∩ A_0| = 2} (30 triples);
  - B_1 = B_0 ∩ τB_0 (16 triples);
  - B_2 = ρB_0 and B_3 = ρB_1.
- **Proposition B.** SUB(D_d) holds if and only if wt(y + Σ_{b∈S} ι_b t_b) + |S| ≥ d for every logical y, every set S of blocks and every choice of bad triples t_b ∈ B_type(b).
- **Proof (⇐).** Take y with wt(y + e) = η(e). Write T(E_b) = [t_b ≠ 0] + μ(X_b), and complement X_b where needed by adding the octagon. Then y'' = y + Σ o_b oct_b is a logical, and η(e) ≥ wt(y'' + Σ ι t_b) − Σ|R_b| ≥ d − |S| − Σ|R_b|.

At most one triple per block is essential: two bad triples can sum to a shape of toll 4 at cost 2.

### Frontier DP with cuts perpendicular to the hypotenuse (`frontier2.py`)

The items and their semantics are the same as in `frontier_t1.py` / `ft1.cpp`; only the qubit order changes, sorted by (x − y, x + y). The DP is exact for any item order, so the order affects only the state count. Measured state bits:

| order | state bits |
|---|---|
| old (rows) | 13, 15, 20, 23, 28, 31, 36, 39, 44, 47 for d = 7..25 |
| new (hypotenuse) | d + 3 for every d = 5..35 tested |

Regression (`logs/ft1_hyp_5_17.log`):
- the new order gives d for d = 5..17, and d − 1 for the controls;
- "all" mode (no pruning) agrees for d = 7..17;
- the re-implementation with the old order reproduces the repository plans byte for byte.

## Finite computation still needed

No computation is known that would cover all d, so SUB for d ≥ 35 stays a conjecture.

**Runs, 2026-12-06** (DCC 63387225 for d = 17..31 and 63387226 for d = 33; ft1.cpp sha256 b6523d77…dadb; 16 threads; logs `logs/hypdp-small-63387225.log`, `logs/hypdp-33-63387226.log`):

| d | items | states | result | control | time per run |
|---|---|---|---|---|---|
| 17 | 189 | 2^20 | 17 | 16 | 0.1 s |
| 19 | 235 | 2^22 | 19 | 18 | 0.5 s |
| 21 | 286 | 2^24 | 21 | 20 | 1.7 s |
| 23 | 342 | 2^26 | 23 | 22 | 7 s |
| 25 | 403 | 2^28 | 25 | 24 | 29 s |
| 27 | 469 | 2^30 | 27 | 26 | 2.2 min |
| 29 | 540 | 2^32 | 29 | 28 | 8.5 min |
| 31 | 616 | 2^34 | 31 | 30 | 37 min |
| 33 | 697 | 2^36 | 33 | 32 | 2.0 h |

d = 17 and 19 reproduce the old-order results (17; 19 and control 18, DCC 63116371); the old order had no d = 17 control, which this run supplies. So SUB(D_d) holds for every odd d ≤ 33, by untrusted code outside certcheck. Read with the sufficiency argument of `../README.md`, this gives V_9 ⊆ V_d for d ≤ 33. The reverse inclusion V_d ⊆ V_9 needs the block profiles at d: computed directly up to d = 19, beyond that from Theorem 3 (unrefereed). d = 35 needs 2^38 states (256 GB per copy), beyond one DCC node.

Commands:

```
PYTHONPATH=../scripts:../../..:. $PY frontier2.py plan <d> hyp 4 sub  plan_hyp_<d>_sub.txt  ; ./ft1 plan_hyp_<d>_sub.txt <threads>   # expect d
PYTHONPATH=../scripts:../../..:. $PY frontier2.py plan <d> hyp 4 ctrl plan_hyp_<d>_ctrl.txt ; ./ft1 plan_hyp_<d>_ctrl.txt <threads>  # expect d-1
```

Each state takes one byte, and ft1 holds two copies of the state array. Run d = 19 first: it must reproduce DCC job 63116371 (19, control 18).

| d | states | memory per copy |
|---|---|---|
| 19 | 2^22 | 4 MB |
| 21 | 2^24 | 16 MB |
| 23 | 2^26 | 64 MB |
| 25 | 2^28 | 256 MB |
| 27 | 2^30 | 1 GB |
| 29 | 2^32 | 4 GB |
| 31 | 2^34 | 16 GB |
| 33 | 2^36 | 64 GB |
| 35 | 2^38 | 256 GB |

## Failed approaches

1. **Strip induction at the level of logicals.** The claim is that for every y' some strip s gives Φ_{P'}(y') ≥ Φ_P(R_s y') + 2. It is false for 60 logicals of D_7 and 1,721 logicals of D_9 of weight ≤ 17 (`ll1.py`–`ll4.py`).
2. **"Tight configurations descend."** True at d' = 5, 7 but false at d' = 9: 1,621 logicals of weight 17 with Φ = 9 have all three restrictions with Φ ≥ d + 2. Any induction through the restriction map therefore needs a hypothesis strictly stronger than SUB.
3. **Strengthenings Φ(y) ≥ d + 2(v_s(y) − 1).** False (`vtest.py`).
4. **A collar potential stable under hypotenuse strips.** The canonical fixed point does not look like a boundary term of bounded width. This is an argument, not a theorem.
5. **Pumping a violating configuration.** Not completed.
6. **An LP or calibration certificate.** It cannot reach d: such a certificate is limited to about d/2.
7. **Uncrossing against a weight-d tripod.** The colour of the strings crossing the tripod legs obstructs it.
8. **Several bad triples per block.** This changes the tables.

## What a referee should check first

1. `frontier2.py` against `frontier_t1.py`, then a new-order run at d = 19 against the DCC result.
2. The Lemma W predicates and the domains used in Proposition I, especially window W2 for strips T and R.
3. The gluing step, and (L5).
4. Lemma B1 and the complement step in Proposition B.
5. `phi.py`. The D_9 run covers only logicals of weight ≤ 17.
