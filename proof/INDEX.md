# Machine checks of the proof

Every lemma, proposition, theorem, corollary and computational fact of `report/proof` names what checks it by
machine. For all of them except the statements about the two methods of the checker this is one or more scripts
`proof/checks/<name>.py` (first table). The statements about the two methods of `certify/certcheck.cpp` have no
script here: they are tested by the checker's self-test and by `certify/tests`, and Lemmas B1 to B5 are covered
by their proofs only (second table). This file is the map in both directions.

The column model, T1, T4, T5 for d = 5, 7, 9, T6, T9, T10, T11, and their consequences for critical patterns, necessity, and all
distances are also verified in Lean: `experiments/formal_spec/README.md` lists the statements.

```
.venv/bin/python proof/run_all.py                      # all 41 scripts -> proof/results/checks_summary.json
.venv/bin/python proof/run_all.py --out FILE name ...  # some scripts, summary written elsewhere
.venv/bin/python proof/checks/<name>.py                # one script (run it from any directory)
.venv/bin/python -m pytest proof/tests                 # tests of the helpers and of the driver
```

A script prints one `PASS`/`FAIL` line per sub-check, then `RESULT <name> PASS|FAIL` and a `JSON {...}` line
that `run_all.py` collects. Its exit status is 0 only if it has at least one sub-check and all pass. Sampled
sub-checks use a fixed seed, so every run reports the same counts and histograms.

## From statement to script

Labels are the `\label`s of `report/proof/*.tex`.

| statement | label | scripts |
|---|---|---|
| Code properties, rank, distance and uniform labelling | `lem:code`, `lem:rankall`, `cor:distall`, `as:uniform` | `code_properties` |
| Lemma (logical parity) | `lem:parity` | `logical_parity` |
| Lemma (noiseless round); Assumption (rounds) | `lem:noiseless`, `as:rounds` | `gadget_noiseless`, `multiround_stim` |
| Lemma (single-fault mapping) | `lem:fault` | `fault_mapping` |
| Lemma (one-round realisability) | `lem:realise1` | `fault_mapping` |
| Proposition (column model = one-round X-sector distance) | `prop:column` | `sector_reduction`, `fault_mapping`, `stim_columns` |
| Remark (idle and single-qubit-gate locations) | `rem:idle` | `stim_columns`, `multiround_stim` |
| Theorem T7 (distinguishability) | `thm:T7` | `tl_equivalence`, `stim_columns` |
| Remark (the decoder must see the flag pattern) | `rem:coarse` | `coarse_flags` |
| Proposition (no gadget of ours is a CB 2-flag circuit) | `prop:cb` | `cb_contrast` |
| Lemma (extended columns) | `lem:extended` | `extended_columns` |
| Lemma (subadditivity) | `lem:subadd` | `subadditivity` |
| Lemma (decomposition by gadgets) | `lem:decomp` | `reduction` |
| Lemma (the weight-4 gadgets are distance-neutral) | `lem:w4` | `w4_neutral` |
| Theorem T1 (reduction) | `thm:T1` | `reduction`, `minplus_dp`, `reduction_d9` |
| Lemma (capping) | `lem:cap` | `reduction` |
| Theorem T2 (relabelling) | `thm:T2` | `relabeling` |
| Remark (a coarser invariant) | `rem:coarsest` | `orbit_expansion` |
| Lemma (dominance) | `lem:dominance` | `dominance` |
| Lemma (per-key evaluation) | `lem:perkey` | `minplus_dp` |
| Theorem T0 (base case d = 3) | `thm:T0` | `d3_base` |
| Proposition (placement census) | `prop:census` | `placement_census` |
| Lemma (reversed columns); Lemma (complement) | `lem:revcols`, `lem:complement` | `reversal` |
| Theorem T3 (symmetries) | `thm:T3` | `reversal`, `flag_swap` |
| Lemma A (empty-window flags) | `lem:A` | `lemma_a` |
| Lemma B (adding a flag never lowers kappa) | `lem:B` | `lemma_b` |
| Proposition (no-go for at most one flag) | `prop:nogo` | `single_flag_nogo` |
| Theorem T4 (completeness) | `thm:T4` | `placement_census`, `lemma_a`, `single_flag_nogo`, `counts_crosscheck` |
| Proposition (sector reduction) | `prop:sector` | `sector_reduction` |
| Proposition (duality) | `prop:duality` | `duality`, `stim_columns` |
| Corollary D(S) = w*(S) | `cor:Dws` | `sector_reduction`, `duality`, `stim_columns` |
| Lemma (propagation in the memory experiment) | `lem:propagation` | `multiround` |
| Theorem T6 (repeated rounds); Remark (realisability is what exactness needs) | `thm:T6`, `rem:realise` | `multiround`, `multiround_stim` |
| Theorem T5 (counts) | `thm:T5` | `counts_crosscheck`, `counts_d9`, `orbit_expansion`, `reversal`, `certificates`, `certificate_summary` |
| Lemma (orbit expansion) | `lem:orbit` | `orbit_expansion` |
| Certificate scheme; who checks what | `sec:certificate`, `sec:whochecks` | `certificate_summary`, `certificates`, `code_properties` |
| Theorem T8 (boundary-kernel formula); Corollary (toll decomposition) | `thm:T8`, `cor:toll` | `boundary_kernel` |
| Corollary (local criterion for D5) | `cor:d5local` | `d5_local` |
| Computational fact (single-block sufficiency) | `fact:singleblock` | `single_block` |
| Theorem T9 (octagon requirements, all odd d >= 5), one flag on one octagon. The new construction also has a [direct check](../experiments/multiround/short/check_growth.py) | `thm:T9`, `cor:oneflagall` | `all_distances` |
| Corollary (critical patterns); Fact (one evaluation for each distance; the script covers d = 5, 7, 9, the logs under `experiments/beyond_d9` all odd d from 5 to 33) | `cor:critical`, `fact:oneevaluation` | `critical_patterns` |
| Theorem T10 (simultaneous bound); Lemmas (face variables, cost of a block, boundary, cost of a chain) | `thm:T10`, `lem:spins`, `lem:blockcost`, `lem:boundary`, `lem:chain` | `chain_bound` |
| Corollaries (octagon requirements decide validity; valid sets at all distances) | `cor:local`, `cor:contain` | `chain_bound`, `single_block`, `critical_patterns` |
| Computational fact (twenty-one subsets); schedules valid on one block | `fact:subsets` | `ancilla_subsets` |
| Theorem T11 (changing schedules) | `thm:T11` | `changing_schedules` |
| Lemma (lifting); Corollary (nesting into D5) | `lem:lifting`, `cor:nest` | `lifting` |
| Corollary (nesting D9 in D7, computer-assisted) | `cor:nest97` | `lifting`, `single_block` |
| Computational fact, certified (the difference D7 minus D9: 3,072 schedules, minimum bad weight exactly 8 at d = 9) | `fact:nest97` | `certificate_summary` (the summary entry and the stage files of both methods); as corroboration `counts_d9`, `reduction_d9` |
| Computational fact, certified (the difference D5 minus D7: 777,216 schedules, minimum bad weight 6 on 507,456 and 5 on 269,760 at d = 7) | `fact:nest75` | `certificate_summary` (the summary entry and the stage files of both methods); as corroboration `counts_crosscheck` (a sample of 3,000) |

### Statements about the checker: tests, not scripts

These statements are in the section "The two exact methods for a valid claim" of `report/proof/06_computation.tex`.
They are about `certify/certcheck.cpp`, and no script of `proof/checks` tests them. The third column says what
does. `certcheck --self-test` is run by `certify/tests/test_certcheck.py`, and the driver refuses to certify when
it fails.

| statement | label | covered by |
|---|---|---|
| Lemma (plain search) | `lem:mitm` | Proof, and tests of the implementation. `certcheck --self-test`: every set of at most L keys is visited once; the merge table keeps the entries of different values apart; a single planted pair is found in every bucket; the verdict equals brute-force enumeration for every bound 1 to 8 on hand-made and random fault lists; same verdict as the block method on random real schedules. `certify/tests/test_certcheck.py`: both methods give the same verdicts on random schedules (every bound 1 to 8 at d = 5 and 7; bounds 7 and 8 at d = 9). The criterion of the lemma is also what the Python searches evaluate (`stimlib.min_weight`, `bruteforce.mitm_min_bad`); `proof/tests/test_meet_in_the_middle.py` compares them with plain enumeration |
| Definition (block layout, hypotheses H0 to H2) | `sec:twomethods` (`def:blocklayout`) | Not assumed: the checker tests H0 to H2 on the keys of every schedule before the block method gives a verdict, and stops with exit status 2 and no verdict if one fails. `certcheck --self-test`: each clause, violated alone, makes the block method refuse a verdict |
| Lemmas B1 to B5 (data table, data sets, decoupling, options, reduction) | `lem:B1`, `lem:B2`, `lem:B3`, `lem:B4`, `lem:B5` | Proof only: no script and no test of their own. They are the steps of the proof of the proposition in the next row, and it is the conclusion of that proposition that is tested. The hand-made fault lists of `certcheck --self-test` are each built around one step: data sets larger than the radius, with and without a chosen option (B2); a block whose only flag-neutral subset is seven faults, a block of 14 faults, a value reached by a small and by a large subset of one block (B4); an option whose value is also the sum of two data faults and must be kept (B4); the radii 0, 2 and 5 (B1) |
| Proposition (the block method is exact) | `prop:block` | Proof, and tests of the conclusion. `certcheck --self-test`: the verdict equals brute-force enumeration for every bound 1 to 8 and the radii 0, 2 and 5 on hand-made and random fault lists, and equals the plain search on random real schedules. `certify/tests/test_certcheck.py`: same verdicts as the plain search on random schedules (every bound 1 to 8 at d = 5 and 7; bounds 7 and 8 at d = 9). In the recorded certificate the block method and the plain search agree on every schedule they were both run on (all 794,880 / 17,664 / 14,592 valid schedules; the 3,072 of `fact:nest97` at bound 7; the 777,216 of `fact:nest75` at bounds 4 and 5), which `certificate_summary` re-checks |
| Certificate scheme: the driver's rule for "certified" (the counts and the two further statements) | `sec:certificate` | `certify/tests/test_run_certification.py`. Counts: a missing shard, a wrong slice hash, a stage run with the wrong method, at another distance, with another bound or on other sources each prevent "certified". Further statements: one method alone, a stage file that does not hold, the block-method file copied under the name of the plain search, methods that disagree on a schedule and valid lists that are not both certified each prevent it. The recorded summary equals what the rules give for the stage files on disk. `certificate_summary` re-derives the rule from the recorded numbers and from the stage files |

## From script to what it compares

"Exhaustive" and "sampled" say how the cases are chosen; within a case every comparison is exact. Time: rounded
seconds for the script alone on a laptop, as a guide; the times of the recorded run are the `elapsed_s` entries
of `results/checks_summary.json`.

| script | compares | with | cases | s |
|---|---|---|---|---:|
| `all_distances` | octagon profiles from the tiling and strip geometry from the earlier proof | tables T_0..T_3 and the original strip formulas | six strips, odd d = 3..47; profiles over all 2^r logicals at d = 5, 7, 9; 46 gadgets x 8! orders | 9 |
| `ancilla_subsets` | divisions produced by fewer than four faults, from 21 subsets of the ancilla faults | the same from all 4096 subsets; the certified valid lists | exhaustive: 954 placements, 35 divisions; d = 5, 7, 9 | 1.7 |
| `boundary_kernel` | toll table kappa | boundary size of the time pattern; minimum over the 16 flag assignments | exhaustive: 954 placements, 256 patterns | 0.2 |
| `cb_contrast` | Chamberland-Beverland 2-flag condition | explicit violating sets of one or two faults | exhaustive: 2970 strings | 0.1 |
| `certificate_summary` | `certify/results/certificate_summary.json`; the four stage files of the gap and difference statements | sweep results, source hashes, `certvalues.tex`, checker supports; the differences of the valid lists, formed again | the whole certificate | 2.2 |
| `certificates` | bad set extracted from the reduction theorem; "no bad set below d" | XOR of independently built columns; meet in the middle over all columns | sampled: D5, D7, D9 invalid; D5, D7 valid | 3.5 |
| `chain_bound` | the steps of the proof of T10, from the coordinates of the patch | incidences, rank, cost of a block, regrouping, boundary term, disjoint chains, least cost of a chain | structure d = 5..31; block costs and chains exhaustive over all lengths; 1,360 random instances d = 5..61 | 0.5 |
| `changing_schedules` | pairs of odd patterns that two schedules of V_d leave with one and at most two faults | tables T_0..T_3 (no sum of value 4 for d >= 7); the example with three faults at d = 5 | exhaustive on V_5, V_7, V_9 | 2.8 |
| `coarse_flags` | pattern-aware criterion | existence of a collision for a decoder that sees only "flagged" | sampled valid schedules, D5 and D7 | 0.9 |
| `code_properties` | check supports | self-duality, rank, exact distance, local labelling; `twoflag.codes.SUPPORTS` | exhaustive: D3, D5, D7, D9 | 0.1 |
| `counts_crosscheck` | sweep result files | counts of T5; one-block formula over all 954 x 8! schedules of D5; block DP on the D7 list | exhaustive at D5 and on the D7 list; 3,000 sampled D7-invalid | 3.2 |
| `counts_d9` | sweep result files at D9 | block DP: 14,592 valid schedules have w* = 9; the 3,072 of D7 minus D9 have w* = 8 | exhaustive on both lists | 2.9 |
| `critical_patterns` | supports of all weight-d logicals; completion weights; one evaluation of the reduction with the smallest tolls that the single-octagon conditions allow | critical patterns from the families of T9; bound min over Y of the distance to Y plus d - 4; controls with one toll lowered; certified valid lists | exhaustive at d = 5, 7, 9: 256 patterns per octagon, 954 x 8! schedules | 14 |
| `d3_base` | w* of D3 | code table, block DP, column search, Pauli-frame circuit; bare weight-4 gadgets | exhaustive (one code) | 0.1 |
| `d5_local` | local criterion kappa(E) >= 5 - eta_5(E) | verdict of the block DP; shell coverage; tight patterns | sampled verdicts; exhaustive profiles (8!, 794,880 valid) | 2.9 |
| `dominance` | objective with a dominated pattern | objective with that pattern set to 0; DP with and without pruning | sampled: D5, D7, D9 | 1.9 |
| `duality` | Z-sector effect of ancilla Z faults; w*_Z | X-sector columns; w*_X from the reduction theorem | sampled: D5, D7 | 0.9 |
| `extended_columns` | kappa by its definition | minimum over the extended column family | exhaustive: 2970 strings, single-flag, bare, weight-4; sampled pi | 0.6 |
| `fault_mapping` | effect of every single circuit fault (Pauli frame) | the columns of the model; a distinct realising fault per column | every fault of D3 and of sampled D5, D7 rounds | 0.3 |
| `flag_swap` | columns and kappa of P | those of P with the flag labels exchanged | exhaustive: 2970 strings | 0.4 |
| `gadget_noiseless` | Clifford tableau of a gadget | tableau of the bare fan-out | exhaustive: 2970 strings and the weight-4 gadget, both sectors | 0.2 |
| `lemma_a` | kappa of a string with an empty window | kappa without that flag; column multisets | exhaustive: 1062 inadmissible strings | 0.3 |
| `lemma_b` | kappa of a string | kappa without one flag (pointwise >=) | exhaustive: 2970 strings, both flags | 0.4 |
| `lifting` | eta_7, eta_9 on shared rows | eta_5 + 2, eta_5 + 4, eta_7 + 2; multi-block violations counted | exhaustive: 256 patterns, all pattern tuples | 2.0 |
| `logical_parity` | membership in the row space of H | even weight | exhaustive at D3, D5; basis and 3,000 random kernel vectors at D7, D9 | 0.1 |
| `minplus_dp` | block DP, pruned and unpruned | literal minimum over all 256^B pattern tuples | sampled: D5, D7 (literal), D9 (pruned vs unpruned) | 2.9 |
| `multiround` | least undetectable logical in the R-round Pauli-frame circuit | w*(S); a realisation of a minimum bad set in a random round | D3; sampled D5; R = 1, 2, 3 | 2.3 |
| `multiround_stim` | determinism of the noiseless Stim circuit; least undetectable logical of its DEM | crossing condition; w*(S) | D3; sampled D5; R = 1, 2; CNOT-level interleavings | 0.7 |
| `orbit_expansion` | kappa of a schedule | push-forward of the orbit representative; table counts of T5 | exhaustive counts; 3,000 sampled schedules | 6.9 |
| `placement_census` | counts of strings, placements and legacy placements | direct enumeration; `twoflag.schedule` | exhaustive | 0.1 |
| `reduction` | w* by the block DP | search over all columns; search over the Stim DEM; uncapped tables | D3; sampled D5 (500), D7 (85) | 1.7 |
| `reduction_d9` | w* by the block DP at D9 | search over the Stim DEM (up to 8 faults) | 2 valid, 2 of D7 minus D9, 1 random | 7.5 |
| `relabeling` | kappa of (pi, P) from its columns | base table read through pi | sampled: 1,500 + 3 x 500 | 0.2 |
| `reversal` | columns, key minima and w* of the reversed schedule | those of the schedule; closure of the valid lists | exhaustive: 2970 strings, valid lists; sampled w* | 2.8 |
| `sector_reduction` | least logical fault set of the full Pauli fault model (Pauli frame) | w*(S) | D3; 24 sampled D5 schedules | 0.8 |
| `single_block` | single-block conditions | the D7 and D9 valid lists; certified minimum weights | exhaustive: 954 x 8! schedules | 7.8 |
| `single_flag_nogo` | single-block bound of one-flag and bare gadgets | d - 1 | exhaustive: 46 gadgets x 8! orders, D5, D7, D9 | 4.7 |
| `stim_columns` | least undetectable logical of the one-round Stim DEM, both sectors | w*(S) | D3; sampled D5 (45), D7 (6); 4 circuits each | 0.7 |
| `subadditivity` | kappa(E + E'), mu(s + s') | kappa(E) + kappa(E'), mu(s) + mu(s') | exhaustive for kappa, mu_3, mu_5; 2,000,000 random pairs for mu_7, mu_9 | 1.2 |
| `tl_equivalence` | distinguishability of F_t on the column model | w* >= 2t + 1 | sampled: D5, D7 | 2.7 |
| `w4_neutral` | M_d, by two constructions | mu_d | exhaustive: D3, D5 (literal), D3, D5, D7 (shortest paths) | 1.8 |

## Helpers

The scripts import from `checks/common.py`, which only re-exports `checks/lib/` (numpy only):

| module | content |
|---|---|
| `lib/report.py` | `Report`: the PASS/FAIL lines and the JSON record |
| `lib/codes.py` | check supports, `Code`, state keys, GF(2) linear algebra, exact code distance |
| `lib/placements.py` | event strings, admissibility, the 954 placements, the legacy 714 |
| `lib/columns.py` | location columns of a gadget, the toll table kappa, relabelling by pi |
| `lib/tables.py` | the code table mu_d and two constructions of M_d |
| `lib/dp.py` | w*(S) by the min-plus DP of the reduction theorem (`BlockDP`) |
| `lib/bruteforce.py` | all columns by explicit propagation; exhaustive meet in the middle over column keys (`mitm_min_bad`) |
| `lib/witness.py` | an explicit minimum bad set |
| `lib/frames.py` | an explicit round circuit and Pauli-frame propagation of its faults |
| `lib/results.py` | the valid lists of the sweep (read-only), random schedules |

`checks/stimlib.py` builds the Stim circuits from the text of the assumptions and has its own exhaustive search
over the symptoms of a detector error model (`min_weight`); of the helpers it uses only the check supports.

What is independent of what. Nothing in `proof/checks` imports `twoflag` for the logic it checks
(`code_properties` and `placement_census` compare the supports and the placement list with `twoflag`, read-only,
and several scripts read `twoflag/results`). The helpers are a second copy of the `twoflag` algorithms, not a
second derivation. The independent sides inside the checks are:

- `lib/bruteforce.py` against `lib/dp.py`: columns rebuilt by propagation and searched exhaustively, against the
  reduction theorem;
- `lib/frames.py` against the column model: every single fault of an explicit circuit;
- `stimlib.py` against the column model: Stim's detector error model of a circuit built from the assumptions,
  searched by `stimlib.min_weight`.

The two exhaustive searches are separate routines. `mitm_min_bad` (`lib/bruteforce.py`) serves the column model
and the Pauli-frame circuits; `min_weight` (`stimlib.py`) serves the Stim detector error models and does not call
`mitm_min_bad`. They share no code: `mitm_min_bad` keeps the distinct XORs of exactly s keys, `min_weight` the
XORs of all sets of at most a symptoms. They do share the principle: a minimum set splits into two halves whose
XORs differ exactly in the logical bit. So where a script compares a search over the detector error model with a
search over the columns or with the reduction theorem (`reduction`, `reduction_d9`), the two sides are
independent in how the keys are obtained and in the code of the search, but not in the idea of the search.
`proof/tests/test_meet_in_the_middle.py` compares both routines with direct enumeration and with each other.
Stim's own search for undetectable logical errors is not used in `proof/checks`.

## Tests (`proof/tests`)

| file | pins |
|---|---|
| `test_stimlib_circuits.py` | SHA-256 of the text of 40 circuits of `stimlib.py` (every option, all four codes) |
| `test_block_dp.py` | `BlockDP` equals a dict-based evaluation of the reduction theorem |
| `test_meet_in_the_middle.py` | `mitm_min_bad` and `stimlib.min_weight` equal direct enumeration and each other on Stim symptoms; their tables (`subset_xor_levels`, `SymptomXors.within`) equal enumeration |
| `test_recorded_summary.py` | every script reproduces its record in `results/checks_summary.json` (most are marked `slow`) |
| `test_proof_driver.py` | `run_all.py` options and summary layout; `make_certvalues.py` output equals `report/proof/certvalues.tex` |
| `test_proof_index.py` | this file lists every script, and its labels exist in `report/proof` |
