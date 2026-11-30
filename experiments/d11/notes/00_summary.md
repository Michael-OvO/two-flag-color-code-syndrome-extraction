# Two-flag syndrome extraction at d = 11 (n = 71): extension of the D5/D7/D9 result

Scratch study, 2026-11-30. Repository `two-flag-color-code-syndrome-extraction` at commit 7b9b4ef, read-only; all code
and outputs of this study are in `research_d11/work/` next to this file. Statements are tagged **PROVED** (proof
given here or in report/proof), **VERIFIED BY COMPUTATION** (exact, exhaustive unless the word *sample* appears;
command and output given), or **CONJECTURED**.

## 0. Summary

**Answer.** The result extends to $d=11$, and nothing new happens: over the full space $\mathcal S$ of
$954\times8!=38{,}465{,}280$ two-flag schedules,
$$V_{11}=V_9,\qquad |V_{11}|=14{,}592 .$$
The 14,592 D9-valid schedules have no set of at most 10 faults with zero syndrome, zero flags and odd data parity on
the $[[71,1,11]]$ code; every other schedule has an explicit bad set of 8, 9 or 10 faults. The 3,072 schedules of
$V_7\setminus V_9$ have minimum bad weight exactly 10.

| | statement | status |
|---|---|---|
| S1 | $D_{11}$ of the same family: $n=71$, 35 checks (10 of weight 8), self-dual CSS, $k=1$, distance exactly 11, 11,481 minimum-weight logicals | VERIFIED (generator reproduces D3-D9 exactly; distance by a complete meet in the middle, by the complete weight enumerator of $2^{35}$ stabilizer words, and by both checkers' own tables) |
| S2 | Theorem T1, Lemma w4, T2 hold for $D_{11}$ | PROVED (the repo's proofs use only properties checked in S1) |
| S3 | every schedule of $V_9$ is valid at $d=11$ | VERIFIED: Method A (all), Method B (all), Stim exact circuit distance (STIM_SUMMARY), plain meet in the middle (MITM_SUMMARY) |
| S4 | every schedule of $V_7\setminus V_9$ has $w^*_{D_{11}}=10$ | VERIFIED: A (exact minimum), B (valid at 9, bad at 10), witnesses checked by an independent Python propagation STIM_GAP_SUMMARY |
| S5 | full space: 14,592 valid; single-block minimum histogram $\{8: 4{,}677{,}120,\ 9: 23{,}633{,}152,\ 10: 10{,}140{,}416,\ \ge11: 14{,}592\}$ | VERIFIED: A sweep; all 38,450,688 witnesses verified by B's stream checker with full coverage; Python recomputation of the single-block filter |
| S6 | per-block locality (C21) holds at $d=11$: the schedules passing all single-block conditions are exactly the valid ones | VERIFIED (S3 + S5) |
| S7 | two block types with the $d$-independent tolls (C22): 6 interior + 4 boundary blocks; four oriented profiles $p_0,\dots,p_3$ in all of $d\le11$, $p_2=p_0\circ\rho$, $p_3=p_1\circ\rho$ for the diagonal reflection $\rho$ | VERIFIED (two implementations of the profiles) |
| S8 | $\min(p_1,p_3)\le p_0,p_2$ pointwise, so $m_{11}=m_9$ and the single-block conditions of $D_{11}$ and $D_9$ are the same conditions | VERIFIED (256 patterns) |
| S9 | $V_{11}\subseteq V_9$ | COMPUTER-ASSISTED PROOF from S8 (or the lifting Lemma 7.4) and the repo's $d=9$ single-block fact; not used for S5 |
| S10 | flag-window property (C24): the same 128 placements, each with a window starting in gap 0-1 and one ending in gap 7-8 | VERIFIED (follows from $V_{11}=V_9$) |
| S11 | exact minimum bad weight of the other invalid schedules | NOT COMPUTED for all; upper bounds 8/9/10 verified for all; exact on a random sample of 2,000: $\{4:15, 5:103, 6:367, 7:810, 8:421, 9:274, 10:8\}$ |
| S12 | $d=13$: $[[97,1,13]]$, $m_{13}=m_9$, and the 160 classes of valid schedules are valid: $V_{13}=V_9$ | VERIFIED BY ONE METHOD (A) only D13_SUMMARY |
| S13 | $V_d=V_9$ for all odd $d\ge9$ | CONJECTURED |

**Not at the standard of the $d=9$ certificate yet** (Section 8): the `V` claims are re-proved by the block method and
by Stim, not by a plain meet in the middle on every schedule (measured cost: about MITM_COST core-hours for all;
done for MITM_N); the checker and the code are not in the repository; one author wrote all three methods; Stim was
run in Experiment A, X sector only STIM_EXTRA_SUMMARY.
