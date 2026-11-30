## 11. Attempts that failed or were not carried out, and where exactly

1. **Dense fixed-part table (the repo generator's method, unchanged).** Not attempted: $M_{11}$ on
   $\mathbb F_2^{36}$ needs $2^{36}$ bytes = 64 GiB. Replaced by the leader table + branching oracle (Section 3).
2. **Plain meet in the middle for all valid schedules (the repo checker's method).** Implemented (`mitm11.cpp`),
   correct on every test, but 274 s per schedule on one core; all 14,592 would take about 1,100 core-hours. Run on a
   sample only. This is the one ingredient of a $d=9$-standard certificate that is out of reach on the laptop under
   the compute rules (it is an ordinary cluster job).
3. **Exact minimum bad weight of every invalid schedule.** Not computed. On the random sample the full search costs
   0.16 core-seconds per schedule (5.2e9 search nodes for 2,000 schedules), i.e. about 1,700 core-hours for the
   38,450,688 invalid schedules; tables of random schedules are almost all distinct (1,999 of 2,000), so
   memoisation does not help. Reported instead: verified upper bounds for all (single-block witnesses), exact values
   for $V_7\setminus V_9$ and for a sample of 3,000.
4. **A structural (hand) proof of $V_{11}\subseteq V_9$ or of $V_9\subseteq V_{11}$.** Not found. The inclusion
   $V_{11}\subseteq V_9$ is reduced to two finite computations (Corollary 7.5); the inclusion $V_9\subseteq V_{11}$
   rests on the exhaustive multi-block search. The repo already records that the multi-block lifting inequality fails
   between $D_7$ and $D_9$; no attempt was made to repair it for $D_9\to D_{11}$.
5. **Effective pruning of the block search.** The admissible bound of Section 3 (gain bound from subadditivity) is
   sound but almost useless: Method A visits $2.5\times10^{10}$ nodes with it, Method B $4.5\times10^{10}$ without any
   bound, on the same 14,592 schedules. A bound that uses the geometry (far-apart blocks do not cooperate) was not
   found; this is what makes $d=13$ expensive (Section 10).
6. **A slip that was caught.** In the first version of `kdp11.cpp` the lower bound used for a node whose key sum is
   $0$ (so that the remaining target is $\lambda$) was the sentinel 99 instead of $11$. The node test itself was
   correct, but the skipping rule was then not covered by the proof of Lemma 3.2. It was replaced by the valid bound
   $2\cdot5+1=11$; the sweep was re-run and is identical to the node (`dfs_nodes` 25,056,924,897 in both runs).
7. **Stim beyond Experiment A / X sector at $d=11$:** STIM_EXTRA
8. **Independent authorship.** Not available in this setting: A, B, C are three implementations with different data
   structures and different mathematical routes, but one author. The Stim package and `certcheck` (used for
   cross-validation at $d\le9$ and, for Stim, at $d=11$) are the repo's own, written earlier.
