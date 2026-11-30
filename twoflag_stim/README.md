# twoflag_stim: independent physical-circuit cross-check

This package builds real Stim circuits for the 4.8.8 color code (d = 3, 5, 7, 9) with single-flag weight-4 gadgets and two-flag weight-8 gadgets, computes the **exact** circuit-level fault distance from the full detector error model (DEM), and compares it with what the canonical κ-table verifier (`twoflag/`) predicts.

Nothing here imports `twoflag` for a circuit or a distance computation. The check supports are written out in `circuits.py` and the placement-id convention is derived again in `placements.py`. `twoflag` appears only as *the thing being checked*: `schedule_sets.py` reads the valid lists `twoflag/results/d{5,7,9}_valid.csv.gz` and asks the twoflag C++ verifier for the predicted weights of random schedules, and two tests compare the supports and the placement list of the two packages.

## Files
- `placements.py`: the 954 placements, their 12-character strings and ids, the legacy-714 (gaps, twist) encoding, Lehmer rank/unrank.
- `circuits.py`: codes, gadgets, circuit builder (`build_circuit`, `experiment_a`, `experiment_b`, `experiment_both`).
- `distance.py`: the DEM of a circuit and three solvers for its minimum-weight logical error on the hypergraph DEM (`decompose_errors=False`):
  - `exact_distance` / `exact_distances`: the C++ search `dem_mindist.cpp`, compiled on first use into `build/` (compiler: `$CXX` if set, else `clang++`; `g++` if that one is not found; the same rule as in `twoflag/` and `certify/`). Every distance reported below comes from it.
  - `milp_distance`: reference solver, a parity integer program solved by HiGHS through scipy.
  - `stim_search`: reference solver, Stim's `search_for_undetectable_logical_errors` with every truncation disabled (see "Reference solvers").
- `dem_mindist.cpp`: the exact search; its header states the algorithm and proves it correct.
- `schedule_sets.py`: the named schedule sets of the campaigns (`SETS`) and the distance predicted for each schedule.
- `campaign.py`: whole-set confirmation runs (`EXPERIMENTS`; writes `results/` unless given `--results-dir`).
- `solver_check.py`: comparison of the C++ search with `stim_search` (D5) and the MILP (D7); writes `results/solver_validation.json` unless given `--results-dir`.
- `results/`: summaries and per-schedule tables (tracked; see `.gitignore`).
- Tests: `tests/twoflag_stim/` (placements, circuits, column model, sectors, solver, brute-force comparison and input format of `dem_mindist`, pinned circuit text, drivers).

## Placement ids
A placement is the time order of the 12 CNOTs of a weight-8 gadget: 8 data CNOTs and two CNOTs per flag, each flag window enclosing at least one data CNOT, modulo swapping the two flag labels. Written as a 12-character string over `D`, `1`, `2` whose first flag character is `1`, there are 954 of them; the id is the index in the ASCII-sorted list (`1 < 2 < D`). `placements.py` derives this list itself. `schedule_sets.check_valid_mapping` then checks every row of a valid list that carries a legacy config index: the id must equal that of the legacy triple `idx // 8!` (converted to a token string by `legacy714_placement`), and π must equal the Lehmer unranking of `idx mod 8!`. All 16,128 legacy-indexed D7 rows, 13,056 D9 rows and 679,680 D5 rows pass, and the list is identical to `twoflag.schedule.all_placements()`.

## Circuits
Both sectors use the same event sequence (same π, same flag placement and twist):
- **X-check gadget**: ancilla `RX`, CNOT ancilla→data, flags `R` with CNOT ancilla→flag, ancilla `MX`, flags `M`. A flag catches an ancilla X fault between its two CNOTs (an X hook on the data).
- **Z-check gadget** (the Hadamard dual): ancilla `R`, CNOT data→ancilla, flags `RX` with CNOT flag→ancilla, ancilla `M`, flags `MX`. A flag catches an ancilla Z fault between its two CNOTs (a Z hook on the data).
- Weight-4 checks use `d f1s d d f1e d` in listed support order; all weight-8 checks use the same (π, placement). `flagged` selects which gadget types keep their flags (others keep the data order and drop the flag CNOTs).
- A **round** is the X sub-round then the Z sub-round (`order="ZX"` swaps them). CNOTs are packed greedily into layers that respect each gadget's order. Ancillas and flags are fresh every round.

**Memory experiments** (`basis`):
- `"Z"`: data in |0>, observable Z^n. Every X-type logical flips it: this is the **X sector**. Flags on X checks; noise kind `x`.
- `"X"`: data in |+>, observable X^n: the **Z sector**. Flags on Z checks; noise kind `z`.
- `"both"`: data |0>^n plus a noiseless reference qubit r in |+>, entangled by noiseless CNOTs r→data into a state stabilized by Z^n Z_r and X^n X_r. Both gadget types flagged, full depolarizing noise. After a noiseless first round (it fixes the X-check frame), R noisy rounds and a noiseless last round, noiseless `MPP` measurements of Z^n Z_r and X^n X_r are observables 0 and 1. The distance is the minimum over the two observables; each is searched separately.

**Detectors**: each syndrome against the previous round (the first round against the deterministic value where the initial state fixes it), every flag outcome in both sectors, and the final transversal readout against the last syndromes.

**Experiments**: A = noiseless round, noisy round, noiseless round, noiseless readout. B(R) = R noisy rounds, then a noisy readout (with data reset errors). `experiment_both(R)` as above.

**Noise** in a noisy round: a two-qubit channel after every CNOT, a one-qubit channel on every idle qubit in each CNOT layer and on the data at round start, flips after resets and on measurement results. Kind `depolarize` uses `DEPOLARIZE1/2` and flips in both bases. Kind `x` is its X projection (`PAULI_CHANNEL_2` with IX, XI, XX, `X_ERROR`, Z-basis flips only); kind `z` is the Z projection. A projection is enough for a single-sector memory: the X part of any depolarizing fault is itself a fault of the model, and the X-sector detectors and Z^n see only X components (dually for `z`). The full depolarizing combined circuit checks this directly.

## Why the computed distance is exact
A *logical* is a set of DEM mechanisms whose combined symptom is empty and which flips the observable; the distance is the minimum size of a logical.

1. **DEM = fault sets.** With `decompose_errors=False` every Pauli component of every noise channel is one hyperedge mechanism; mechanisms with identical (detectors, observables) are merged (`approximate_disjoint_errors` only changes probabilities, not supports). So the minimum size of a logical equals the minimum number of fault locations forming an undetectable logical error. `dem_mechanisms` drops what cannot be part of a minimum logical: `error(0)` instructions (the error cannot occur; Stim never emits one from a circuit and its own searches skip them), mechanisms without any effect, and repetitions of a mechanism.
2. **The search is exact** (`dem_mindist.cpp`; the header of the file has the full proof). For B = 1, 2, ... the program looks for a logical of size exactly B, knowing that none of smaller size exists. Every observable-flipping mechanism r is tried as a root: the search starts from P = {r} and does not use observable-flipping mechanisms of index below r. At a partial set P with symptom S, parity o and `left` = B − |P| mechanisms to go, it branches over the mechanisms that cover the least-covered detector of S.
   *Invariant:* if the search of P fails, no set R of at most `left` usable mechanisms has symptom S and parity o + 1. It holds for each way a node fails:
   - S is empty and o is even: R would be a logical of size below B.
   - S has more detectors than `left` mechanisms can flip.
   - `left` ≤ T: a table of all sets of at most T mechanisms lists no such R (T = 2 on these circuits, 3 for tiny DEMs).
   - (S, o) was refuted before, during the same B, with at least the same budget. That search ran under the same or an earlier root, so it could use every mechanism this one can; the invariant involves P only through (S, o, `left`), so it carries over.
   - every child failed: R would contain a mechanism covering the chosen detector, and that child was searched.

   *Completeness:* a logical L of size B whose smallest observable-flipping mechanism is r gives R = L − {r} at root r, so that root cannot fail. If every root fails there is no logical of size B.
3. **Exact keys.** Both tables identify a symptom by its full detector bit words. The hash only selects a probe position and a 32-bit tag filter; every hit is confirmed by comparing all words, so a collision can cost time but never changes the answer.
4. **Witness check.** Every reported set is re-verified in C++ and again in Python (distinct mechanisms, empty symptom, odd parity, size B).
5. **Cap.** The search runs up to `expected − 1` (or 8 at D9). A result of d means "no logical of weight ≤ d − 1"; since a weight-d data logical is always undetectable, d is then the exact distance.
6. **Regression tests.** `tests/twoflag_stim/test_dem_mindist_brute_force.py` compares the production build and a stress build (leaf-table depth 1 and only 4096 hash values, so that small inputs reach the branching, the refutation table and hash collisions) with brute force over all subsets on 340 small random hypergraph DEMs: duplicate mechanisms, empty symptoms, weight-1 logicals, detectors listed several times in one mechanism (even and odd counts), caps below the answer, DEMs without a logical, minimum logicals up to weight 10, symptoms longer than one 64-bit word. The test asserts the largest answer of each instance family, so these numbers cannot go stale silently. Designed cases cover the two properties of the refutation table (budget and parity), the cancelling of repeated detectors and the rejection of malformed input.

## Reference solvers
`stim_search` and `milp_distance` exist only to cross-check `exact_distance` (`solver_check.py` and the tests); no reported distance comes from them.

Stim documents `search_for_undetectable_logical_errors` as a heuristic: its `dont_explore_*` arguments truncate the search, a truncated search can miss the shortest logical, and Stim gives no guarantee about what it finds. `stim_search` therefore calls it with both size limits above the number of detectors and with the degree-increase cut off, so that nothing is truncated; its agreement with `exact_distance` is evidence from an independent implementation, not a proof.

## Stim version
The stored results were produced with Stim 1.16.0 (`distance.STIM_VERSION_OF_RESULTS`). The DEM of a circuit is computed by Stim, so results from another version need the same checks again. `pyproject.toml` pins `stim==1.16.0`, so an install from it gets that version. Campaign and solver-check summaries written by the current drivers record `stim_version` (the stored files predate that field), and the test that pins the text of 40 circuits is skipped under another version.

## Results (2026-11-29)
Every run compares each schedule's exact circuit distance with the value the κ-table verifier predicts (`expected`). Full per-schedule tables are in `results/*.csv.gz`, summaries (histograms, mismatches with witnesses, timings) in `results/*.json`. **No mismatch anywhere.**

### Exhaustive confirmation of the valid sets (Exp A and Exp B, both sectors)
D9-valid ⊂ D7-valid, so the d = 9 runs over all 17,664 D7-valid schedules cover all 14,592 D9-valid schedules and all 3,072 D7-valid-but-D9-invalid ones.

| set | n | expected | A (X sector) | AX (Z sector) | B R=2 (X sector) | B R=3 (X sector) | wall |
|---|---|---|---|---|---|---|---|
| all D7-valid at d=7 | 17,664 | 7: 17,664 | 7: 17,664 | 7: 17,664 | 7: 17,664 | 7: 17,664 | 106 s |
| all D7-valid at d=9 | 17,664 | 9: 14,592, 8: 3,072 | identical | identical | identical | identical | 513 s + 849 s |

"Identical" means row by row: the 14,592 schedules in `d9_valid.csv.gz` have circuit distance exactly 9, and the other 3,072 exactly 8, in every experiment.

### D5 samples
| set | n | expected | A | AX | B R=2 | B R=2, X basis |
|---|---|---|---|---|---|---|
| D5-valid, stratified (95 per placement, all 212 placements) | 20,140 | 5: 20,140 | all equal | all equal | all equal | all equal |
| random over 954 × 8! (twoflag exact weights) | 20,000 | 2: 863, 3: 7,274, 4: 11,448, 5: 415 | all equal | all equal | all equal | all equal |

### Z sector = X sector (duality) and the combined depolarizing circuit
The X-basis memory with flagged Z-check gadgets (same events, same twist) gives the same exact distance as the Z-basis memory on every schedule tested: all 17,664 D7-valid at d = 7 and at d = 9 (Exp A; the B columns above are Z-basis), 20,140 + 20,000 D5 schedules (Exp A and Exp B R=2) and 2,000 random D7 schedules (A and B R=2; 3: 45, 4: 477, 5: 1,198, 6: 279, 7: 1).

The combined circuit (both gadget types flagged, full `DEPOLARIZE1/2` noise, observables Z^n Z_r and X^n X_r) gives (d_Z, d_X) = (expected, expected) on:
- 3,180 D5-valid (stratified) and 3,000 random D5 schedules (2: 130, 3: 1,104, 4: 1,713, 5: 53),
- 3,000 D7-valid and 2,000 random D7 schedules,
- 34 D7-valid schedules at d = 9 (26 at (9, 9), 8 at (8, 8)); about 8 CPU-minutes each.

Exp A with full depolarizing noise on the Z-basis memory (`Adep`) equals the X-projected value on the same 6,180 D5 schedules.

### Solver validation
- An earlier solver version that keyed its tables by a 64-bit hash alone and the exact-key solver on identical DEMs: 2,280 cases (D5 400 × {A, AX, B2}, D7 300 × 3, D9 60 × 3), 0 differences. The hash-only version was never committed (the first committed `dem_mindist.cpp`, in 5ccb9be, already compares full words), so this comparison cannot be repeated from the repository.
- `stim_search` (untruncated): 400 D5 schedules (300 random, 100 valid) × {A, AX, B2}, 0 mismatches; distances 2: 20, 3: 94, 4: 179, 5: 107.
- HiGHS MILP: 100 D5 combined circuits per observable (200 values), 0 mismatches; 30 D7 schedules (15 D7-valid, 15 random) × {A, AX}, all solved to optimality, 0 mismatches (MILP 0.3-10 s each).
- Weak-hash build (4096 hash values) gives identical answers (test).

### Timings (CPU seconds per schedule, 17 workers on 18 cores)
| | A | AX | B R=2 | B R=3 | combined |
|---|---|---|---|---|---|
| D5 | 0.02 | 0.02 | 0.014 | n/a | 0.07 |
| D7 | 0.016 | 0.016 | 0.024 | 0.045 | 1.25 |
| D9 | 0.05 | 0.05 | 0.40 | 0.82 | ~465 |

The leaf table has depth T = 2 on these circuits: a triple table (6M entries at D9) costs far more to build than the search it saves. Circuits are assembled as Stim text and parsed once, which is about 100× faster than `Circuit.append` per instruction.

### Earlier comparison with the legacy column model
`twoflag_stim/compare.py` (in commits 5ccb9be to 7b9b4ef, removed afterwards) gave, for seeds 2026 and 99: D5 1,190 schedules and D7 490 schedules, A, B2 and B3 all equal to the legacy column model's exact value, and 8 D9 schedules equal to `fcc_port` pass/fail. The script needed two legacy inputs, `ref.py` and a compiled `fcc_port`, passed through `--spec DIR`; neither was ever committed to this repository, so the run cannot be repeated from it. It used the X sector only and the hash-keyed solver; everything it covered is re-covered above.

## Running
```
.venv/bin/python -m pytest tests/twoflag_stim -q
.venv/bin/python -m twoflag_stim.campaign d7valid@9 --exps A,AX,B2 --threads 4 --results-dir /tmp/stim   # sets: schedule_sets.py, experiments: campaign.py
.venv/bin/python -m twoflag_stim.solver_check --threads 4 --results-dir /tmp/stim
```
Both drivers write into `--results-dir`, by default `twoflag_stim/results`, the tracked results. Without `--results-dir` a run overwrites the stored file of the same name: a campaign of the same set and experiments (unless it is given a `--tag`, which is appended to the file name), or `solver_validation.json`. `--threads` is the number of worker processes (default: `$TWOFLAG_THREADS`, else all cores but one; `--procs` is accepted as an alias).

The defaults of `solver_check` (`--n5 300 --n5valid 100 --n7 30 --nboth 100 --seed 7`) are the parameters of the stored `results/solver_validation.json`; `tests/twoflag_stim/test_stim_drivers.py` checks the defaults against the sample sizes in that file, and a rerun with them on 2026-11-30 gave the same counts, histograms and per-schedule distances (only the timings and the order of the D7 records differed). The campaign behind a stored file is named by the file: `d7valid_at9__A+AX+B2.json` is `d7valid@9 --exps A,AX,B2`, and a third part such as `__dep` is the `--tag`.
