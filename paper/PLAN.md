# Plan for the paper

Compiled 2026-11-30. Target: Physical Review A, Regular Article (see `paper/VENUE.md`),
REVTeX 4.2, 12-16 two-column pages plus appendices, with Supplemental Material and a public
code and data archive. Paths are relative to the repository root unless absolute.

## 0. Conventions used in this plan and required in the paper

Every sentence of the paper that makes a claim must show which of four kinds of evidence it
has. The plan tags each claim accordingly; the paper should use the same four words
consistently and define them once at the end of the introduction.

| Tag | Word in the paper | Meaning |
|---|---|---|
| **[P]** | proved | written proof in `report/proof/*.tex` (to become the Supplemental Material), statement and sketch in the article |
| **[C]** | computer-certified | decided schedule by schedule by `certify/certcheck.cpp`; recorded in `certify/results/certificate_summary.json` |
| **[A]** | computer-assisted | exhaustive computation by code outside the certificate's trusted checker (the `twoflag` package, `proof/checks/*.py`) |
| **[N]** | numerically corroborated | agreement with the independent Stim pipeline or with other tools; evidence, no claim rests on it |
| **[S]** | supported / conjectured | evidence that is not exhaustive or not independent; stated as an observation or a conjecture |

Sources of truth, in this order: `certify/results/*.json`, `RESEARCH_LOG.md` (claims C1-C25),
`report/proof/*.tex` and `report/sections/*.tex`, the READMEs, `figures/analysis_summary.json`,
`figures/report/report_numbers.json`. All numbers in the paper are printed from generated
macros, as the internal report does (`proof/make_certvalues.py` writes
`report/proof/certvalues.tex` from the certificate summary); no number is typed by hand.

Two places where the internal report is behind the certificate (found while writing this
plan; the paper must follow the certificate):

- `report/sections/00_abstract.tex` says the checker has "about 850 lines". The certified
  checker is certcheck 2.0, 2,177 lines (`certify/certcheck.cpp`; about 520 comment lines and
  475 lines of self-test and SHA-256 according to `certify/README.md`), and it now proves each
  valid schedule by two methods.
- `report/sections/09_limitations.tex` says the value 8 for the 3,072 schedules of V7 minus V9
  "rests on the reduction and on the Stim computation, not on the certificate". Since the
  re-certification of 2026-11-30 (`certificate_summary.json`, key
  `distances.9.gap_exact_weight`, `certified: true`) the lower bound is certified by both
  methods of the checker (`certify/results/d9_gap_lower_bound.json`,
  `d9_gap_lower_bound_mitm.json`), and the upper bound by the 8-fault witnesses of the stream.

Facts from the task brief, checked against the files:

| Fact | Checked in | Result |
|---|---|---|
| space 954 x 8! = 38,465,280 | `certificate_summary.json` `distances.*.space` | confirmed |
| valid 794,880 / 17,664 / 14,592 | same, `counts` | confirmed |
| every schedule settled; invalid by XOR-verified bad set; valid by two exact methods that agree | `witnesses_verified`, `coverage` (0 missing, 0 duplicated), `valid_proved_by_block_method`, `valid_exhaustively_verified`, `methods_agree_on_every_valid_schedule` | confirmed for d = 5, 7, 9 |
| V9 in V7 in V5 | RESEARCH_LOG C19; `proof/checks/certificate_summary.py` | confirmed; inclusion into V5 is [P], V9 in V7 is [A] and holds between the certified lists |
| the 3,072 schedules of V7 minus V9 have minimum bad weight exactly 8 | `distances.9.gap_exact_weight` | confirmed, [C] |
| d = 3 has no weight-8 check | RESEARCH_LOG C13 | confirmed |
| single flag cannot preserve d >= 5, reproduced | RESEARCH_LOG C15, `figures/analysis_summary.json` | confirmed; see weak spot W9 for which enumeration is quoted |
| R-round extension under a crossing condition | RESEARCH_LOG C3, `report/proof/05_multiround.tex` (T6) | confirmed |
| Stim agrees on all 17,664 V7 schedules at d = 7 and 9 "in both sectors and for 1-3 rounds" | `twoflag_stim/README.md`, `twoflag_stim/results/d7valid_at{7,9}__*.json` | **needs a more precise wording**: experiments A (X sector, one noisy round), AX (Z sector, one noisy round), B2 and B3 (X sector, two and three noisy rounds). Z-sector multi-round runs exist only on samples (40,140 d = 5 schedules and 2,000 random d = 7 schedules, experiment B2 in the X basis). See W6. |
| 0 verdict mismatches on 6,700 schedules against the legacy checker and `spark_logical` | scratchpad `compare_baseline/REPORT.md` section 3b | confirmed (4,500 at d = 5, 2,200 at d = 7; samples) |
| structure: per-block locality, two block types, label groups, flag-window property | RESEARCH_LOG C21 [A], C22 [S], C23 [A], C24 [A] | confirmed with these statuses |
| d = 11 and structural proofs | scratchpad `research_d11/`, `research_theory/` | no `REPORT.md` in either directory on 2026-11-30; nothing used; placeholders in Sections IX and Appendix F |

## 1. Title options

1. **Two flag qubits per octagon suffice for distance-preserving syndrome extraction in the
   4.8.8 color codes of distance 5, 7 and 9** (states the result and its range; recommended).
2. Two-flag syndrome checks for the 4.8.8 color codes: an exhaustive, certified classification
   up to distance 9.
3. Distance-preserving two-flag syndrome extraction for the square-octagon color code.
4. Exhaustive classification of two-flag syndrome-extraction schedules for 4.8.8 color codes.

Avoid "optimal", "minimal overhead" and any title without the distance range. "Two flags are
necessary and sufficient" is accurate only together with the parent paper's no-go and only for
this gadget family and d = 5, 7, 9; keep it for the abstract, with attribution.

## 2. Contribution in one paragraph

Pato, Tansuwannont and Brown proved that one flag qubit per stabilizer generator cannot
preserve the distance of any 4.8.8 triangular color code with d >= 5. We treat the next case:
each weight-8 check is measured with one syndrome ancilla and two flag qubits, each flag
coupled by two CNOTs, the same schedule on every octagon, and a fixed single-flag gadget on the
weight-4 checks. A schedule is a placement of the four flag CNOTs among the eight data CNOTs
(954 placements up to exchanging the flags; we prove these are all that matter) together with
an order of the data CNOTs, 38,465,280 schedules in all. In the one-round fault model of the
parent paper (one noisy round of flagged gadgets followed by a perfect syndrome readout; any
set of fewer than d faults with trivial syndrome and trivial flags must act trivially), we
decide every schedule at d = 5, 7 and 9: exactly 794,880, 17,664 and 14,592 schedules preserve
the distance, the three sets are nested, and the 3,072 schedules valid at d = 7 but not at
d = 9 fail by exactly one fault. The result is computer-certified: each invalid schedule
carries an explicit fault set checked by direct propagation, and each valid one is proved by
two exact searches in a checker that shares no code with the program that found the
schedules. We prove that the one-round criterion is equivalent to Tansuwannont-Leung
distinguishability, that it lower-bounds the circuit distance of an R-round memory experiment
whenever the interleaving of X- and Z-check gadgets satisfies a parity ("crossing") condition,
with equality when the two gadget types run in separate sub-rounds, and that validity reduces
to a min-plus condition on one 256-entry table per octagon, which decides the whole space in
seconds. Exact circuit-level distances computed from Stim circuits agree on every schedule
tested. The valid schedules have a simple signature (one flag window opens before the first
data CNOT and one closes after the last), and validity is decided octagon by octagon; we
observe, but do not prove, that octagons come in two types whose requirements do not depend on
the distance. Not covered: schedules that differ between octagons, other code families,
d >= 11, logical error rates.

## 3. Format decisions

- `\documentclass[aps,pra,reprint,superscriptaddress,longbibliography]{revtex4-2}`; BibTeX with
  `apsrev4-2.bst`; bibliography entries only from `report/references.bib` (53 verified
  entries) or verified online. TeX Live 2026 has revtex4-2, quantikz, pgfplots, siunitx,
  booktabs (checked with `kpsewhich`).
- Author: Michael Wang. `\newcommand{\affilTODO}{...}` defined once at the top of `main.tex`
  with a visible comment; no e-mail address in the draft (APS will require a contact e-mail at
  submission; see VENUE.md Section 3).
- Files under `paper/` only: `main.tex`, `sections/*.tex`, `figures/` (generated PDFs and
  TikZ sources), `scripts/` (figure and macro generators that read the tracked result files
  and write only inside `paper/`), `values.tex` (generated macros), `refs.bib` (subset copied
  from `report/references.bib`), `supplement/` (wrapper that builds the Supplemental Material
  from `report/proof`), `latexmkrc`.
- Theorem environments: Theorem, Proposition, Lemma, Corollary for [P]; "Result" for [C]
  statements (certified computation, with the trust base named in the statement);
  "Observation" for [A]; "Conjecture" for [S]. This keeps the four kinds visibly apart.
- Page budget: main text 14 pages, appendices 4-5 pages, about 60 references.

## 4. Section-by-section outline

For each section: purpose, the claims with their tags, the evidence in the repository, and the
figures and tables it needs (numbered F1-F11 and T1-T6; defined in Sections 5 and 6).

### Abstract (about 200 words)

The no-go of the parent paper; the two-flag gadget family and the size of the space; the model
in one clause; the three counts with "computer-certified"; nesting; equivalence and multi-round
theorem in one sentence; Stim corroboration in one clause; one sentence on what is not covered.

### I. Introduction (1.3 pages)

Purpose: the problem, what was known, what is new, how each result is supported.

- Hook errors and flags; weight-6 faces need one flag (Chamberland-Kubica-Yoder-Zhu;
  Tansuwannont-Leung Thm. 2), weight-8 faces do not (Pato et al. App. B). Citations only, no
  claim of ours.
- Known positive results for 4.8.8 at d = 5 use three flags on the octagon in the
  Chamberland-Beverland framework (CB Fig. 7b; Liou-Lai). Full-distance 4.8.8 circuits without
  dedicated flags exist at d = 3, 7, 11, 15 as a preprint (Shutty), with d = 5, 9 stated as
  open there. Evidence: `report/literature_review.md` sections 1-2 (primary texts read).
- Our question and answer; list of contributions, each with its tag.
- Novelty statement, worded as "we are not aware of" and nothing stronger. [S], RESEARCH_LOG
  C18, with three named residual risks to close first (VENUE.md Section 8).
- Paragraph "Status of the claims" defining proved / computer-certified / computer-assisted /
  numerically corroborated / conjectured.
- T1 (results at a glance) may sit here if space allows; otherwise in Section III.

### II. Setting (2 pages)

Purpose: everything needed to state the result, self-contained.

1. Codes. The 4.8.8 triangular patches of distance 5, 7, 9: n = 17, 31, 49; one, three and six
   octagons; self-dual CSS, k = 1. [A]: RESEARCH_LOG C1 (two independent scripts; the checker
   re-validates commutation, n odd, even weights, k = 1; `proof/checks/code_properties.py`).
   The paper must give a coordinate construction of the patch, the supports in the
   Supplemental Material, and the local labelling 0-7 of each octagon (W2). **F1.**
2. Gadgets and schedules. Weight-4 gadget `D F D D F D` (fixed); weight-8 gadget with two
   flags; placement P (12-letter word over D, 1, 2), data order pi; the same (P, pi) on every
   octagon through the local labelling. `report/proof/01_model.tex` Defs. schedule, admissible;
   Assumptions uniform, xgadget, flags, zgadget. **F2.**
3. Fault model and criterion. Single-location faults: X on a data qubit, X on the syndrome
   ancilla before any of its CNOTs, flag-measurement flip (the full list and why other faults
   reduce to these: `report/proof/01_model.tex` Assumptions faults, closure; Lemma single-fault
   mapping). One noisy round, perfect later readout ("aligned syndromes", Assumption aligned).
   Definition: a schedule *preserves distance d* if no set of fewer than d faults has zero
   syndrome, zero flags and a nontrivial logical effect (Pato et al. Sec. III;
   `report/proof/02_criterion.tex` Def. dp). Column picture: each fault is a vector (parity,
   syndrome, flags); a bad set is a set of columns that sums to (1, 0, 0). **F3.**
4. Proposition 1 [P]: the column model equals the one-round X-sector fault distance of the
   physical circuit; the Z sector is equal by duality. `report/proof/01_model.tex` Prop.
   column; `05_multiround.tex` Props. sector, duality, Cor. Dws; RESEARCH_LOG C2. [N]:
   `proof/checks/stim_columns.py` (D3 10 circuits, 45 D5 schedules = 180 circuits, 6 D7
   schedules = 24 circuits, 0 mismatches).
5. Proposition 2 [P]: equivalence with distinguishability of F_t, d = 2t + 1
   (Tansuwannont-Leung Prop. 1), and the look-up-decoder corollary, which needs a decoder that
   sees every flag bit. `report/proof/02_criterion.tex` (T7), RESEARCH_LOG C16;
   `proof/checks/tl_equivalence.py`, `coarse_flags.py` (coarse "which gadget flagged" decoding
   fails).
6. The schedule space is complete. Proposition 3 [P, with finite checks]: 954 placements up to
   exchange of the flags; flags with an empty window add no valid schedule; the count 954 was
   reproduced by four enumerations. `report/proof/04_symmetry.tex` (Prop. census, T4, Lemmas
   A, B), RESEARCH_LOG C20; `proof/checks/placement_census.py`, `lemma_a.py`, `lemma_b.py`.
   One sentence on the 714-placement subspace used in earlier unpublished work only if needed
   for the baseline comparison in Section VIII.
- T2 (assumptions at a glance; compact version of the table in
  `report/sections/02_setting.tex`).

### III. Main results (2 pages)

1. **Result 1 [C]** (counts). For d = 5, 7, 9 the valid schedules number 794,880, 17,664 and
   14,592; every other schedule has an explicit bad set of fewer than d faults. Evidence:
   `certify/results/certificate_summary.json` (counts; coverage 38,465,280 lines, 0 missing,
   0 duplicated, 0 malformed; `witnesses_verified` 37,670,400 / 38,447,616 / 38,450,688;
   valid proved by block method = by plain search = count; lists
   `certify/results/d{5,7,9}_valid.txt.gz` with SHA-256 418f3cd9..., f28b3a49..., d9a6ef0a...;
   checker SHA-256 90119e8d...; git head e7fa636). RESEARCH_LOG C11, C12. State the trust
   base inside the result: the checker source, its hard-coded problem statement, the driver's
   bookkeeping, compiler, hardware. **T3.**
2. Base case d = 3: no weight-8 check; the single-flag weight-4 gadgets preserve distance 3; a
   bare weight-4 gadget gives 2. [A], RESEARCH_LOG C13, `proof/checks/d3_base.py`.
3. Nesting V9 in V7 in V5. Into V5: [P] (lifting lemma, `report/proof/07_structure.tex` Lemma
   lifting, Cor. nest). V9 in V7: [A] (Cor. nest97, single-block lifting plus Fact
   singleblock), and it holds between the certified lists. RESEARCH_LOG C19. **F4.**
4. **Result 2 [C]** (the gap). Each of the 3,072 schedules in V7 minus V9 has minimum bad
   weight exactly 8 at d = 9. Evidence: `distances.9.gap_exact_weight` (block method and plain
   search, both 3,072 of 3,072), `certify/results/d9_gap_lower_bound*.json`. The d = 7
   analogue (every schedule of V5 minus V7 failing by exactly one fault) is false, according
   to the message of commit e7fa636; say so, with the actual range taken from the d = 7
   minimum-witness data restricted to V5.
5. Minimum bad weights over the whole space. d = 5: exact histogram
   {2: 1,670,400, 3: 13,962,240, 4: 22,037,760, 5: 794,880}: upper bounds [C]
   (`certify/results/d5_minimum_witnesses.json`), lower bounds [A]
   (`proof/checks/counts_crosscheck.py`). d = 7: {3: 924,216, 4: 9,490,528, 5: 22,297,824,
   6: 5,735,048}: upper bounds [C] (`d7_minimum_witnesses.json`), lower bounds rest on the
   reduction [P + A]. d = 9: only a uniform sample of 100,000 schedules exists
   (`figures/analysis_summary.json` `min_weight_histograms`, [A]); see W7. **F5.**
6. Derived counts (all computed from the certified lists unless noted): reversal pairs
   397,440 / 8,832 / 7,296 (Theorem on time reversal, [P], `report/proof/04_symmetry.tex` T3,
   RESEARCH_LOG C7); distinct data orders 21,600 / 1,744 / 1,376; placements carrying a valid
   schedule 212 / 128 / 128 (`figures/report/report_numbers.json`); distinct toll tables among
   valid schedules 524,520 / 12,336 / 10,048 (from the untrusted sweep summaries,
   `report/sections/03_results.tex` Table; [A]). Counting fault-equivalent schedules
   separately must be said in the text (W8).
7. Contrast with one flag: **F11**, Section VIII.

### IV. Method: reduction to local toll tables (2 pages)

Purpose: explain why the problem is tractable and what the valid schedules have in common.

- Definition: toll table kappa_S(E) for a pattern E in F_2^8 = the least number of faults
  inside one octagon gadget that leave data error E on the octagon with both flags silent
  (`report/proof/03_reduction.tex` Def. kappa).
- **Theorem 1 [P]** (reduction). The minimum bad weight w*(S) is a min-plus combination of
  one toll table per octagon with a schedule-independent coset-weight table of the code; the
  weight-4 gadgets are distance-neutral. `report/proof/03_reduction.tex` (T1; Lemmas decomp,
  w4, cap, dominance, perkey). [N]: brute force on physical Stim circuits agrees on 500 D5 and
  85 D7 schedules (`proof/checks/reduction.py`) and 5 D9 schedules (`reduction_d9.py`).
  RESEARCH_LOG C14.
- **Theorem 2 [P]** (relabelling). kappa_{pi,P}(E) = kappa_{id,P}(pi^{-1} E), so 954 base
  tables suffice; 547 distinct base tables, 470 S_8 orbits ([A], C14).
- Time reversal and flag exchange [P] (T3, C7).
- The sweep: all 38,465,280 schedules in a few seconds per distance (4.0 / 3.9 / 5.3 s
  according to `report/sections/10_reproducibility.tex`; re-measure, W10). This program is the
  *untrusted generator* of Section V; the counts do not rest on Theorems 1-2.
- Figures: **F3** (shared with Section II) and **F6** (a toll table of a valid schedule
  against the requirement).

### V. Certification (2 pages)

Purpose: make the computer-certified claim auditable.

- Architecture: untrusted generator emits one line per schedule (`V`, or `W` with a fault
  list); the checker rebuilds supports, placements and fault effects from the problem
  statement in its own code, verifies each witness by XOR, proves each `V` claim itself, and
  counts coverage. `certify/README.md`; `report/proof/06_computation.tex` (T5, certificate
  scheme, "who checks what"). **F7.**
- Two exact methods for a valid claim, both required and required to agree:
  - plain search: meet-in-the-middle over sets of distinct nonzero keys (one lemma;
    187 distinct nonzero keys and 50,422,494 key sets per D9 schedule);
  - block method: flag bits of a gadget are touched only by that gadget's faults; enumerate
    all 2^14 fault subsets of each octagon gadget (2^7 for a weight-4 gadget), keep the
    cheapest flag-neutral subset per syndrome-and-parity value, combine at most one per block
    with a table of minimum data-fault weights. Hypotheses H0-H2 are tested on the keys of
    every schedule. **Lemma (block method) [P]**, full proof in Appendix B. Sources:
    `certify/certcheck.cpp` sections 7 and 8 (lemmas B1-B5 in the source), scratchpad
    `design_algebraic/METHOD.md` (Lemmas 1-6; prototype `algcheck`), `certify/README.md`.
- What is trusted and what is not (the trust-base paragraph of `certify/README.md` and
  `report/sections/05_verification.tex` "Trust base and scope").
- How independent the two methods are: say plainly that both live in one program and share
  its fault-propagation code and problem statement; the plain search shares no idea with the
  generator, the block method shares the decoupling idea but derives it from bit positions
  and tests it per schedule (`certify/README.md`, "How independent the two methods are").
- Negative tests: corrupted witnesses, a false `V` claim and a tampered stream were rejected
  (RESEARCH_LOG iteration 4; `certcheck --self-test`). Describe as tests run by the author's
  tooling, not as an external audit.
- **T3** (certificate outcome per distance) and **T4** (who checks what).

### VI. Circuit-level corroboration and repeated rounds (1.7 pages)

- **Theorem 3 [P]** (repeated rounds). For every R >= 1 and every interleaving of X- and
  Z-check gadgets that satisfies the crossing condition (for every X check j and Z check k,
  the number of shared qubits whose Z-check CNOT precedes the X-check CNOT is even), the
  circuit distance of the R-round memory experiment is at least w*(S); if the two gadget types
  run in separate sub-rounds it equals w*(S). Lemma [P]: a noiseless round has deterministic
  ancilla outcomes iff the crossing condition holds. `report/proof/05_multiround.tex` (T6),
  `01_model.tex` Lemma noiseless, Assumptions rounds, memory, subrounds. RESEARCH_LOG C3.
- [N] checks of Theorem 3 on Stim circuits: determinism iff crossing condition on 714 circuits
  (282 nondeterministic); d_circ >= w* on 160 circuits; equality in all 80 tested cases that
  are not sub-rounds (`proof/checks/multiround_stim.py`). Equality for every admissible
  interleaving is open; say so.
- [N] Independent pipeline `twoflag_stim/`: Stim circuits with CNOT-level noise, idle noise,
  reset and measurement flips; exact minimum-weight logical of the hypergraph detector error
  model by our own search `twoflag_stim/dem_mindist.cpp` (correctness argument in its header;
  validated against brute force on 340 small DEMs, against Stim's untruncated heuristic search
  on 400 D5 schedules x 3 experiments and against a HiGHS integer program on 200 + 60 values;
  `twoflag_stim/results/solver_validation.json`). Results
  (`twoflag_stim/results/d7valid_at7__A+AX+B2+B3.json`, `d7valid_at9__A+AX+B2.json`,
  `d7valid_at9__B3.json`): all 17,664 V7 schedules give 7 at d = 7; at d = 9 the 14,592 V9
  schedules give 9 and the other 3,072 give 8, row by row, in experiments A, AX, B2 and B3.
  Samples: 20,140 stratified V5 and 20,000 random schedules at d = 5; 2,000 random at d = 7;
  combined both-sector depolarizing circuit on 3,180 + 3,000 (d = 5), 3,000 + 2,000 (d = 7)
  and 34 (d = 9) schedules. Zero mismatches. State once, prominently: no claim rests on this
  pipeline, and Stim's own search routine is a heuristic that we use only as a cross-check of
  our exact search. Stim version 1.16.0.
- **T5**; **F8**.

### VII. Structure of the valid schedules (2 pages)

- **Observation 1 [A]** (locality). On the whole space, a schedule is valid iff every octagon
  b separately satisfies kappa_S(E) + m_d^b(E) >= d for all E. Necessity is [P] (Theorem 1);
  sufficiency is an exhaustive computation compared with the certified lists
  (`proof/checks/single_block.py`, `twoflag/analysis/structure.py`; RESEARCH_LOG C21;
  `report/proof/07_structure.tex` Fact singleblock). Multi-block bad sets lower the minimum
  weight of many invalid schedules but never decide validity (D7 single-block histogram in
  C21).
- **Conjecture 1 [S]** (two block types). m_d^b = (d - 5) + mu_type(b) up to a relabelling,
  with type in {boundary, interior}, so the toll an octagon demands does not depend on d; V5
  is the boundary condition, V7 one interior and one relabelled boundary condition, V9 two
  interior conditions. Evidence: `twoflag/analysis/structure.py`,
  `figures/analysis_summary.json` (`structure.block_types`, `danger_histograms`,
  `danger_table_boundary`, `danger_table_interior`); RESEARCH_LOG C22 "supported"; the step
  "two interior conditions imply the boundary one" is computational only. If true for larger
  patches it would imply that V9 schedules stay valid for d >= 11; this is stated as a
  conjecture and nothing more. **Placeholder for the outcome of `research_theory/` and
  `research_d11/`.** **F9.**
- Boundary toll and flag kernel: kappa decomposes into a boundary cost and a kernel toll
  [P] (`report/proof/07_structure.tex` Cor. toll, Cor. d5local; `proof/checks/boundary_kernel.py`,
  `d5_local.py`). Keep to one paragraph; details to the Supplemental Material.
- **Observation 2 [A]** (flag windows). Every valid placement, at every d, has one flag window
  that opens before the first data CNOT and one that closes after the last; 335 of the 954
  placements have this property, 212 / 128 / 128 carry a valid schedule. RESEARCH_LOG C24;
  `figures/report/report_numbers.json` (`window_matrix`). **F10.**
- Label symmetries [A]: the groups of relabellings that preserve validity have orders 720, 8,
  32 at d = 5, 7, 9; orbits under these and reversal: 552 x 1,440; 1,104 x 16; 224 x 64 +
  8 x 32. RESEARCH_LOG C23; `twoflag/analysis/symmetry.py`;
  `figures/analysis_summary.json` `symmetry`.
- One explicit V9 schedule printed in full (pi = (0, 6, 7, 2, 3, 1, 4, 5), placement
  `12DDD1DDDD2D`, the example of `figures/gadget_timeline.pdf`), so that a reader can use the
  result without downloading anything.

### VIII. Relation to earlier work and tools (1.2 pages)

- One flag [A, reproducing a published theorem]. Over all single-flag octagon gadgets and all
  8! orders no schedule preserves d = 5, 7 or 9; at d = 5 the minimum bad weight is at most 4
  everywhere (exact histogram over the 36 flag windows of Pato et al. App. B:
  {2: 115,200, 3: 688,320, 4: 648,000}; `figures/analysis_summary.json`
  `pato_single_flag_no_go`; `proof/checks/single_flag_nogo.py`; RESEARCH_LOG C15). The theorem
  for all d >= 5 is theirs; ours is a regression check. **F11.**
- Chamberland-Beverland t-flag circuits [A]: none of the 2,970 two-flag event sequences is a
  CB 2-flag circuit (2,358 fail with one fault, 612 with two), so the result is outside that
  sufficient-condition framework; with three flags 1,056 of 270,270 are. RESEARCH_LOG C17;
  `proof/checks/cb_contrast.py`; depends on our reading of CB Def. 6 (W11).
- Comparison with the parent paper's code and the earlier checker [N]: 0 verdict mismatches
  on 6,700 schedules (4,500 at d = 5, 2,200 at d = 7); reported minimum weights differ in a
  documented way (first-found early exit; a de-duplication issue in `spark_logical` that
  misses weight-2 bad sets and never changed a verdict in the samples); single-thread time
  per valid d = 7 schedule and speed ratios. Source: scratchpad
  `compare_baseline/REPORT.md` sections 3-5 (to be copied into the repository before it is
  cited; W10). **T6.**
- Ancilla counts against other constructions (one small table or two sentences): 1 syndrome +
  2 flags per octagon here; three flags in CB Fig. 7b and Liou-Lai; d + 1 extra qubits in
  Chao-Reichardt 2020; superdense circuits without dedicated flags (Shutty). Numbers for the
  other constructions must be taken from the papers and re-read before printing.

### IX. Discussion and limitations (1 page)

From `report/sections/09_limitations.tex`, updated: same schedule on every octagon and the
orientation convention; fixed weight-4 gadget, one syndrome ancilla, flags coupled exactly
twice, no sharing; idealised adversarial single-location faults; one code family; d <= 9;
computer-assisted items without structural proof; no thresholds, logical error rates,
decoders, layout or depth. Outlook: per-type schedules; d >= 11.

> **Placeholder D11.** Results for d = 11 go here and in Result 1 only if
> `research_d11/REPORT.md` marks them as proved or exactly computed; they are then labelled
> preliminary unless they have been through `certify/`. Nothing is available as of 2026-11-30.

### End matter

Acknowledgments (credit to the Pato-Tansuwannont-Brown release, as in
`report/sections/11_acknowledgements.tex` and `CREDITS.md`; compute and funding only as stated
by the owner). Data availability statement (Section 9 below). AI Use Disclosure (VENUE.md
Section 4), with `\todo` at tool names and versions.

## 5. Figures (11)

All figures are regenerated at column or page width by scripts in `paper/scripts/` that read
tracked result files; none is copied as a bitmap. Colours must survive greyscale printing.
"Exists" means a version exists in `figures/` that can serve as the starting point.

| # | Content | Width | Data source | Status |
|---|---|---|---|---|
| F1 | The 4.8.8 patches at d = 5, 7, 9 with three-coloured faces, coloured boundaries, qubit indices, octagons numbered, and the local labels 0-7 on one octagon | two-column | supports and coordinates: `twoflag/codes.py`, `twoflag/analysis/geometry.py` | Exists as `figures/patches.pdf`, but faces are two-toned and the third panel carries a witness; redraw in TikZ from the coordinates, move the witness to F5 or F9 |
| F2 | The two-flag weight-8 gadget: (a) circuit (quantikz) with ancilla, two flags, eight data qubits; (b) the weight-4 gadget; (c) placement word and the two flag windows | two-column | schedule pi = (0,6,7,2,3,1,4,5), `12DDD1DDDD2D` (a V9 schedule; membership checked against `certify/results/d9_valid.txt.gz` by the script) | Timeline exists (`figures/gadget_timeline.pdf`, `twoflag/analysis/plots.py`); circuit panel new |
| F3 | Fault-column model: an X fault on the ancilla before event p propagates to the later data qubits and to the flags whose window contains p; the resulting column (parity, syndrome, flags); a bad set as columns summing to (1, 0, 0) | one-column | same schedule; columns from `twoflag/columns.py` | Partly in `gadget_timeline.pdf`; column part new |
| F4 | Counts versus distance on a logarithmic axis and the nesting V9 in V7 in V5, with the 3,072 gap marked | one-column | `certify/results/certificate_summary.json` (`counts`, `gap_exact_weight.n`) | Exists as `figures/report/counts.pdf` (`report/figures_src/make_report_figures.py`); add the nesting inset |
| F5 | Histograms of the minimum bad weight over the space at d = 5, 7, 9, valid bar highlighted | two-column | d = 5, 7: `certify/results/d{5,7}_minimum_witnesses.json` plus the valid counts; d = 9: sample of 100,000 in `figures/analysis_summary.json` (`min_weight_histograms`), labelled as a sample | Exists as `figures/min_weight_histograms.pdf` with d = 7 as a sample; switch d = 7 to the full histogram; W7 for d = 9 |
| F6 | A toll table of a valid schedule against the requirement of its octagon (patterns grouped by danger level, slack shown) | one-column | `figures/analysis_summary.json` (`example_certificate_d9_block0`), `twoflag/tables.py` | Exists as `figures/toll_table.pdf`, `figures/toll_vs_danger.pdf`; merge into one panel |
| F7 | Verification architecture: untrusted generator, trusted checker with its two methods, coverage count, independent Stim pipeline; solid arrows data, dashed arrows comparisons | two-column | TikZ; structure from `report/sections/05_verification.tex` Fig. pipelines, updated for certcheck 2.0 (block method and plain search, gap stage) | Exists as TikZ in the report; update |
| F8 | Circuit-level corroboration: for the 17,664 V7 schedules, exact circuit distance at d = 7 and d = 9 in experiments A, AX, B2, B3 against the predicted value (a 2 x 4 grid of counts or a compact bar chart), plus per-schedule CPU time | one-column | `twoflag_stim/results/d7valid_at7__A+AX+B2+B3.json`, `d7valid_at9__A+AX+B2.json`, `d7valid_at9__B3.json` | New. All points lie on the diagonal, so this may be better as Table T5 only; decide at layout |
| F9 | The two octagon types: reduced danger profiles of boundary and interior octagons, and which octagons of the d = 7 and d = 9 patches are of which type | two-column | `figures/analysis_summary.json` (`structure.block_types`, `danger_histograms`, `danger_table_*`) | Exists as `figures/danger_profiles.pdf`; add the patch inset; caption must say "conjectured for larger d" |
| F10 | Flag windows of valid placements: 9 x 9 matrix (start gap, end gap) of the number of valid placements at d = 5 and d = 7/9, showing the "opens first, closes last" property | one-column | `figures/report/report_numbers.json` (`window_matrix`) | Exists as `figures/report/flag_windows.pdf` |
| F11 | One flag against two: distribution of the minimum bad weight at d = 5 for single-flag gadgets (never reaches 5) next to the two-flag distribution | one-column | `figures/analysis_summary.json` (`pato_single_flag_no_go.5.min_weight_hist`) and F5 data | New; could be merged into F5 as a fourth panel |

Possible twelfth figure, only if the comparison stays in the main text: time per valid d = 7
schedule for the five tools on a logarithmic axis (data of T6).

## 6. Tables (6)

| # | Content | Data source |
|---|---|---|
| T1 | Results at a glance: claim, kind of evidence, where shown | this plan, Section 4; RESEARCH_LOG claims register |
| T2 | Assumptions of the model, one line each | `report/proof/01_model.tex` (Assumptions code ... scope); `report/sections/02_setting.tex` table |
| T3 | Certificate per distance: space, valid, invalid with verified witness, witness-size histogram, coverage, valid proved by block method, by plain search, list SHA-256 (truncated), wall times | `certify/results/certificate_summary.json` |
| T4 | Who checks what: rows = claims, columns = generator, checker (witness XOR / block / plain search), Stim pipeline, proof scripts | `report/proof/06_computation.tex` "Who checks what"; `proof/results/checks_summary.json` (36 scripts, 314 sub-checks, all pass) |
| T5 | Stim corroboration: set, n, experiment, sector, rounds, noise, result, mismatches | `twoflag_stim/results/*.json` |
| T6 | Baseline comparison: verdict agreement counts and single-thread seconds per schedule at d = 5, 7 for the legacy bit path, the legacy H_eff path, `spark_logical`, plain search, block method | scratchpad `compare_baseline/REPORT.md` sections 3b, 5; to be re-measured (W10) |

Derived counts (reversal pairs, distinct orders, placements, distinct toll tables) go into the
text of Section III or as extra rows of T3.

## 7. Appendices (4-5 pages)

- **A. Formal statements and proof sketches.** Theorems 1-3 and Propositions 1-3 with the
  assumptions they use and a sketch of 10-20 lines each; pointer to the section of the
  Supplemental Material with the full proof (`report/proof/01`-`07`). The crossing-condition
  lemma is sketched here because it is short and new.
- **B. The block method.** Hypotheses H0-H2 and the lemma with complete proof (about one
  column; from `design_algebraic/METHOD.md` Lemmas 1-6 and the lemmas B1-B5 in the header of
  `certify/certcheck.cpp`; the paper version must match the certified source, not the
  prototype). This appendix is in the article, not the supplement, because a `VALID` verdict
  rests on it.
- **C. The plain search and the witness check.** The one-lemma argument for the
  meet-in-the-middle; the exact acceptance test for a witness; the coverage count.
- **D. Reproducibility.** Commands (from `README.md`, `certify/README.md`,
  `report/sections/10_reproducibility.tex`), hashes of the valid lists, of the checker and
  generator sources and of the summary, machine, compiler, runtimes, Stim version.
- **E. Explicit schedules.** A few valid schedules written out (one per placement class at
  d = 9, or the 8 + 224 orbit representatives if space allows); format of the list files.
- **F. Placeholder: larger distances and structural proofs.** Reserved for results of
  `research_d11/` and `research_theory/` that are marked proved or exactly computed; empty
  until then.

## 8. Supplemental Material

1. The full proof, about 30 pages (`report/proof/proof.tex`, sections 00-07): model,
   criterion and equivalences, reduction, symmetry and completeness, sectors and repeated
   rounds, the counts and the certificate scheme, structure. To be re-titled and made
   self-contained (its own reference list is not allowed to contain entries that are missing
   from the article's list: APS rule).
2. Selected parts of the internal report that are not in the article: the long verification
   section, the literature comparison of definitions (`report/literature_review.md` section
   3), the research history only if the owner wants it public.
3. Check supports of the three codes and the 954 placement words as plain text.
4. The d = 7 and d = 9 valid lists as text files (54 kB and 44 kB compressed). The d = 5 list
   (2.5 MB compressed) stays in the archive.

APS requires that the article stand on its own without the Supplemental Material and says
that supplementary files should not replace a repository. Hence item 4 is a convenience copy;
the citable copy is the archive.

## 9. Public code and data archive

A tagged release of the repository deposited at Zenodo (DOI cited in the Data Availability
Statement and in Appendix D), containing:

- `certify/` (checker source, driver, `results/` with the three valid lists, the summary, the
  minimum-witness and gap files, shard records);
- `twoflag/` (generator, Python verifier, sweep results), `twoflag_stim/` (circuits, exact DEM
  search, result tables), `proof/` (36 check scripts and their summary), `tests/`;
- the figure scripts and the paper sources;
- `RESEARCH_LOG.md` if the owner wants the history public.

Not deposited: the witness streams (1.6-2.4 GB per distance; they are regenerated in seconds
and identified by SHA-256 in the summary).

Open items before the deposit: there is no LICENSE file; the licence of the imported
`baseline/` release is not recorded in the repository (either confirm it with its authors or
exclude `baseline/` and cite Zenodo 10.5281/zenodo.13312437); the comparison scripts and data
of `compare_baseline/` and the block-method note live only in a session scratch directory
that a reboot can clear and must be copied into the repository if T6 and Appendix B cite them;
the branch `two-flag-proof` and the tag are not pushed (owner's decision recorded in
RESEARCH_LOG).

## 10. Weak spots: where a referee will want more than the evidence gives

| # | Issue | Why a referee will raise it | What can be done |
|---|---|---|---|
| W1 | **One noisy round with a perfect later readout** is the model of the headline counts. | It is the parent paper's model, but it is not a memory experiment. | Theorem 3 covers R rounds as a lower bound under the crossing condition, with equality under sub-rounds. Equality for other admissible interleavings is open (80 tested cases only). State the model in the abstract. |
| W2 | **Same schedule on every octagon, through a local labelling convention.** The d = 7 and d = 9 counts depend on the chosen orientation of the labelling (`report/sections/09_limitations.tex`). | The counts are not canonical invariants of the code; another convention gives other numbers. Per-octagon schedules might give more or simpler solutions. | Define the labelling by a figure and coordinates; say what is and is not convention-independent (existence is; the count is not shown to be). Computing the counts for the other orientations is cheap and would remove the objection. |
| W3 | **d <= 9 only; the d-independence of the requirements is a conjecture** (C22 supported). | "Suffice" for a code family invites the question about all d; Shutty's circuits reach d = 15. | Wait for `research_d11` / `research_theory`; otherwise keep the distance range in the title and the conjecture clearly labelled. |
| W4 | **No logical error rates, threshold, or decoder.** The only decoder statement is the look-up decoder implied by distinguishability, which needs every flag bit. | Standard request for a syndrome-extraction paper; the parent paper has pseudothreshold plots. | Either a modest circuit-level simulation of a few valid schedules against an invalid one at d = 5, 7 (new work; the 2026-02 Monte Carlo runs mentioned in RESEARCH_LOG are legacy and unverified, so they cannot be used as they are), or an explicit statement that the paper is about distance only. This is the largest gap relative to referee expectations. |
| W5 | **Computer-certified, with an AI-drafted checker.** Trust base: 2,177 lines of C++ (`certify/certcheck.cpp`), the driver's bookkeeping, the check supports (copied from the earlier source and validated by the checker only as a code with k = 1, even overlaps, n odd). The two methods share the fault-propagation code. | Who has read the checker? Are the supports the 4.8.8 code the paper says they are? | The author reads and vouches for the problem statement, the witness check and Appendix B. Add an independent construction of the supports from coordinates and compare (a generator `gen488.py` exists in the d = 11 scratch work; not yet in the repository). Independent evidence for the fault-propagation code is the Stim pipeline and `proof/checks/stimlib.py`. |
| W6 | **Stim corroboration is narrower than "both sectors, 1-3 rounds" suggests.** On all 17,664 schedules at d = 7 and 9: X sector with 1, 2, 3 rounds and Z sector with 1 round. Z sector with 2 rounds only on samples at d = 5 and on 2,000 random d = 7 schedules; the combined depolarizing circuit at d = 9 on 34 schedules (about 8 CPU-minutes each). Sub-round ordering X then Z. The exact DEM search is our own code, compared with Stim's heuristic and an integer program on samples. | Precision of the corroboration claim. | Word it exactly as here. Running the Z-sector two-round experiment (B2 in the X basis) on all 17,664 would cost, by the recorded per-schedule times for B2 (0.024 and 0.40 CPU-seconds), about 7 CPU-minutes at d = 7 and about 2 CPU-hours at d = 9; do it if the owner approves the compute. |
| W7 | **Minimum-weight histograms.** d = 7: only the upper bounds are certified; the lower bounds rest on the reduction. d = 9: only a 100,000-schedule sample; the full minimum-witness stage exceeded its time cap (RESEARCH_LOG iteration 6). | F5 mixes exact, half-certified and sampled data. | Mark each panel; or certify the lower bounds too by running the block method with `--max-weight` (claimed minimum minus one) on the full space at d = 7 and 9. From the recorded block-method times (1.2 s on 10 threads for the 14,592 V9 schedules) this is a few CPU-hours per distance, so it needs the owner's approval under the compute policy. |
| W8 | **Counts include fault-equivalent schedules** and depend on the definition of the space (954 placements modulo flag exchange; not modulo reversal). Distinct toll tables: 524,520 / 12,336 / 10,048, taken from the untrusted sweep. | "How many genuinely different circuits are there?" | Report all three levels (schedules, reversal pairs, distinct tables, orbits under label symmetries) and recompute the distinct-table count independently. |
| W9 | **Single-flag no-go: two enumerations in the repository.** 36 windows x 8! = 1,451,520 gadgets with histogram {2: 115,200, 3: 688,320, 4: 648,000} (`analysis_summary.json`, matches the (s, e) parametrisation of Pato et al.) and 45 placements plus the flag-free gadget, {2: 172,800, 3: 918,720, 4: 763,200} (RESEARCH_LOG C15). At d = 7, 9 only upper bounds were computed (enough for a no-go). These witnesses are not part of the `certcheck` certificate. The baseline code itself can express 7 of the 36 windows; agreement there is on 21,000 sampled gadgets. | Which statement is being reproduced, and how. | Quote the 36-window version for the comparison, explain the other, and present it as a regression check of a published theorem. |
| W10 | **Baseline comparison is a sample and the timings are rough.** 6,700 schedules; timings single-thread on a loaded shared machine (noise of tens of percent by the report's own account); the fast tools timed were prototypes (`algcheck`, `blockcheck`) and an older checker binary, not certcheck 2.0; d = 9 dropped; all material is in a scratch directory. The remark on `spark_logical` concerns code written by others. | Fairness and reproducibility of a speed claim; courtesy. | Re-measure with the committed checker on a quiet machine, commit the scripts, quote ratios with one significant figure. Show the `spark_logical` paragraph to the authors of the baseline before submission; do not suggest that it affects any published result unless that is checked. |
| W11 | **Contrast with Chamberland-Beverland rests on our reading of their Def. 6**, and the finer split of the 612 two-fault failures differs between files (`analysis_summary.json`: 532 + 80; RESEARCH_LOG C17: presence counts 512 and 610). | A definitional claim about another paper. | Quote only 0 of 2,970 (2,358 + 612); state the reading of Def. 6 explicitly; keep the finer split out or recompute once. |
| W12 | **Novelty is supported, not established.** Du et al. 2024 not read; flag count of the Takada-Fujii gadget not pinned down; Pato's thesis not located; Shutty has full-distance d = 7 circuits of a different kind. | Priority. | Close the three items; phrase the claim narrowly (flag-based, two flags per octagon, d = 5, 7, 9). |
| W13 | **Hardware relevance.** The syndrome ancilla couples to ten qubits; no layout, depth or connectivity discussion; ancilla and flags are assumed fresh every round. | PRA referees from the hardware side. | One paragraph of qubit and CNOT counts per round; say what is not addressed. |
| W14 | **Completeness of the gadget family** is proved only for "one syndrome ancilla, two flags, each coupled exactly twice, no sharing" (T4). Flags coupled more often or shared between gadgets are outside. | "Two flags suffice" could be read more broadly, and "two are necessary" depends on the parent paper's single-flag family. | Define the family in the abstract. |
| W15 | **Language about review.** The "referee rounds", "auditor" and "adversarial reviewers" in RESEARCH_LOG and the report were AI agents. | APS AI policy; honesty. | Do not use these words in the paper for anything but journal peer review; describe the checks themselves. |
| W16 | **Authorship, affiliation, funding, licence** are open (VENUE.md Section 8). | Editorial. | Owner's decisions. |

## 11. Order of work

1. Skeleton that compiles: `main.tex` with all sections, theorem environments, `\affilTODO`,
   generated `values.tex`, `refs.bib`; Supplemental Material wrapper.
2. Sections II, III, V and Appendices B-D first (they carry the certified claim), then IV, VI,
   VII, then I, VIII, IX and the abstract last.
3. Figures F1, F2, F3, F7 (new drawing work) in parallel with the text; F4, F5, F9, F10 from
   existing scripts.
4. Consistency pass: every number against `values.tex`; every claim sentence against the
   tag table of Section 0; every citation against `report/references.bib`.
5. Critical read as a PRA referee using Section 10; decide with the owner on W2, W4, W6, W7
   (each needs a small amount of new computation) before the next iteration.
6. Merge results of the parallel research only through the placeholders, with their status.
