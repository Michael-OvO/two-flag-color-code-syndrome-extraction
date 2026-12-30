# Memory experiments: does distance preservation show up in logical error rates?

Numerical experiment for the two-flag paper. The claim under test is an **exponent**, not a threshold: a syndrome-extraction gadget whose circuit-level distance is D should give a logical error rate p_L ∝ p^⌈D/2⌉ at small p. A distance-preserving two-flag schedule on the d = 5 code should therefore show p³, a schedule with minimum bad-set weight 4 or 3 should show p², one with weight 2 should show p.

Status words used below: **exact** = exhaustive enumeration with no sampling; **Monte Carlo** = sampled, with the stated counts; **theorem** = follows from the definition of the decoder and the circuit distance.

## Outcome in brief

1. **Minimum-weight decoder: the predicted exponent appears for every gadget tested, and only distance-preserving two-flag schedules reach the top exponent.** For all 328 sampled gadgets at d = 5 (three rounds) and all 124 at d = 7 (one round), in both noise models, the lowest order with a non-zero failure probability is exactly ⌈D/2⌉, where D is the exact circuit distance of that circuit (exact for orders 1 to 3; order 4 at d = 7 is Monte Carlo). The 49 distance-5 two-flag schedules at d = 5 have no failure from any one or two faults (exact) and p_L = A_3 p³ (1 + O(Np)); the 16 distance-7 schedules at d = 7 have no failure from any one, two or three faults (exact). Every one-flag gadget, every flag-free gadget and every invalid two-flag schedule in the sample has a lower order. At d = 7 the separation between D = 7 and D = 5, 6 rests on this exact enumeration; it is not resolved by direct sampling at the p that can be sampled.
2. **This agreement is a consistency check, not independent evidence.** For a minimum-weight decoder the order ⌈D/2⌉ is a theorem once D is known (Sec. "Decoders"). What the experiment adds is (a) a check, by a separate pipeline, that the circuits have the distance the certificate predicts, (b) the coefficients, (c) the range of p in which the leading order is visible, and (d) what a generic decoder does.
3. **How much the exponent matters depends on the noise model.** Without idle errors the lower-order term of a non-preserving gadget dominates below p ≈ 6·10⁻⁴ to 10⁻³; for the representative gadgets, at p = 10⁻⁴ the D = 4 one-flag gadget is 9.5 times worse and the D = 4 two-flag schedule 13 times worse than a distance-preserving schedule, at p = 10⁻³ about 2 times worse. With idle errors on every qubit in every CNOT layer, the p³ coefficient is so large (A_3 ≈ 10⁷) that the lower-order term only dominates below p ≈ 4·10⁻⁵ to 2·10⁻⁴; at p = 10⁻⁴ all representative gadgets with D ≥ 3 lie within a factor of about 2 of each other, and at p = 10⁻³ their order follows the number of fault locations N, not D (the two lowest p_L belong to a D = 3 two-flag schedule with N = 1806 and to the flag-free gadget with N = 1542; the distance-preserving representatives have N = 2058 to 2337).
4. **BP+OSD does not realise the distance.** With the settings used, BP+OSD fails on some pairs of faults for every one of the 49 distance-5 schedules (exact enumeration of all pairs), with a p² coefficient comparable to that of invalid schedules under the same decoder. In direct Monte Carlo its two-lowest-point exponent for the distance-5 gadgets is 2.1 to 2.5, against 2.9 to 3.1 for the minimum-weight decoder on the same shots. Under BP+OSD, valid and invalid schedules are not separated at order p².
5. **No threshold statement.** Absolute rates are high (p_L ≈ 0.6% to 1.2% per three-round experiment at p = 10⁻³ with idle errors, d = 5), and nothing here estimates a threshold or a pseudo-threshold.

## Design

**Circuits.** Z-basis memory experiment `B(R)` of `twoflag_stim.circuits.build_circuit` (imported read-only): data in |0⟩ⁿ, R noisy rounds (X sub-round, then Z sub-round), noisy transversal Z readout, observable Zⁿ. X-check gadgets carry the flags under test; weight-4 checks always use the fixed single-flag gadget `d f1s d d f1e d`; all weight-8 checks use the same schedule. Z-check gadgets are unflagged (their hook errors are Z-type and cannot flip Zⁿ). d = 5 uses R = 3 (59 detectors); d = 7 uses R = 1 (48 detectors), because the tables below hold a syndrome in one 64-bit word.

**Gadgets compared.**
- two flags per octagon: schedules from the valid lists `twoflag/results/d{5,7,9}_valid.csv.gz` (classes V9, V7∖V9, V5∖V7) and uniformly random (placement, π) over the 954 × 8! space;
- one flag per octagon: all 36 windows (flag start in gap i, end in gap j > i) with random π;
- no flag on the octagon: the 8 data CNOTs only, identity and random π.

Each gadget is classified by the **exact circuit distance D of the very circuit that is simulated** (`twoflag_stim.distance.exact_distance`, search capped at d − 1), not by the column model.

**Noise (exact statement).** `twoflag_stim.circuits.Noise('depolarize', p)`, one parameter p:
- after every CNOT: `DEPOLARIZE2(p)` on its two qubits;
- in every CNOT layer: `DEPOLARIZE1(p)` on every qubit of the current sub-round that the layer does not touch (all data qubits and all ancillas and flags of that sub-round, including ancillas waiting before their first or after their last CNOT);
- at the start of every round and before the final readout: `DEPOLARIZE1(p)` on every data qubit;
- after every reset: `X_ERROR(p)` after `R`, `Z_ERROR(p)` after `RX` (data initialisation, ancillas and flags, every round);
- every measurement result (`M`, `MX`, including the final data readout) is flipped with probability p.

CNOTs are packed into layers by the builder's greedy as-soon-as-possible rule; the number of layers, and so the number of idle locations, depends on the schedule. This is the model **"with idle errors"** (`standard` in the files). The model **"without idle errors"** (`noidle`) deletes every `DEPOLARIZE1`; CNOT, reset and measurement faults remain. A *fault location* is one target (pair) of one noise instruction. Every location fails independently with the same probability p and then applies a uniformly random non-identity Pauli of its channel (1, 3 or 15 choices). N denotes the number of locations: 454 without idle errors for every two-flag schedule at d = 5 (270 CNOTs, 92 resets, 92 measurements), and 1806 to 2337 with idle errors depending on the layer packing.

**Detectors used.** The circuit is simulated with the full depolarizing noise, but the detectors that compare X-syndromes are removed before decoding: they respond only to Z-type errors, which cannot flip Zⁿ, and carry information on X errors only through Y-error correlations, which no decoder here uses. All Z-syndrome detectors, all flag detectors and the readout detectors are kept. 35% to 37% (with idle errors) or 25% to 26% (without) of the faults have no effect on the kept detectors or the observable.

**p_L** is the probability, per experiment (R rounds plus readout), that the decoder's prediction of Zⁿ is wrong.

## Decoders

**Minimum-weight decoder (MW).** Let the *mechanisms* be the distinct non-trivial effects (set of detectors, observable bit) of single faults: 266 for the two-flag circuits at d = 5 (254 with one flag, 248 with none), about 200 at d = 7. For a syndrome s let w*(s) be the least number of mechanisms whose detector sets XOR to s. The decoder returns the observable value o that maximises the sum, over all sets of w*(s) mechanisms with syndrome s and observable o, of the product of their rates (rate of a mechanism = Σ over the faults that produce it of 1/k, k the number of Paulis of the location); ties give o = 0. This is the p → 0 limit of maximum-likelihood decoding of the independent-mechanism model, and it does not depend on p. It is implemented by exact tables of all single mechanisms, all pairs and all triples (2.3 million syndromes of minimum weight 3 at d = 5), and by exact on-demand combination of these tables for w* = 4, 5, 6. Syndromes with w* ≥ 7 are not decoded and are **counted as failures** ("give-ups"; their numbers are in `results/main*.json`; at most 1.9·10⁻⁴ of the shots, reached at the largest p of a series).

*Theorem (what is guaranteed).* If the circuit distance is D, every set of at most ⌊(D − 1)/2⌋ faults is decoded correctly: a minimum-weight explanation E of the syndrome of a fault set F satisfies |E| + |F| ≤ D − 1, so E ⊕ F is undetectable and too light to be a logical operator. Conversely some set of ⌈D/2⌉ faults fails: half of a minimum-weight logical operator is either beaten or tied by its complement. So for this decoder f_w = 0 for w < ⌈D/2⌉ and f_⌈D/2⌉ > 0 are consequences of D. The enumeration below confirms both, for every circuit, without using D.

**BP+OSD.** Package `ldpc` 2.4.1 (`BpOsdDecoder`) on the same hypergraph (check matrix detectors × mechanisms, priors rate × p): min-sum with scaling 0.625, parallel schedule, 100 iterations, OSD-CS of order 10. Flag detectors are ordinary rows. It is a generic decoder with no distance guarantee. In direct Monte Carlo the prior is the actual p; in the enumerations of single faults and pairs the prior is p = 10⁻⁴.

## Method

**Fault-count expansion.** Because all N locations fail independently with the same probability,

    p_L(p) = Σ_w  C(N, w) p^w (1 − p)^(N − w) f_w ,

where f_w is the failure probability given that exactly w locations fail (uniformly random set of w locations, uniformly random Pauli at each). For a decoder that does not depend on p, f_w does not depend on p. This is an identity, not an approximation.
- f_1, f_2, f_3: **exact**, by enumeration of all ordered triples of effect classes (267³ at d = 5), with inclusion-exclusion for coincident locations.
- f_4, f_5, f_6: **Monte Carlo** over random fault sets (10⁶, 2·10⁵, 4·10⁴ sets per circuit for MW).
- The sum is truncated at w = 6. The truncated sum is a lower bound and adding P(W > 6) gives an upper bound; curves are drawn and compared with direct sampling only where P(W > 6) is below 10% of the value.
- A_w = C(N, w) f_w. If f_w = 0 for w < t then p_L = A_t p^t (1 + O(Np)); the *local exponent* d ln p_L / d ln p is computed from the formula.

**Direct Monte Carlo.** The Stim circuit itself is sampled (`compile_detector_sampler`, up to 10⁸ shots per point) and every distinct syndrome is decoded by MW and by BP+OSD (the same shots for both). This uses none of the fault tables for sampling, so it checks the fault-count expansion end to end. Intervals are 95% Wilson intervals.

**Exponents reported.** (i) the exact leading order (first w with f_w > 0); (ii) the local exponent of the expansion at given p; (iii) from direct sampling, the slope between the two lowest p and a weighted power-law fit over all sampled p. Only (i) and (ii) at small p test the claim; (iii) is taken where p_L is measurable, which is where higher orders already contribute.

## Validation (cases with a known answer)

| check | result |
|---|---|
| fault table against Stim's own detector error model of the noisy circuit, every census row (656 at d = 5, 248 at d = 7) | same set of mechanisms in every case; probabilities agree to a relative 1.7·10⁻⁵ at p = 10⁻⁶ (the difference is the expected O(p) term) |
| MW decoder against brute force over all subsets of ≤ 6 mechanisms (model restricted to 40 mechanisms; 120 syndromes with w* = 1…6) | w* and prediction identical in all 120 |
| w* of the MW decoder against an integer program (HiGHS) on the full model, 240 syndromes from 1 to 6 random faults | identical in all 240 (w* from 0 to 5) |
| exact f_2, f_3 against Monte Carlo over 4·10⁵ random fault sets, a valid and an invalid schedule | exact values inside the 95% intervals |
| known answer: D = 5 must give f_1 = f_2 = 0 | holds for all 49 distance-5 schedules in both noise models; prediction "first non-zero order = ⌈D/2⌉" violated in 0 of 656 rows (d = 5) and 0 of 248 rows (d = 7) |
| direct sampling against the expansion, d = 5, 70 points where the truncation bound is tight | rms z = 0.95, largest |z| = 2.4, none above 3 |

`validate.py` reproduces rows 2 to 4 (`results/validation.json`); rows 1 and 5 are columns of the census files; row 6 is in `results/summary.json`.

## Results, d = 5, three rounds

Figure: `logical_error_rates.pdf`. (a), (b) p_L against p for nine representative gadgets, minimum-weight decoder: lines are the fault-count expansion, symbols are direct Monte Carlo with 95% intervals. (c) local exponent of the expansion without idle errors. (d) the coefficient A_2 of p² for all 328 sampled schedules with idle errors, for both decoders.

### Census of 328 gadgets (exact, both noise models)

Sample (seed 20261130): 16 schedules from each of V9, V7∖V9, V5∖V7; 200 uniformly random two-flag schedules; 72 one-flag gadgets (36 windows × 2 orders); 8 flag-free orders. Exact circuit distances of the three-round circuits: all 48 schedules from the valid lists have D = 5; the 200 random ones have D = 2, 3, 4, 5 for 5, 65, 129, 1 schedules (the one with D = 5 is in the D5-valid list, and no other random one is); one-flag gadgets have D = 2, 3, 4 for 9, 32, 31 (none reaches 5, in line with the single-flag no-go result reproduced elsewhere in this repository); flag-free orders have D = 2, 3, 4 for 1, 6, 1. D is the same with and without idle errors for every schedule.

Coefficients A_w = C(N, w) f_w of the minimum-weight decoder, median [min, max] over the class; "0 (all)" means exactly zero for every schedule of the class:

| noise | class | n | A_1 | A_2 | A_3 | A_2 of BP+OSD |
|---|---|---|---|---|---|---|
| with idle | two flags, D = 5 | 49 | 0 (all) | 0 (all) | 9.9·10⁶ [7.4·10⁶, 1.6·10⁷] | 1320 [346, 1890] |
| with idle | two flags, D = 4 | 129 | 0 (all) | 258 [36, 925] | 1.05·10⁷ [7.5·10⁶, 1.7·10⁷] | 1500 [450, 2510] |
| with idle | two flags, D = 3 | 65 | 0 (all) | 897 [185, 2760] | 1.2·10⁷ [7.8·10⁶, 1.9·10⁷] | 2160 [1320, 4270] |
| with idle | two flags, D = 2 | 5 | 1.6 (all) | 5200 [4050, 8940] | 1.8·10⁷ [1.2·10⁷, 2.3·10⁷] | 7090 [5050, 10600] |
| with idle | one flag, D = 4 | 31 | 0 (all) | 304 [49, 730] | 8.4·10⁶ [5.9·10⁶, 1.3·10⁷] | 1310 [518, 3100] |
| with idle | one flag, D = 3 | 32 | 0 (all) | 1180 [212, 2290] | 1.05·10⁷ [7.2·10⁶, 1.6·10⁷] | 2100 [756, 3300] |
| with idle | one flag, D = 2 | 9 | 1.6 [1.6, 3.6] | 4880 [4100, 8240] | 1.4·10⁷ [1.3·10⁷, 1.8·10⁷] | 6110 [4840, 9040] |
| with idle | no flag, D = 4 / 3 / 2 | 1 / 6 / 1 | 0 / 0 / 1.6 | 309 / 1320 [746, 2040] / 3700 | 5.4·10⁶ / 8.6·10⁶ / 8.2·10⁶ | 837 / 2120 / 4650 |
| without idle | two flags, D = 5 | 49 | 0 (all) | 0 (all) | 9.0·10⁴ [8.8·10⁴, 9.6·10⁴] | not computed |
| without idle | two flags, D = 4 | 129 | 0 (all) | 41 [4.2, 128] | 1.1·10⁵ [9.1·10⁴, 1.5·10⁵] | |
| without idle | two flags, D = 3 | 65 | 0 (all) | 90 [33, 215] | 1.3·10⁵ [1.0·10⁵, 1.9·10⁵] | |
| without idle | two flags, D = 2 | 5 | 1.6 (all) | 886 [815, 1210] | 3.2·10⁵ [2.9·10⁵, 4.3·10⁵] | |
| without idle | one flag, D = 4 | 31 | 0 (all) | 50 [10, 115] | 1.1·10⁵ [9.5·10⁴, 1.4·10⁵] | |
| without idle | one flag, D = 3 | 32 | 0 (all) | 115 [42, 230] | 1.4·10⁵ [1.05·10⁵, 1.9·10⁵] | |
| without idle | one flag, D = 2 | 9 | 1.6 (all) | 864 [776, 943] | 3.1·10⁵ [2.7·10⁵, 3.4·10⁵] | |
| without idle | no flag, D = 4 / 3 / 2 | 1 / 6 / 1 | 0 / 0 / 1.6 | 62 / 149 [122, 181] / 807 | 1.2·10⁵ / 1.5·10⁵ / 2.8·10⁵ | |

Reading: (i) A_2 = 0 exactly for all 49 distance-5 schedules and A_2 > 0 for every gadget with D ≤ 4; A_1 > 0 exactly when D = 2. (ii) Among distance-5 schedules A_3 varies by a factor 2.2 with idle errors and by only 10% without: with idle errors A_3 follows the number of locations, A_3 ∝ N^2.9 (correlation 0.995 between ln A_3 and ln N), i.e. it is set by how many CNOT layers the greedy packing needs for the schedule. (iii) Under BP+OSD the p² coefficient of the distance-5 schedules is of the same size as that of the D = 4 schedules.

### Representative gadgets

The representative of a class is the first schedule of that class in sample order (rule fixed before the runs; `run_main.REPRESENTATIVES`).

| label | gadget on the octagon | π | lists | D |
|---|---|---|---|---|
| 2F-V9 | `d f1s d d f2s d d d d f1e f2e d` | 76023145 | V5, V7, V9 | 5 |
| 2F-V7 | `d f1s d d d f2s d d f1e d f2e d` | 30457261 | V5, V7 | 5 |
| 2F-V5 | `d f1s d f2s d d d d f1e d f2e d` | 25071634 | V5 | 5 |
| 2F-D4 | `d d f1s d d d f2s d d d f2e f1e` | 35167042 | none | 4 |
| 2F-D3 | `d f1s f2s d d d d d d f2e d f1e` | 17354026 | none | 3 |
| 2F-D2 | `d f1s f2s d f1e d f2e d d d d d` | 12605374 | none | 2 |
| 1F-D4 | `f1s d f1e d d d d d d d` | 36051247 | one flag | 4 |
| 1F-D3 | `f1s d f1e d d d d d d d` | 35601724 | one flag | 3 |
| bare | `d d d d d d d d` | 01234567 | no flag | 3 |

Minimum-weight decoder. "leading order" is exact. p_× is the p at which the leading term equals the next one, A_t p^t = A_(t+1) p^(t+1): below it the leading order dominates. "slope" is the direct Monte Carlo slope between the two lowest p (5·10⁻⁵ and 10⁻⁴ with idle errors, 2·10⁻⁴ and 5·10⁻⁴ without), ± one standard error.

| noise | gadget | D | N | A_1 | A_2 | A_3 | leading order | p_× | slope, MW | slope, BP+OSD |
|---|---|---|---|---|---|---|---|---|---|---|
| with idle | 2F-V9 | 5 | 2337 | 0 | 0 | 1.60·10⁷ | 3 | 5.0·10⁻⁴ | 3.02 ± 0.12 | 2.26 ± 0.07 |
| with idle | 2F-V7 | 5 | 2337 | 0 | 0 | 1.59·10⁷ | 3 | 4.9·10⁻⁴ | 2.96 ± 0.12 | 2.54 ± 0.08 |
| with idle | 2F-V5 | 5 | 2058 | 0 | 0 | 1.10·10⁷ | 3 | 5.7·10⁻⁴ | 2.88 ± 0.14 | 2.21 ± 0.08 |
| with idle | 2F-D4 | 4 | 2160 | 0 | 925 | 1.41·10⁷ | 2 | 6.5·10⁻⁵ | 2.42 ± 0.09 | 2.15 ± 0.07 |
| with idle | 2F-D3 | 3 | 1806 | 0 | 311 | 7.9·10⁶ | 2 | 3.9·10⁻⁵ | 2.59 ± 0.13 | 2.16 ± 0.08 |
| with idle | 2F-D2 | 2 | 2058 | 1.6 | 5200 | 1.81·10⁷ | 1 | 3.1·10⁻⁴ | 1.13 ± 0.02 | 1.13 ± 0.02 |
| with idle | 1F-D4 | 4 | 1821 | 0 | 670 | 1.02·10⁷ | 2 | 6.6·10⁻⁵ | 2.39 ± 0.10 | 2.21 ± 0.08 |
| with idle | 1F-D3 | 3 | 1920 | 0 | 1920 | 1.31·10⁷ | 2 | 1.5·10⁻⁴ | 2.19 ± 0.07 | 2.07 ± 0.06 |
| with idle | bare | 3 | 1542 | 0 | 2040 | 8.5·10⁶ | 2 | 2.4·10⁻⁴ | 2.11 ± 0.07 | 2.08 ± 0.06 |
| without idle | 2F-V9 | 5 | 454 | 0 | 0 | 9.45·10⁴ | 3 | 2.4·10⁻³ | 3.13 ± 0.14 | 2.20 ± 0.07 |
| without idle | 2F-V7 | 5 | 454 | 0 | 0 | 9.56·10⁴ | 3 | 2.5·10⁻³ | 2.97 ± 0.13 | 2.31 ± 0.07 |
| without idle | 2F-V5 | 5 | 454 | 0 | 0 | 9.12·10⁴ | 3 | 2.4·10⁻³ | 2.92 ± 0.13 | 2.12 ± 0.07 |
| without idle | 2F-D4 | 4 | 454 | 0 | 113 | 1.36·10⁵ | 2 | 8.3·10⁻⁴ | 2.17 ± 0.05 | 2.13 ± 0.05 |
| without idle | 2F-D3 | 3 | 454 | 0 | 72.9 | 1.22·10⁵ | 2 | 6.0·10⁻⁴ | 2.27 ± 0.07 | 2.09 ± 0.05 |
| without idle | 2F-D2 | 2 | 454 | 1.6 | 886 | 3.20·10⁵ | 1 | 1.8·10⁻³ | 1.06 ± 0.01 | see below |
| without idle | 1F-D4 | 4 | 442 | 0 | 79.9 | 1.31·10⁵ | 2 | 6.1·10⁻⁴ | 2.29 ± 0.07 | 1.97 ± 0.05 |
| without idle | 1F-D3 | 3 | 442 | 0 | 145 | 1.50·10⁵ | 2 | 9.7·10⁻⁴ | 2.13 ± 0.05 | 2.14 ± 0.04 |
| without idle | bare | 3 | 430 | 0 | 181 | 1.63·10⁵ | 2 | 1.1·10⁻³ | 2.11 ± 0.04 | 2.05 ± 0.04 |

The local exponent of the expansion at p = 10⁻⁶ is 3.00 for the three distance-5 gadgets, 2.00 to 2.02 for D = 3, 4 and 1.00 for D = 2, in both noise models (`results/tables.md`).

p_L of the minimum-weight decoder from the expansion, as a ratio to 2F-V9 (the absolute value for 2F-V9 is in the first row):

| gadget | with idle: p = 10⁻⁶ | 10⁻⁵ | 3·10⁻⁵ | 10⁻⁴ | without idle: p = 10⁻⁶ | 10⁻⁵ | 10⁻⁴ | 10⁻³ |
|---|---|---|---|---|---|---|---|---|
| 2F-V9, p_L | 1.60·10⁻¹¹ | 1.60·10⁻⁸ | 4.28·10⁻⁷ | 1.55·10⁻⁵ | 9.45·10⁻¹⁴ | 9.44·10⁻¹¹ | 9.41·10⁻⁸ | 9.06·10⁻⁵ |
| 2F-V7 | 1.00 | 1.00 | 1.00 | 1.00 | 1.01 | 1.01 | 1.01 | 1.01 |
| 2F-V5 | 0.69 | 0.69 | 0.69 | 0.69 | 0.97 | 0.97 | 0.97 | 0.97 |
| 2F-D4 | 58 | 6.6 | 2.7 | 1.36 | 1190 | 120 | 12.9 | 2.1 |
| 2F-D3 | 20 | 2.4 | 1.11 | 0.66 | 773 | 78 | 8.7 | 1.7 |
| 2F-D2 | 1.0·10⁵ | 1020 | 117 | 12 | 1.7·10⁷ | 1.7·10⁵ | 1720 | 20 |
| 1F-D4 | 42 | 4.8 | 2.0 | 1.00 | 846 | 86 | 9.5 | 1.9 |
| 1F-D3 | 120 | 12.6 | 4.6 | 1.83 | 1540 | 155 | 16.3 | 2.5 |
| bare | 128 | 13.1 | 4.6 | 1.65 | 1920 | 193 | 20.2 | 2.9 |

Direct Monte Carlo, minimum-weight decoder, lowest p (failures / shots; the full table with all p and both decoders is in `results/tables.md`):

| gadget | with idle, p = 5·10⁻⁵ | with idle, p = 10⁻³ | without idle, p = 2·10⁻⁴ | without idle, p = 4·10⁻³ |
|---|---|---|---|---|
| 2F-V9 | 192 / 10⁸ | 11718 / 10⁶ | 66 / 10⁸ | 2133 / 4·10⁵ |
| 2F-V7 | 195 / 10⁸ | 11222 / 10⁶ | 79 / 10⁸ | 2119 / 4·10⁵ |
| 2F-V5 | 136 / 10⁸ | 8256 / 10⁶ | 78 / 10⁸ | 2025 / 4·10⁵ |
| 2F-D4 | 378 / 10⁸ | 9683 / 10⁶ | 541 / 10⁸ | 2593 / 4·10⁵ |
| 2F-D3 | 166 / 10⁸ | 5739 / 10⁶ | 353 / 10⁸ | 2392 / 4·10⁵ |
| 2F-D2 | 8610 / 10⁸ | 11564 / 10⁶ | 32516 / 10⁸ | 5301 / 4·10⁵ |
| 1F-D4 | 286 / 10⁸ | 7371 / 10⁶ | 362 / 10⁸ | 2548 / 4·10⁵ |
| 1F-D3 | 607 / 10⁸ | 8882 / 10⁶ | 674 / 10⁸ | 2819 / 4·10⁵ |
| bare | 584 / 10⁸ | 6188 / 10⁶ | 845 / 10⁸ | 2925 / 4·10⁵ |

Without idle errors the separation is visible in the raw counts at the lowest p: 66 to 79 failures in 10⁸ shots for the three distance-5 gadgets against 353 to 845 for every gadget with D = 3 or 4. With idle errors the lowest sampled p (5·10⁻⁵) is at the crossover p_× of the D = 4 gadgets, so the counts of the D = 3 and D = 4 gadgets are only 0.9 to 3.2 times that of 2F-V9; the D = 3 two-flag schedule, which has 23% fewer locations than 2F-V9, has fewer failures than 2F-V9.

### BP+OSD

Exact enumeration of all single faults and all pairs (prior p = 10⁻⁴, with idle errors): f_1 = 0 for every gadget with D ≥ 3, but f_2 > 0 for all 49 distance-5 schedules (census table, last column). On the same shots as above, BP+OSD has 2.3 to 5 times as many failures as the minimum-weight decoder for the distance-5 gadgets at the lowest p (with idle errors 692, 447, 464 against 192, 195, 136 in 10⁸ shots; without, 329, 278, 361 against 66, 79, 78), which is the size of its p² term (for 2F-V9 with idle errors: A_2 p² = 1830 × (5·10⁻⁵)² × 10⁸ = 458 additional failures expected, 500 observed).

A scan of settings on one D9-valid schedule (`bposd_settings.py`, exact f_2 over all pairs; the minimum-weight decoder has f_2 = 0): min-sum, OSD-CS 10, priors 10⁻³ / 10⁻⁴ / 10⁻⁵: 8.7·10⁻⁴ / 6.6·10⁻⁴ / 6.8·10⁻⁴; OSD-CS 40: 8.1·10⁻⁴ (prior 10⁻³), 5.7·10⁻⁴ (10⁻⁵); 30 or 1000 iterations: 8.9·10⁻⁴, 6.9·10⁻⁴; product-sum: 2.4·10⁻³; OSD-E 8: 1.4·10⁻³; OSD-0: 7.5·10⁻³ (prior 10⁻³, where it also fails on single faults, f_1 = 1.1·10⁻³) and 4.1·10⁻³ (prior 10⁻⁵). None of the eleven settings reaches f_2 = 0.

BP+OSD is also unstable against the prior in two cases without idle errors: with prior 10⁻⁴ it fails on single faults for the flag-free gadget (f_1 = 0.018, although D = 3), and for 2F-D2 its failure rate at p = 2·10⁻⁴ (114074 in 10⁸ shots) is 3.5 times that of the minimum-weight decoder and higher than its own rate at p = 5·10⁻⁴ (34858 in 4·10⁷); the slope for that row is therefore not quoted.

## Results, d = 7, one round

Figure: `logical_error_rates_d7.pdf` (same layout as panels (a) to (c) of the main figure). One noisy round followed by the noisy readout is the smallest multi-step experiment; it is used because its 48 detectors fit the 64-bit tables.

**Census of 124 gadgets (both noise models).** 8 schedules from each valid class, 60 random two-flag schedules, 36 one-flag gadgets (one order per window), 4 flag-free orders. Exact circuit distances: all 16 schedules of V9 and V7∖V9 have D = 7; the 8 of V5∖V7 have D = 5 (3 schedules) or 6 (5); the 60 random ones have D = 3, 4, 5, 6 for 2, 13, 35, 10 (none has D = 7 and none is in the D7-valid list); one-flag gadgets have D = 4, 5, 6 for 16, 18, 2 (none reaches 7); flag-free orders have D = 4, 5 for 2, 2.

For the minimum-weight decoder, in every one of the 248 rows the first non-zero order is ⌈D/2⌉:
- D = 7 (16 schedules): f_1 = f_2 = f_3 = 0 **exactly**; f_4 > 0 (Monte Carlo, 10⁵ fault sets per schedule in the census, 10⁶ for the representatives). A_4 = 3.5·10⁸ [2.7·10⁸, 7.0·10⁸] with idle errors and 2.3·10⁶ [2.1·10⁶, 2.5·10⁶] without (median [min, max]).
- D = 5, 6 (two flags 53, one flag 20, no flag 2): f_1 = f_2 = 0 exactly and f_3 > 0 exactly. A_3 is smaller for D = 6 than for D = 5 (two flags, with idle errors: median 1.1·10⁴ against 5.6·10⁴; without: 680 against 2900).
- D = 3, 4: f_2 > 0 exactly.

The full class table is in `results/tables_d7.md`.

**Representatives** (first schedule of each class in sample order):

| label | gadget on every octagon | π | D |
|---|---|---|---|
| 2F-V9 | `d f1s d d f2s d d d d f1e f2e d` | 76023145 | 7 |
| 2F-V7 | `f1s d d f2s d d f1e d d d d f2e` | 74165023 | 7 |
| 2F-V5 | `f1s d d d d f2s d d f1e d f2e d` | 52630714 | 5 |
| 2F-D6 | `d f1s d f2s d f2e d d f1e d d d` | 61457230 | 6 |
| 2F-D5 | `d d f1s d d d f2s d d d f2e f1e` | 35167042 | 5 |
| 2F-D4 | `d d d f1s d f2s d f2e d d d f1e` | 23470615 | 4 |
| 2F-D3 | `d d d d f1s f2s d f1e f2e d d d` | 10372645 | 3 |
| 1F-D6 | `f1s d d d d d d d f1e d` | 37245016 | 6 |
| bare | `d d d d d d d d` | 01234567 | 5 |

In the generated tables below, f_4 carries its Monte Carlo standard error, A_w = C(N, w) f_w, and p_x is the p at which the leading term equals the next one.

**Representative gadgets, with idle errors (minimum-weight decoder)**

| gadget | D | N | f_1 | f_2 | f_3 | f_4 | A_1 | A_2 | A_3 | A_4 | leading order | p_x | exponent at p=1e-6 | exponent at p=1e-4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2F-V9 | 7 | 1506 | 0 | 0 | 0 | 0.00299 ± 5e-05 | 0 | 0 | 0 | 6.39e+08 | 4 | 0.00081 | 4.00 | 3.97 |
| 2F-V7 | 7 | 1176 | 0 | 0 | 0 | 0.00344 ± 6e-05 | 0 | 0 | 0 | 2.73e+08 | 4 | 0.001 | 4.00 | 3.98 |
| 2F-V5 | 5 | 1176 | 0 | 0 | 7.85e-05 | 0.00407 ± 6e-05 | 0 | 0 | 2.12e+04 | 3.23e+08 | 3 | 6.6e-05 | 3.01 | 3.56 |
| 2F-D6 | 6 | 1222 | 0 | 0 | 8.98e-05 | 0.00404 ± 6e-05 | 0 | 0 | 2.73e+04 | 3.74e+08 | 3 | 7.3e-05 | 3.01 | 3.54 |
| 2F-D5 | 5 | 1176 | 0 | 0 | 0.000304 | 0.00481 ± 7e-05 | 0 | 0 | 8.22e+04 | 3.81e+08 | 3 | 0.00022 | 3.00 | 3.25 |
| 2F-D4 | 4 | 1176 | 0 | 1.64e-05 | 0.000392 | 0.00485 ± 7e-05 | 0 | 11.3 | 1.06e+05 | 3.85e+08 | 2 | 0.00011 | 2.01 | 2.62 |
| 2F-D3 | 3 | 1176 | 0 | 0.000307 | 0.00202 | 0.00878 ± 9e-05 | 0 | 212 | 5.47e+05 | 6.96e+08 | 2 | 0.00039 | 2.00 | 2.14 |
| 1F-D6 | 6 | 1018 | 0 | 0 | 7.01e-05 | 0.00466 ± 7e-05 | 0 | 0 | 1.23e+04 | 2.07e+08 | 3 | 5.9e-05 | 3.02 | 3.60 |
| bare | 5 | 872 | 0 | 0 | 0.000993 | 0.00864 ± 9e-05 | 0 | 0 | 1.09e+05 | 2.07e+08 | 3 | 0.00053 | 3.00 | 3.09 |

**Direct Monte Carlo, with idle errors: failures MW; failures BP+OSD / shots**

| gadget | p = 0.0003 | p = 0.0005 | p = 0.001 | p = 0.0015 | fitted exponent MW | fitted exponent BP+OSD |
|---|---|---|---|---|---|---|
| 2F-V9 | 263; 447 / 5e7 | 347; 453 / 1e7 | 478; 540 / 1e6 | 485; 505 / 2e5 | 3.81 ± 0.04 | 3.51 ± 0.04 |
| 2F-V7 | 100; 237 / 5e7 | 165; 255 / 1e7 | 222; 272 / 1e6 | 229; 239 / 2e5 | 3.90 ± 0.07 | 3.43 ± 0.05 |
| 2F-V5 | 142; 434 / 5e7 | 198; 367 / 1e7 | 254; 372 / 1e6 | 206; 243 / 2e5 | 3.66 ± 0.06 | 3.11 ± 0.04 |
| 2F-D6 | 157; 277 / 5e7 | 199; 291 / 1e7 | 289; 327 / 1e6 | 251; 256 / 2e5 | 3.75 ± 0.06 | 3.40 ± 0.05 |
| 2F-D5 | 255; 324 / 5e7 | 280; 315 / 1e7 | 305; 328 / 1e6 | 236; 235 / 2e5 | 3.39 ± 0.05 | 3.26 ± 0.05 |
| 2F-D4 | 251; 629 / 5e7 | 288; 488 / 1e7 | 317; 419 / 1e6 | 247; 275 / 2e5 | 3.43 ± 0.05 | 2.93 ± 0.04 |
| 2F-D3 | 1411; 1551 / 5e7 | 1042; 1102 / 1e7 | 665; 730 / 1e6 | 433; 412 / 2e5 | 2.67 ± 0.03 | 2.62 ± 0.03 |
| 1F-D6 | 73; 189 / 5e7 | 139; 208 / 1e7 | 175; 218 / 1e6 | 142; 169 / 2e5 | 3.77 ± 0.08 | 3.37 ± 0.06 |
| bare | 197; 217 / 5e7 | 196; 214 / 1e7 | 205; 205 / 1e6 | 146; 142 / 2e5 | 3.27 ± 0.06 | 3.19 ± 0.06 |

**Representative gadgets, without idle errors (minimum-weight decoder)**

| gadget | D | N | f_1 | f_2 | f_3 | f_4 | A_1 | A_2 | A_3 | A_4 | leading order | p_x | exponent at p=1e-6 | exponent at p=1e-4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2F-V9 | 7 | 338 | 0 | 0 | 0 | 0.00437 ± 7e-05 | 0 | 0 | 0 | 2.33e+06 | 4 | 0.0036 | 4.00 | 3.99 |
| 2F-V7 | 7 | 338 | 0 | 0 | 0 | 0.00392 ± 6e-05 | 0 | 0 | 0 | 2.09e+06 | 4 | 0.0035 | 4.00 | 3.99 |
| 2F-V5 | 5 | 338 | 0 | 0 | 0.000182 | 0.00499 ± 7e-05 | 0 | 0 | 1.16e+03 | 2.67e+06 | 3 | 0.00043 | 3.00 | 3.16 |
| 2F-D6 | 6 | 338 | 0 | 0 | 0.000303 | 0.00566 ± 8e-05 | 0 | 0 | 1.93e+03 | 3.02e+06 | 3 | 0.00064 | 3.00 | 3.11 |
| 2F-D5 | 5 | 338 | 0 | 0 | 0.000749 | 0.00649 ± 8e-05 | 0 | 0 | 4.78e+03 | 3.47e+06 | 3 | 0.0014 | 3.00 | 3.04 |
| 2F-D4 | 4 | 338 | 0 | 4.87e-05 | 0.000684 | 0.00639 ± 8e-05 | 0 | 2.77 | 4.36e+03 | 3.41e+06 | 2 | 0.00064 | 2.00 | 2.12 |
| 2F-D3 | 3 | 338 | 0 | 0.00101 | 0.00458 | 0.0151 ± 0.0001 | 0 | 57.3 | 2.92e+04 | 8.07e+06 | 2 | 0.002 | 2.00 | 2.02 |
| 1F-D6 | 6 | 326 | 0 | 0 | 0.000186 | 0.0057 ± 8e-05 | 0 | 0 | 1.07e+03 | 2.64e+06 | 3 | 0.0004 | 3.00 | 3.17 |
| bare | 5 | 314 | 0 | 0 | 0.00171 | 0.0112 ± 0.0001 | 0 | 0 | 8.74e+03 | 4.44e+06 | 3 | 0.002 | 3.00 | 3.02 |

**Direct Monte Carlo, without idle errors: failures MW; failures BP+OSD / shots**

| gadget | p = 0.001 | p = 0.002 | p = 0.004 | fitted exponent MW | fitted exponent BP+OSD |
|---|---|---|---|---|---|
| 2F-V9 | 109; 451 / 5e7 | 178; 354 / 5e6 | 240; 415 / 5e5 | 3.87 ± 0.08 | 3.26 ± 0.05 |
| 2F-V7 | 107; 368 / 5e7 | 170; 345 / 5e6 | 227; 338 / 5e5 | 3.85 ± 0.08 | 3.26 ± 0.05 |
| 2F-V5 | 156; 895 / 5e7 | 194; 587 / 5e6 | 244; 493 / 5e5 | 3.65 ± 0.07 | 2.88 ± 0.04 |
| 2F-D6 | 198; 653 / 5e7 | 262; 467 / 5e6 | 292; 457 / 5e5 | 3.59 ± 0.07 | 3.05 ± 0.04 |
| 2F-D5 | 305; 412 / 5e7 | 317; 409 / 5e6 | 378; 450 / 5e5 | 3.48 ± 0.06 | 3.39 ± 0.05 |
| 2F-D4 | 430; 1260 / 5e7 | 334; 818 / 5e6 | 361; 598 / 5e5 | 3.19 ± 0.05 | 2.77 ± 0.04 |
| 2F-D3 | 3401; 4638 / 5e7 | 1607; 2063 / 5e6 | 924; 1128 / 5e5 | 2.35 ± 0.03 | 2.27 ± 0.02 |
| 1F-D6 | 179; 627 / 5e7 | 210; 439 / 5e6 | 284; 397 / 5e5 | 3.66 ± 0.07 | 2.98 ± 0.05 |
| bare | 528; 614 / 5e7 | 480; 546 / 5e6 | 436; 506 / 5e5 | 3.18 ± 0.05 | 3.18 ± 0.04 |

Reading of the d = 7 results.
- **Exact:** the two distance-7 representatives have no failing single, pair or triple of faults; every other representative has a failing triple or pair. The local exponent of the expansion at p = 10⁻⁶ is 4.00 for D = 7, 3.00 to 3.02 for D = 5, 6 and 2.00 to 2.01 for D = 3, 4.
- **Size of the gain, without idle errors:** relative to 2F-V9, at p = 10⁻⁴ the one-flag gadget with D = 6 (the best one-flag distance in the sample) has p_L larger by a factor 5.6, the two-flag gadgets with D = 5 or 6 by 6 to 21, the flag-free gadget by 38; at p = 10⁻³ these factors are 1.5, 1.5 to 3.0 and 4.7.
- **With idle errors the gain is confined to small p:** at p = 10⁻⁵ the factors are 2.2 (one flag, D = 6), 3.8 to 13 (two flags, D = 5, 6) and 17 (no flag); at p = 10⁻⁴ they are 0.50, 0.81 to 1.8 and 1.9, i.e. the one-flag gadget, which has 32% fewer fault locations than 2F-V9 (1018 against 1506), is then the better one. The two distance-7 representatives themselves differ by a factor 2.3 in A_4 because of their different numbers of locations (1506 and 1176).
- **Direct sampling does not separate D = 7 from D = 5, 6 at the p that can be sampled.** The slope between the two lowest sampled p is 3.7 ± 0.2 and 4.1 ± 0.3 for the two distance-7 gadgets with idle errors (4.0 ± 0.2 for both without), but 3.1 to 4.4 with idle errors and 3.2 to 3.7 without for the gadgets with D = 5 or 6: their p³ coefficients are small (p_× between 6·10⁻⁵ and 2·10⁻³), so at p ≥ 3·10⁻⁴ their p⁴ terms already dominate or compete. At d = 7 the distinction rests on the exact enumeration of triples, and direct sampling only confirms that the expansion is right (24 points with a tight truncation bound: rms z = 0.99, largest |z| = 2.3).
- **BP+OSD:** f_2 > 0 (exact, prior 10⁻⁴) for all 16 distance-7 schedules in both noise models, so its leading order is 2 instead of 4; the coefficient is small (A_2 between 0.85 and 60 with idle errors, median 8.2), and its two-lowest-point slopes for the distance-7 representatives are 3.0 to 3.3.

## What this shows

- **Exact, for the minimum-weight decoder:** in both noise models, no single fault and no pair of faults causes a logical failure for any of the 49 distance-5 two-flag schedules tested at d = 5, and some triple does; no single, pair or triple does for any of the 16 distance-7 schedules tested at d = 7 (one round). Every one-flag gadget (72 at d = 5, 36 at d = 7), every flag-free gadget and every invalid two-flag schedule tested fails at a lower order, the order being ⌈D/2⌉ of its own exact circuit distance. The valid classes V9, V7∖V9 and V5∖V7 are indistinguishable at d = 5 (all have D = 5 there), as expected.
- **Direct sampling agrees:** Stim sampling of the same circuits reproduces the fault-count expansion within statistical error, and the slope between the two lowest sampled p separates the classes (about 3 for D = 5; 2.1 to 2.6 for D = 3, 4; 1.1 for D = 2 at d = 5).
- **Size of the gain (minimum-weight decoder, representative gadgets, d = 5):** without idle errors a distance-preserving two-flag schedule has a lower p_L than the D = 4 one-flag gadget by a factor 1.9 at p = 10⁻³, 9.5 at 10⁻⁴ and 86 at 10⁻⁵; with idle errors the factors are below 1 at 10⁻³ (direct sampling: 7371 against 11718 failures in 10⁶ shots), 1.0 at 10⁻⁴ and 4.8 at 10⁻⁵.

## What this does not show

- **No independent confirmation of the exponent.** For the minimum-weight decoder the leading order is a theorem given D. The experiment confirms D through a second pipeline (a per-location fault table and exhaustive decoding of all pairs and triples, cross-checked against direct sampling), and measures coefficients; it does not add evidence beyond the exact distance computation that the distance is preserved.
- **No practical decoder that realises the distance.** The minimum-weight decoder uses tables of all triples of mechanisms and does not scale. The generic decoder tried (BP+OSD) does not reach the exponent: with it a distance-preserving schedule is not better at order p² than an invalid one. Later tests with Tesseract, Frontier and Relay-BP are in `experiments/decoders/` (2026-12-30): the first two, with equal priors and a wider search than the default, correct every set of at most (d − 1)/2 faults on all circuits tested.
- **No advantage at p ≈ 10⁻³ with idle errors.** In that model and range the logical error rate is governed by the number of fault locations (circuit depth after layer packing), and the extra flag CNOTs and the longer sub-round cost more than the higher distance gains. At d = 5 the ratio of p_L of the non-preserving representatives with D ≥ 3 to that of 2F-V9 is between 0.66 and 1.8 at p = 10⁻⁴ and between 2.4 and 13 at p = 10⁻⁵.
- **No threshold or pseudo-threshold, and no per-round rate.** p_L is per experiment of three rounds (d = 5) or one round (d = 7).
- **One basis.** Only the Z-basis memory (X-type faults, flags on X-check gadgets) was run. The builder's X-basis memory is the Hadamard dual of the same event sequence, so the same numbers are expected, but this was not run here.

## Limitations

1. Decoder: minimum-weight with leading-order likelihood tie-breaking on the independent-mechanism model; exact for w* ≤ 6, gives up above (counted as failure). It is not a maximum-likelihood decoder at finite p and ignores X-syndrome detectors (Y correlations).
2. f_w is exact only for w ≤ 3. f_4 to f_6 are Monte Carlo and the expansion is truncated at w = 6, so curves are restricted to the range where the truncation bound is below 10% (at d = 5 roughly p < 6·10⁻⁴ with idle errors and p < 3·10⁻³ without). At d = 7 the leading coefficient A_4 of the distance-7 schedules is itself a Monte Carlo estimate.
3. Noise model: a single parameter p for gates, idling, preparation and measurement; idle errors on every qubit of the sub-round in every CNOT layer; no separate measurement or reset duration. The model without idle errors is the opposite extreme. The layer packing is the builder's greedy rule and was not optimised; with idle errors the coefficients depend on it as much as on the schedule class.
4. Sizes: d = 5 with three rounds and d = 7 with one round, because a syndrome must fit in 64 bits. Three rounds at d = 7, or d = 9, would need wider keys and considerably larger tables of triples.
5. Sampling of schedules: 16 (d = 5) or 8 (d = 7) schedules per valid class and 200 or 60 random ones; one representative per class for the curves, chosen by a fixed rule, not by performance. The same schedule is used on every octagon.
6. BP+OSD: one setting in the main runs and eleven in a scan on one schedule. This shows that an off-the-shelf configuration is not sufficient, not that BP+OSD cannot be made to work.
7. Statistics: Wilson 95% intervals on direct sampling; ± values of slopes and of Monte Carlo f_w are one standard error. No correction for multiple comparisons in the 70-point agreement check (two points beyond 2σ, none beyond 3σ).

## Reproduction

Environment: Python 3.11.15, Stim 1.16.0, numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.2, **ldpc 2.4.1** (not previously in the project environment; installed with `uv pip install --python .venv/bin/python ldpc`, which also installed tqdm 4.70.1). Everything is seeded (seed 20261130).

Run from `experiments/memory/` with the project interpreter (`PY=../../.venv/bin/python`):

```
$PY validate.py                      # decoder and fault-table checks        1 process,   ~1 min
$PY census.py --procs 5              # d = 5 census, 328 gadgets             21 min wall (5 processes)
$PY run_main.py --procs 6            # d = 5 representatives                 33 min wall (6 processes)
$PY d7.py census --procs 5           # d = 7 census, 124 gadgets              6 min wall
$PY d7.py main --procs 6             # d = 7 representatives                 20 min wall
$PY bposd_settings.py                # BP+OSD settings scan                   2 min, 1 process
$PY analyze.py && $PY analyze.py --d 7    # tables, summaries, figures
$PY matrix_weights.py                # row and column weights of the decoding matrix, seconds
```

Wall times were measured on a shared 18-core machine under heavy load from other jobs. No run used more than 6 processes; each process is single-threaded.

## Files

| file | content |
|---|---|
| `memlib.py` | circuit wrapper, per-location fault table, minimum-weight decoder, BP+OSD wrapper, exact and sampled f_w, expansion |
| `census.py`, `run_main.py`, `d7.py`, `bposd_settings.py`, `validate.py`, `analyze.py` | drivers (see above) |
| `matrix_weights.py`, `results/matrix_weights.json` | sparsity of the decoding matrix with flags in both types of gadget, odd d = 5 to 17, one to five rounds: at most 11 detectors per effect and 348 effects per detector, constant from three rounds and d = 11 on |
| `logical_error_rates.pdf` | main figure (d = 5) |
| `logical_error_rates_d7.pdf` | d = 7, one round |
| `results/census.csv`, `results/census_d7.csv` | one row per gadget and noise model: schedule, D, N, exact f_1…f_3 (and Monte Carlo f_4 at d = 7), BP+OSD f_1, f_2, check against Stim's DEM |
| `results/main.json`, `results/main_d7.json` | representatives: exact and sampled f_w for both decoders, direct Monte Carlo counts (failures, give-ups, shots, shots by minimum weight) |
| `results/summary.json`, `results/summary_d7.json` | derived numbers: coefficients, crossovers, local exponents, fitted slopes, agreement of direct sampling with the expansion |
| `results/tables.md`, `results/tables_d7.md` | all tables, generated |
| `results/validation.json`, `results/bposd_settings.json` | validation and settings scan |
| `logs/` | run logs |
