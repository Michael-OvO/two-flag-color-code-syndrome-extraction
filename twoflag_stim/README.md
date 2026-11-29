# twoflag_stim: independent physical-circuit cross-check

This package builds real Stim circuits for the 4.8.8 color code (d = 3, 5, 7, 9) with single-flag weight-4 gadgets and two-flag weight-8 gadgets, computes the **exact** circuit-level fault distance from the full detector error model (DEM), and compares it with what the canonical κ-table verifier (`twoflag/`) predicts.

It does not import the legacy `stim_analysis` package (removed; kept in git tag `archive/pre-cleanup`) or `twoflag` for any circuit or distance computation. The code supports are written into `circuits.py` by hand from the legacy spec, and the placement-id convention is re-derived in `placements.py`. `twoflag` is touched in exactly two places, both as *the thing being checked*: `campaign.py` reads the valid lists `twoflag/results/d{5,7,9}_valid.csv.gz` and asks the twoflag C++ binary for the reference weights of random D5 schedules, and one test compares the two placement lists.

## Files
- `placements.py`: the 954 placements, their 12-character codes and ids, the legacy (gap, twist) encoding, Lehmer rank/unrank.
- `circuits.py`: codes, gadgets, circuit builder (`build_circuit`, `experiment_a`, `experiment_b`, `experiment_both`).
- `distance.py`: three exact solvers on the hyperedge DEM (`decompose_errors=False`):
  - `exact_distance` / `exact_distances`: the C++ search `dem_mindist.cpp` (default; compiled on first use into `_build/`).
  - `stim_search`: `search_for_undetectable_logical_errors` with every limit disabled.
  - `milp_distance`: parity ILP solved by HiGHS through scipy.
- `campaign.py`: whole-set confirmation runs (writes `results/`).
- `solver_check.py`: re-validation of the C++ search against `stim_search` (D5) and the MILP (D7).
- `compare.py`: the earlier comparison against the legacy `fcc_port` / `ref.py` (needs `--spec DIR`).
- `results/`: summaries (tracked; see `.gitignore`).
- Tests: `tests/twoflag_stim/test_twoflag_stim.py`.

## Placement ids
A placement is the time order of the 12 CNOTs of a weight-8 gadget: 8 data CNOTs and two CNOTs per flag, each flag window enclosing at least one data CNOT, modulo swapping the two flag labels. Written as a 12-character string over `D`, `1`, `2` whose first flag character is `1`, there are 954 of them; the id is the index in the ASCII-sorted list (`1 < 2 < D`). `placements.py` derives this list itself. `campaign.check_valid_mapping` then checks every row of a valid list that carries a legacy config index: the id must equal that of the legacy pair `idx // 8!` (converted to a token string by `legacy_placement`), and π must equal the Lehmer unranking of `idx mod 8!`. All 16,128 legacy-indexed D7 rows, 13,056 D9 rows and 679,680 D5 rows pass, and the list is identical to `twoflag.schedule.all_placements()`.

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
1. **DEM = fault sets.** With `decompose_errors=False` every Pauli component of every noise channel is one hyperedge mechanism; mechanisms with identical (detectors, observables) are merged (`approximate_disjoint_errors` only changes probabilities, not supports). So the minimum number of mechanisms with empty symptom and odd observable parity equals the minimum number of fault locations forming an undetectable logical error.
2. **The search is complete** (`dem_mindist.cpp`). Iterative deepening on the bound B means a set found at B has minimum weight, hence is *minimal*. The search roots at the smallest-index observable mechanism of the set and branches over the mechanisms covering the least-covered unsatisfied detector (some mechanism of the remainder must cover it). Pruned are only: partial sets with empty symptom and even parity (the remainder would be a smaller logical), symptom counts above `remaining × max_degree`, and transposition-table states already refuted with at least the same budget (sound by the exchange argument in the source header). Leaves with budget ≤ T (T = 2 here; 3 for tiny DEMs) are resolved by an exact table of all symptoms of ≤ T mechanisms.
3. **Exact keys.** Both tables identify a symptom by its full detector bit words. The hash only selects a probe position and a 32-bit tag filter; every hit is confirmed by comparing all words, so a collision can cost time but never changes the answer. (The earlier version keyed both tables by a 64-bit hash alone; a collision could have pruned a live branch or missed a leaf, i.e. overstated a distance. A test builds a variant whose hash has only 4096 values and checks it gives identical answers.)
4. **Witness check.** Every reported set is re-verified in C++ and again in Python (distinct mechanisms, empty symptom, odd parity, size B).
5. **Cap.** The search runs up to `expected − 1` (or 8 at D9). A result of d means "no logical of weight ≤ d − 1"; since a weight-d data logical is always undetectable, d is then the exact distance.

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

### Solver re-validation (after the exact-key fix)
- Old (hash-only) and new (exact-key) binaries on identical DEMs: 2,280 cases (D5 400 × {A, AX, B2}, D7 300 × 3, D9 60 × 3), 0 differences.
- `stim_search` (exhaustive): 400 D5 schedules (300 random, 100 valid) × {A, AX, B2}, 0 mismatches; distances 2: 20, 3: 94, 4: 179, 5: 107.
- HiGHS MILP: 100 D5 combined circuits per observable (200 values), 0 mismatches; 30 D7 schedules (15 D7-valid, 15 random) × {A, AX}, all solved to optimality, 0 mismatches (MILP 0.3-10 s each).
- Weak-hash build (4096 hash values) gives identical answers (test).

### Timings (CPU seconds per schedule, 17 workers on 18 cores)
| | A | AX | B R=2 | B R=3 | combined |
|---|---|---|---|---|---|
| D5 | 0.02 | 0.02 | 0.014 | n/a | 0.07 |
| D7 | 0.016 | 0.016 | 0.024 | 0.045 | 1.25 |
| D9 | 0.05 | 0.05 | 0.40 | 0.82 | ~465 |

The leaf-table depth T = 2 (previously 3 whenever the triple table fit) made D9 Exp A about 40× faster: building a 6M-entry triple table cost far more than the search it saved. Circuits are now assembled as Stim text and parsed once (≈100× faster than `Circuit.append` per instruction).

### Earlier comparison with the legacy column model
`compare.py` (seeds 2026 and 99): D5 1,190 schedules and D7 490 schedules, A, B2 and B3 all equal to the legacy column model's exact value, and 8 D9 schedules equal to `fcc_port` pass/fail. That run used the X sector only and the hash-keyed solver; everything it covered is re-covered above.

## Running
```
.venv/bin/python -m pytest tests/twoflag_stim -q
.venv/bin/python -m twoflag_stim.campaign d7valid@9 --exps A,AX,B2      # see campaign.py for sets/experiments
.venv/bin/python -m twoflag_stim.solver_check
```
