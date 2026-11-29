# Research log: two-flag syndrome extraction for 4.8.8 color codes

This is the version history of the *research*. Git records changes to files;
this log records what we believed at each point, what changed that belief, and
the evidence behind it.

How to use it:

- **Claims register** (below): the current status of every result we state.
  Update a row whenever its status changes, and add a log entry that says why.
- **Log**: newest entries first. Each entry gives a date, an iteration name, what
  changed, why, the evidence (commands, commits, files) and any open questions.
- A claim must not appear in the report unless it is **verified** here, with
  reproducible evidence.

Status values: `verified` (reproduced by independent methods, with provenance),
`supported` (evidence, but not exhaustive or not independent), `open`,
`refuted`, `superseded`.

---

## Claims register

| ID | Claim | Status | Evidence | Last changed |
|----|-------|--------|----------|--------------|
| C1 | The D5, D7 and D9 4.8.8 codes in the repo are valid self-dual CSS codes with k=1 and code distance 5, 7 and 9 | verified | Two independent scripts; certcheck re-validates commutation, n odd, even weights, k=1; check supports identical across twoflag, twoflag_stim and certify | 2026-11-29 |
| C2 | The fault-column ("aligned syndromes") model is a sound circuit-level fault-distance model for one noisy round of X-check gadgets with a perfect readout | verified (proof + independent Stim checks, both sectors) | Proof: Prop. column, Prop. sector, Prop. duality, Cor. D(S)=w*(S) (report/proof sections 01, 05). Duality now also covers reversed Z gadgets (all gadgets) by K-invariance of the reversed columns. Independent Stim builder `proof/checks/stimlib.py` (shares only the supports): `stim_columns.py` gives D_X = D_Z = w*(S) on D3 (10 circuits), 45 D5 schedules (180 circuits) and 6 D7 schedules (24 circuits), with whole-gadget orders, random CNOT-level interleavings, idle and data noise, reversed and flag-free Z gadgets; 0 mismatches. twoflag_stim exact DEM search agrees on all 17,664 D7-valid at d=7 and d=9 (A, AX, B2, B3), 40,140 D5 and 2,000 random D7 schedules; the combined both-sector depolarizing circuit agrees on ~11k D5/D7 and 34 D9 cases. The DEM solver compares full detector keys (the earlier 64-bit-hash identity is fixed; the exact-key version reproduces it on 2,280 DEMs) | 2026-11-29 |
| C3 | Passing the one-round model implies passing for R noisy rounds plus transversal readout (lower bound), with equality under sub-rounds | verified (proof T6 + Stim), for interleavings satisfying the crossing condition | Proof T6 (report/proof section 05) needs the crossing condition added to Assumption A6 (rounds): for every X-check j and Z-check k, the number of shared qubits whose Z-check CNOT precedes the X-check CNOT is even; otherwise noiseless ancilla outcomes are random and the D_{t,j} are not detectors (Lemma noiseless round). `multiround_stim.py`: determinism iff crossing condition on 714 circuits (282 nondeterministic), d_circ >= w* on 160 circuits, equality under XZ/ZX (also reversed / flag-free Z gadgets) and in all 80 tested non-sub-round cases. twoflag_stim B R=2,3 equal Exp A on all 17,664 D7-valid at d=7, 9. The direct proof does not use BHK Thm VI.2 | 2026-11-29 |
| C4 | Within the legacy 714 x 8! space, exactly 679,680 schedules preserve d=5 | verified | Reproduced by a legacy port, an independent Python reference and a Python Stim-style model. Distance histogram 2: 1,209,600, 3: 10,198,080, 4: 16,701,120, >=5: 679,680 | 2026-11-29 |
| C5 | Within the legacy 714 x 8! space, exactly 16,128 schedules preserve d=7 | verified | Full sweep with the legacy port (17 shards, about 21 min). Independent Python reference agrees on 6,750 sampled schedules | 2026-11-29 |
| C6 | D7-valid is a subset of D5-valid (714 space) | verified | 0 exceptions over the full lists | 2026-11-29 |
| C7 | Time reversal (pi -> pi o omega, P -> P^R) preserves the per-key minima K_b and hence w*; the valid sets are closed under it with no fixed point | verified (proof T3(a), (c)) | Lemma complement checked on all 2,970 labelled placements at pi = id, exhaustive over (pi, P) by T2(a). The tables themselves differ: kappa_{omega,P^R} != kappa_{id,P} for 915 of 954, and kappa_{omega,P^R} = kappa_{id,P} o complement for 0 of 954 (`reversal.py`). Closure on the certified D5/D7/D9 lists | 2026-11-29 |
| C8 | The 714 legacy placements are the complete two-flag schedule space | **refuted** | There are 954 distinct flag interleavings (mod flag swap). 240 are missing, and some of them preserve D5 (example: `d f1s d d d f2s d d d f2e f1e d` with pi=[6,0,3,4,1,5,2,7]) | 2026-11-29 |
| C9 | The old D9 Stim/SAT results show D9 distance 9 | **refuted** | The D9 Stim X-check gadgets use the wrong CNOT direction, so the X checks measure nothing and "9" is just the code distance | 2026-11-29 |
| C10 | The stored D5 SAT solution (`d5_solution.txt`, cost 5) matches the current D5 circuit | **refuted** | The current default circuit has distance 4, with an explicit witness | 2026-11-29 |
| C11 | Over the full 954 x 8! space: D5 794,880, D7 17,664, D9 14,592 valid schedules (mod reversal: 397,440 / 8,832 / 7,296) | **verified (computer-assisted certificate)** | `certify/`: every one of the 38,465,280 schedules at each d is either a verified explicit bad set (< d faults) or re-proved valid by an independent exhaustive meet-in-the-middle search in certcheck.cpp (no shared code with twoflag). Re-certified 2026-11-29 06:43 on checker source SHA-256 718043172e73… and generator 2d77c8e4…f8d7 (summary `certify/results/certificate_summary.json`); valid-list SHA-256 D5 418f3cd9…, D7 f28b3a49…, D9 d9a6ef0a…. The recorded git head a9eb9f0 does NOT contain certify/ or twoflag/ (untracked); the file hashes are the provenance until they are committed and re-certified. `proof/checks/certificate_summary.py` re-checks the summary, the source hashes, the checker supports and the report values. Trust base: certcheck.cpp, its hard-coded problem statement, run_certification.py distance_record, compiler, hardware | 2026-11-29 |
| C12 | Two-flag schedules exist that preserve d=9 | verified | 14,592 certified; Stim exact Exp A, AX, B2, B3 give 9 on every one | 2026-11-29 |
| C13 | d=3 (Steane) is trivially fine: there are no weight-8 checks, and the single-flag weight-4 gadgets preserve distance 3 | verified | twoflag (Python and C++), xv, and Stim Exp A/B all give 3; a bare weight-4 gadget drops it to 2 | 2026-11-29 |
| C14 | A schedule affects the verdict only through its local toll table kappa_S on F_2^8 (one per weight-8 block), and kappa_{pi,P}(E) = kappa_{id,P}(pi^-1 E) | verified (proof T1, T2) | Proof sections 03; Stim-based brute force over the physical circuit agrees with T1 on 500 D5 and 85 D7 schedules (`reduction.py`) and on 5 D9 schedules incl. 2 with w*=8 (`reduction_d9.py`). 547 distinct base tables with location 0 included (588 without it; 508 modulo E ~ E + 1_8, the coarsest invariant the verdict depends on), 470 S_8 orbits | 2026-11-29 |
| C15 | One flag per weight-8 check cannot preserve d>=5 (Pato-Tansuwannont-Brown 2403.09978 App. B no-go) | verified (d=5, 7, 9) | Prop. nogo (proof section 04): over all 45 single-flag placements and the flag-free gadget x 8!, the single-block upper bound on w* is at most 4 / 6 / 8 for D5 / D7 / D9, so no such gadget is valid; D5 histogram {2: 172,800, 3: 918,720, 4: 763,200} (exact, B=1). Also `twoflag.analysis.literature` and the auditor census (36 admissible windows: 2: 115,200, 3: 688,320, 4: 648,000) | 2026-11-29 |
| C16 | Our criterion = Pato "distance-preserving" = distinguishability of F_t (Tansuwannont-Leung Prop. 1, d=2t+1), given F2-linear XOR flags, closed per-location fault sets and a perfect later syndrome | verified (proof T7) | Proof section 02: one-round F_t; the decoder assumption (full flag pattern) is needed only for the look-up-decoder corollary, not for the equivalence; Remark TLmulti extends it to R rounds with the cumulative flag vector. `tl_equivalence.py` checks the column-model content; the physical side is C2. Coarse "which gadget flagged" decoders fail (`coarse_flags.py`) | 2026-11-29 |
| C17 | Two-flag-qubit octagon gadgets are never Chamberland-Beverland "2-flag circuits" (0 of 2,970), so the result lies outside the CB sufficient-condition framework | verified (two implementations) | Prop. cb (proof section 02, `cb_contrast.py`) and `twoflag.analysis.literature`: 2,358 placements fail with one fault, 612 with two; among the 612 a hook plus a flag-measurement flip violates for 512 and two hooks for 610 (510 both, 2 only the first, 100 only the second). 3-flag count 1,056 of 270,270. Rests on our reading of CB Def. 6 | 2026-11-29 |
| C18 | Novelty: no prior work shows two flag qubits per octagon suffice at d=5,7,9 for 4.8.8, or counts such schedules | supported | 53-entry verified bibliography; residual risks: Du et al. 2024 (paywalled), Takada-Fujii gadget, Pato PhD thesis | 2026-11-29 |
| C19 | D9-valid ⊂ D7-valid ⊂ D5-valid (954 space); 3,072 schedules are D7-valid but not D9-valid, all with w*_D9 = 8 | D7, D9 ⊆ D5: proved (Cor. nest, lifting lemma); D9 ⊆ D7: computer-assisted (Cor. nest97 = single-block lifting + Fact singleblock) and certified (inclusion of certified lists); w*_D9 = 8: computation of T1 + Stim | Inclusions between the certified lists (`certificate_summary.py`). The certificate gives only w*_D9 <= 8 for the 3,072 (8-fault witnesses); the value 8 rests on the T1 DP (`counts_d9.py`, all 3,072), the physical-circuit brute force of `reduction_d9.py` (samples) and twoflag_stim exact search (all 3,072) | 2026-11-29 |
| C20 | The 954 placements are complete for "one syndrome ancilla, two flags each coupled twice"; flags with empty windows add no valid schedules | verified (proof T4 with Lemmas A, B; finite checks) | 954 reproduced by 4 independent enumerations; Lemmas A/B proved in report/proof section 04 (stated for schedules, single-flag case included) and checked exhaustively (`lemma_a.py`, `lemma_b.py`); T4(a) argued directly from the single-block bound. The legacy 714 are characterised exactly (Definition legacy, Prop. census): all classes except the 168 nested classes with one shared first/last gap and the 72 classes with two shared gaps (`placement_census.py`) | 2026-11-29 |
| C21 | Validity is per-block local: a schedule is valid iff each weight-8 block b satisfies kappa_S(E) + m_d^b(E) >= d for all E, where m_d^b is the local distance to the nearest nontrivial logical | verified (computer-assisted, two implementations) | Necessary by T1; sufficient on the 954 x 8! space by exhaustive computation compared with the certified lists (Fact singleblock, `proof/checks/single_block.py`; also `twoflag.analysis.structure`). Multi-block bad sets lower w* of many invalid schedules (D7 single-block minimum histogram {4: 4,008,960, 5: 23,105,344, 6: 11,333,312, 7: 17,664} vs verified minimum-weight witnesses (upper bounds on w*) {3: 924,216, 4: 9,490,528, 5: 22,297,824, 6: 5,735,048}) but never decide validity | 2026-11-29 |
| C22 | There are two block types (boundary, interior) with m_d^b = (d-5) + mu_type, so the required toll is d-independent; D5 = boundary, D7 = interior ∩ boundary', D9 = interior ∩ interior' | supported | `twoflag.analysis.structure`; the step "two D9 interior conditions imply the D7 boundary one" is computational only | 2026-11-29 |
| C23 | Validity-preserving label groups L_d have orders 720 / 8 / 32 (d=5/7/9); orbits under <L_d, reversal>: 552 x 1440, 1,104 x 16, 224 x 64 + 8 x 32 | verified (recomputed by auditor from certified lists) | `twoflag.analysis.symmetry`; auditor `sym_check.py` | 2026-11-29 |
| C24 | Every valid placement (all d) has one flag window starting in gap 0-1 and one ending in gap 7-8 (335 of 954 placements have this) | verified | analysis + auditor recomputation | 2026-11-29 |
| C25 | Restricted to the legacy 714 placements, the certified valid sets have 679,680 / 16,128 / 13,056 schedules (d=5/7/9); the 240 extra placements add valid schedules but no new CNOT order pi (distinct valid pi: 21,600 / 1,744 / 1,376, all already realised inside the 714) | verified (from certified lists) | Recomputed from `certify/results/d{5,7,9}_valid.txt.gz` with the canonical-to-legacy map; the d=5,7 values reproduce C4, C5 independently | 2026-11-29 |

## Log

### 2026-11-29: Iteration 6, repo cleanup, committed certificate, final report

- **Cleanup (commit 34a8369).** Tag `archive/pre-cleanup` (local) on a9eb9f0 keeps all legacy code. Removed stim_analysis/, scripts/, slurm_jobs.py, superseded two-flag C++ experiments, old diagrams, the 33 MB exe (tree only). Pato et al. release moved to baseline/, restored to the imported content plus platform build fixes; it builds and 66/71 C++ tests pass (the 5 failures need JSON configs that were never committed), 34/34 baseline Python tests pass. New README, CREDITS, pyproject.toml, hpc/ SLURM templates, docs/earlier/.
- **Research code committed (5ccb9be).** twoflag, certify, twoflag_stim, analysis, proof, report, tests.
- **Certificate on the committed tree.** certcheck gained an `h <= 4` guard and control-character escaping; full re-certification on 5ccb9be: certified, counts unchanged, checker SHA-256 718043172e73…, generator 2d77c8e4…, no uncommitted source changes (the provenance flag now ignores the run's own output files). Supplementary minimum-witness histograms for d=5,7 re-run on the current checker; the d=9 minimum stage exceeded the 25-min stage cap (open; the value w*=8 for the 3,072 D7∖D9 schedules rests on the T1 DP plus exact Stim distances, the certificate gives ≤ 8).
- **New register row C25** (legacy-subspace counts and "no new π"), recomputed from the certified lists.
- **Proof nits closed.** SUPPORTS equality sub-check (proof vs twoflag), stimlib sharing statement, sample sizes for T6 Stim corroboration, "certified" → "verified (upper bounds)" for minimum witnesses, stale legacy paths.
- **Final report** `report/main.tex` (~60 pp.): Part I results, method, verification architecture, structure, multi-round, literature, limitations, reproducibility; Part II the full proof; Part III history. Three referees (accuracy, math, build) then a revision; certified values come from `certvalues.tex` macros, never hand-copied.
- **Open.** D9 minimum-witness run (DCC); structural proof of D9 ⊆ D7; d_circ = w* for arbitrary interleavings; C22 supported only; push of branch and tag pending owner approval; "UCC" in the owner's request is unresolved (read as "QEC").

### 2026-11-29: Iteration 5, referee round on the written proof (report/proof)

- **What.** Five referee reports on report/proof (model, reduction, symmetry, multi-round, computation/structure) were addressed; the proof and the machine checks in proof/ were revised.
- **Model.** Assumption A6 (rounds) now carries the *crossing condition*; Lemma "noiseless round" proves, by pulling back the ancilla observables through the whole round, that the ancilla outcomes are deterministic iff every crossing count is even, while flags, stabilizers and logicals are preserved for every interleaving. T6 now assumes the condition (the one-round model does not need it). Also: linearity of effects at one location and X/Z parts of measurement flips (A7), A9 restated (ideal input, revealed syndromes), remark on idle and Hadamard locations, uniform labelling stated after A2, global key K = (key(delta), phi) with bad meaning K = (l, 0).
- **Corrections.** The claim that the single-block conditions are "necessary but not sufficient" for D7/D9 was false: on the 954 x 8! space they select exactly the valid schedules (C21 → verified). D9 ⊆ D7 is now computer-assisted via single-block lifting (C19). Exact statistics replace sampled ones (shell coverage 75.71 / 91.07 / 97.54 / 100 %, tight patterns 10..23, mean 15.147 over all 794,880). C7 restated (tables differ under reversal for 915 of 954; only key minima agree). The legacy 714 are now defined and characterised exactly (C20).
- **New checks (proof/checks).** `stimlib.py` (independent Stim builder from the text), `stim_columns.py`, `multiround_stim.py` (determinism iff crossing condition; T6 on Stim circuits), `reduction.py` now also against the Stim DEM, `reduction_d9.py` (first brute force of T1 at D9; w* = 9 and 8 confirmed), `single_block.py`, `certificate_summary.py`; `d5_local.py` made exhaustive; `lifting.py`, `placement_census.py`, `orbit_expansion.py`, `reversal.py`, `cb_contrast.py`, `code_properties.py`, `d3_base.py`, `duality.py`, `counts_crosscheck.py` strengthened.
- **Certificate values.** The report no longer has hand-copied or placeholder certificate values: `proof/make_certvalues.py` generates `report/proof/certvalues.tex` from `certify/results/certificate_summary.json`, and `certificate_summary.py` fails if it is stale or if the summary disagrees with the sources on disk. Provenance is by SHA-256 because certify/ and twoflag/ are untracked at the recorded head a9eb9f0 (open: commit them and re-certify). The D5/D7 supplementary minimum-witness histograms were made with the previous checker build (flag ran_on_current_sources = false).
- **Certification run (re-run 2026-11-29 06:43, by the certify workflow).** All three stages (witness stream, certcheck verification, exhaustive re-proof of valid claims) ran on the current sources for d = 5, 7, 9: checker certcheck.cpp SHA-256 718043172e73…, generator twoflag.cpp SHA-256 2d77c8e4…f8d7, Apple clang 21, -O3, 18 cores. Coverage 38,465,280 lines per d, 0 missing / duplicated / malformed; witnesses verified = invalid; exhaustive = valid (D9 exhaustive stage sharded, 3 shards, 444.6 s). Valid-list SHA-256s unchanged from Iteration 4. Summary `certify/results/certificate_summary.json` (SHA-256 0899ed04…5613); `proof/checks/certificate_summary.py` re-checks it against the sources and the lists on disk. The recorded head a9eb9f0 does not contain certify/ or twoflag/ (untracked), so the source hashes are the provenance.
- **Status.** `proof/run_all.py`: 36/36 check scripts pass, 310 sub-checks (`proof/results/checks_summary.json`); report/proof compiles without errors, undefined references or overfull boxes (30 pages).
- **Open.** Commit certify/ and twoflag/ and re-run the certification on the committed tree; re-run the supplementary minimum-witness stage on the current checker; twoflag docstrings still call location 0 "the zero column" (it has zero key and zero flags, data part 1_8).

### 2026-11-29: Iteration 4, hardening, certificate, both sectors, structure analysis

- **Certificate (`certify/`).** Independent checker certcheck.cpp (841 lines, never imports twoflag) verifies an explicit bad set for every invalid schedule and re-proves every valid one by exhaustive meet-in-the-middle; coverage counted per schedule. Certified D5 794,880, D7 17,664, D9 14,592 (C11 → verified). Valid-list SHA-256: D5 418f3cd9…, D7 f28b3a49…, D9 d9a6ef0a…. Auditor re-ran it from scratch with identical hashes and fed 19 corrupted witnesses, a false V claim, and a tampered stream: all rejected.
- **Review fixes.** C++ `--schedules` input validation, threads ≥ 1, atomic build, extra M-table tests at d=7,9, D9 Stim cross-test in the repo, verify.py scope/assumption docstring, results un-ignored.
- **Stim, both sectors.** Flagged Z gadgets + Z-sector experiment (AX), and a combined depolarizing both-observable circuit. All 17,664 D7-valid run at d=7 and d=9 in Exp A, AX, B2, B3: 14,592 give 9 and 3,072 give 8, row by row (C2 → verified both sectors; C3 strengthened).
- **Analysis (`twoflag/analysis`, `figures/`).** Pato App. B no-go reproduced exactly (C15), CB Def. 6 0/2,970 (C17), per-block locality and two universal block types (C21, C22), symmetry groups and orbits (C23), flag-window property (C24), the factor 256 explained as 48·k multiplicity × orbit sizes (no free group action). Six figures via `python -m twoflag.analysis.make_figures`.
- **Audit follow-ups.** certcheck `json_escape` now escapes control characters (fails-closed bug); certification re-run on the new source. `figures/analysis_summary.json` un-ignored.
- **Tests.** 157 passed (full suite incl. slow) in 212 s.

### 2026-11-29: Iteration 3c, clean verifier, Stim cross-check, reconcile, adversarial review

**What:** Built `twoflag/`, the canonical verifier. It holds the codes, the 954 placements with the legacy map, columns, kappa/M tables, a decomposition verifier, an independent brute-force checker and a dependency-free C++ sweep. 62 tests pass.

Built `twoflag_stim/`: physical Stim circuits with an exact C++ hyperedge-DEM search (21 tests). A reconcile agent re-ran everything with its own independent checker, and two adversarial reviewers (code, math) tried to refute exactness.

**Results:**
- **Sweeps:** D5 794,880, D7 17,664, D9 14,592 over 954 x 8!, in about 2 s each (the legacy D7 sweep took about 21 min).
- **Legacy sets reproduced exactly:** 679,680 and 16,128, with 0/0 row diffs.
- **D9 is new:** 14,592 distance-preserving schedules.
- **No new orders:** the 240 placements the legacy code skipped add 115,200 (D5) and 1,536 (D7/D9) valid schedules, but no new CNOT orders.
- **Nesting:** D9 ⊂ D7 ⊂ D5. All sets are closed under reversal, and no schedule is its own reverse.
- **Reviews:** no blockers and no majors.
  - Minor issues: a 64-bit-hash-only identity in the DEM search (a collision could overstate a distance), missing input validation and a possible 0-thread default in the C++ CLI, a non-atomic build, missing in-repo D9 cross-tests, a Stim harness that covers only the X sector, and results files that are gitignored.
  - Proof gaps to close: empty-window placements (Lemmas A and B), a realisability assumption needed for exactness, explicit scope assumptions, the reversal lemma stated at the level of key-minima, and counts that include fault-equivalent circuits (547 distinct base kappa tables).

**Speedup:** about 600x on D7 (21 min → 2 s). It comes from the kappa-table decomposition plus S_8-orbit and table memoisation.

### 2026-11-29: Iteration 3b, literature sweep and definitions alignment

**What:** Four parallel literature sweeps plus a synthesis that checked contested points against the primary text. Outputs: `report/literature_review.md` and `report/references.bib`, with 53 entries and arXiv ids checked against the arXiv API.

**Findings that change the plan:**
- **Baseline no-go.** Pato-Tansuwannont-Brown (2403.09978, App. B) prove one flag per octagon fails for every d>=5. Two flags is the minimal open case. Reproducing it is now a regression test (C15).
- **Our definition is Pato's distance-preserving notion.** It is equivalent to distinguishability via Tansuwannont-Leung Prop. 1 (C16). It is not Chamberland-Beverland's notion: our gadgets are never CB 2-flag circuits (C17).
- **Decoder caveat.** The certificate assumes a decoder that conditions on the full 2-bit flag pattern of each octagon.
- **Stim's search is an upper bound only.** `search_for_undetectable_logical_errors` is heuristic. An exact cross-check needs MaxSAT on `shortest_error_sat_problem` or an exact MITM on the DEM, so the Stim cross-check must be audited for exactness.
- **Multi-round (C3).** Needs Beverland-Huang-Kliuchnikov Thm VI.2 or an exact multi-round computation. (Superseded in Iteration 5: direct proof T6 under the crossing condition, no appeal to BHK.)
- **Competing work.** Shutty 2609.21376 has full-distance 4.8.8 superdense circuits (no dedicated flags) at d=3,7,11,15 and leaves d=5,9 open. Chamberland-Beverland and Liou-Lai use three flags per octagon at d=5.
- **"UCC".** No match in the literature; read as "QEC" for now and to be confirmed with the owner.

### 2026-11-29: Iteration 3, independent verification and clean rebuild (in progress)

**What:** Started building a clean `twoflag/` package on branch `two-flag-proof`:
- the full 954-placement space, with a map to the legacy 714
- a toll-table (kappa) verifier, with a brute-force checker for cross-checks
- a dependency-free C++ sweep

Also started an independent Stim circuit-level check (`twoflag_stim/`) that uses correct CNOT directions and covers one round and several rounds.

**Why:** Verify C2 to C5 independently of the legacy code, close the coverage gap (C8), and make D9 tractable (C12) through the decomposition in C14.

**Environment:** Created a project `.venv` with uv (Python 3.11.15, stim 1.16.0, numpy, scipy, pytest, pymatching, sinter).

**Decisions (owner):**
- Old exploratory code: tag the current state as `archive/pre-cleanup`, then delete it from the branch.
- The 33 MB `.exe`: delete from the tree only, with no history rewrite.
- Balint's original release: move under `baseline/`.

**Compute policy:** Local runs stay at a few minutes or less. Exhaustive D7/D9 runs over the old method go to DCC SLURM, and only after the owner approves.

### 2026-11-29: Iteration 2, mapping and adversarial audit of the legacy verifier

**What:** Mapped the legacy C++ (`fingerprint_config_check.cpp`, `flags.h`) and the Python/Stim code, and audited the fault model.

**Findings:**
- The model is sound (C2), the meet-in-the-middle search and dedup are correct, and the historical `spark_logical` bug is not on the counting path. It is still live in `verify_d5_configs.cpp`.
- C4 and C5 were reproduced exactly; full sweeps of the legacy port ran locally.
- The coverage gap was found (C8), and the D9 Stim circuits were found wrong (C9, C10).
- "Syndromes correctly aligned" means that the flags of the X-check gadgets are paired with Z-check syndromes, with one noisy round followed by a perfect readout.
- No result CSVs were ever committed. The original D5/D7 lists live only on DCC (`/hpc/group/brownlab/jw927/...`). Provenance is now recomputed locally.

### 2026-04 (reconstructed from git history): Iteration 1, packed-signature verifier and boundary-toll report

- `fingerprint_config_check.cpp` (an exact packed-signature verifier with below-distance meet-in-the-middle).
- `docs/two_flag_boundary_toll_report.tex`: danger-shell criterion and boundary-kernel toll for D5. It cites the D5 and D7 counts, and says D9 had only sampled evidence.
- Commits `56e6cd8` and `a875210`; generated results were removed in `86e768c`.

### 2025-06 to 2026-03 (reconstructed): exploration phases

- **2025-06:** Steane [[7,1,3]] circuit-level model in Stim (d=3).
- **2025-06 to 2025-10:**
  - D5, D7 and D9 two-flag Stim circuits.
  - SAT, MaxSAT, z3 and OR-tools attempts.
  - A Python D5 exhaustive search.
  - The "twist" for intersecting flag pairs (`d0cece7`).
- **2025-12:**
  - The C++ double-flag effective matrix (`a515949`).
  - The `spark_logical` distance-2 bug fix (`e040787`; explained in the deleted `docs/spark_logical_bug_explanation.md`).
  - C++ and Python `config_search`; the DCC sharded searches that produced the original counts.
- **2026-02 to 2026-03:**
  - The two-flag decoder layouts.
  - D5/D7 Monte Carlo at p=0.0003 (400-job SLURM).
  - Shortlist and class analysis.

### Baseline

The repository began as the code release for Pato, Tansuwannont and Brown,
"Concatenated Steane code with single-flag syndrome checks"
(arXiv:2403.09978). The C++ release came in with commit `ce5cd74` and the
Python package with `cad5aa7`.
