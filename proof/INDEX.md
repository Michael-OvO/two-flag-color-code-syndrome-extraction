# Machine checks of the proof

Every lemma, proposition and theorem of `report/proof` that has a machine check names its script as
`proof/checks/<name>.py`. This file is the map in both directions.

```
.venv/bin/python proof/run_all.py                      # all 36 scripts -> proof/results/checks_summary.json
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
| Lemma (code properties); Assumption (uniform schedule and local labelling) | `lem:code`, `as:uniform` | `code_properties` |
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
| Lemma (private-flag decomposition) | `lem:decomp` | `reduction` |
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
| Certificate scheme; who checks what | `sec:whochecks` | `certificate_summary`, `certificates`, `code_properties` |
| Theorem T8 (boundary-kernel formula); Corollary (toll decomposition) | `thm:T8`, `cor:toll` | `boundary_kernel` |
| Corollary (local criterion for D5) | `cor:d5local` | `d5_local` |
| Computational fact (single-block sufficiency) | `fact:singleblock` | `single_block` |
| Lemma (lifting); Corollary (nesting into D5) | `lem:lifting`, `cor:nest` | `lifting` |
| Corollary (nesting D9 in D7, computer-assisted) | `cor:nest97` | `lifting`, `single_block` |
| Computational fact (the difference D7 minus D9) | `fact:nest97` | `counts_d9`, `reduction_d9`, `certificate_summary` |

## From script to what it compares

"Exhaustive" and "sampled" say how the cases are chosen; within a case every comparison is exact. Time: seconds
for the script alone on the laptop of the recorded run.

| script | compares | with | cases | s |
|---|---|---|---|---:|
| `boundary_kernel` | toll table kappa | boundary size of the time pattern; minimum over the 16 flag assignments | exhaustive: 954 placements, 256 patterns | 0.2 |
| `cb_contrast` | Chamberland-Beverland 2-flag condition | explicit violating sets of one or two faults | exhaustive: 2970 strings | 0.1 |
| `certificate_summary` | `certify/results/certificate_summary.json` | sweep results, source hashes, `certvalues.tex`, checker supports | the whole certificate | 1.9 |
| `certificates` | bad set extracted from the reduction theorem; "no bad set below d" | XOR of independently built columns; meet in the middle over all columns | sampled: D5, D7, D9 invalid; D5, D7 valid | 3.5 |
| `coarse_flags` | pattern-aware criterion | existence of a collision for a decoder that sees only "flagged" | sampled valid schedules, D5 and D7 | 0.9 |
| `code_properties` | check supports | self-duality, rank, exact distance, local labelling; `twoflag.codes.SUPPORTS` | exhaustive: D3, D5, D7, D9 | 0.1 |
| `counts_crosscheck` | sweep result files | counts of T5; one-block formula over all 954 x 8! schedules of D5; block DP on the D7 list | exhaustive at D5 and on the D7 list; 3,000 sampled D7-invalid | 3.2 |
| `counts_d9` | sweep result files at D9 | block DP: 14,592 valid schedules have w* = 9; the 3,072 of D7 minus D9 have w* = 8 | exhaustive on both lists | 2.9 |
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
| `lib/bruteforce.py` | all columns by explicit propagation; exhaustive meet in the middle (`mitm_min_bad`) |
| `lib/witness.py` | an explicit minimum bad set |
| `lib/frames.py` | an explicit round circuit and Pauli-frame propagation of its faults |
| `lib/results.py` | the valid lists of the sweep (read-only), random schedules |

`checks/stimlib.py` builds the Stim circuits from the text of the assumptions; of the helpers it uses only the
check supports and `mitm_min_bad`.

What is independent of what. Nothing in `proof/checks` imports `twoflag` for the logic it checks
(`code_properties` and `placement_census` compare the supports and the placement list with `twoflag`, read-only,
and several scripts read `twoflag/results`). The helpers are a second copy of the `twoflag` algorithms, not a
second derivation. The independent sides inside the checks are:

- `lib/bruteforce.py` against `lib/dp.py`: columns rebuilt by propagation and searched exhaustively, against the
  reduction theorem;
- `lib/frames.py` against the column model: every single fault of an explicit circuit;
- `stimlib.py` against the column model: Stim's detector error model of a circuit built from the assumptions.

`mitm_min_bad` is shared by the column search and the Stim search, so the statement "no bad set below d" rests on
it in both; `proof/tests/test_meet_in_the_middle.py` compares it with direct enumeration.

## Tests (`proof/tests`)

| file | pins |
|---|---|
| `test_stimlib_circuits.py` | SHA-256 of the text of 40 circuits of `stimlib.py` (every option, all four codes) |
| `test_block_dp.py` | `BlockDP` equals a dict-based evaluation of the reduction theorem |
| `test_meet_in_the_middle.py` | `mitm_min_bad` and `subset_xor_levels` equal direct enumeration |
| `test_recorded_summary.py` | every script reproduces its record in `results/checks_summary.json` (most are marked `slow`) |
| `test_proof_driver.py` | `run_all.py` options and summary layout; `make_certvalues.py` output equals `report/proof/certvalues.tex` |
| `test_proof_index.py` | this file lists every script, and its labels exist in `report/proof` |
