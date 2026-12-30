# Do scalable decoders realize the distance of the two-flag memory circuits?

Question of Balint Pato on Sec. IX of the article. An exact lookup-table decoder that looks for the fewest faults corrects every set of at most (d − 1)/2 faults of a distance-preserving two-flag circuit; BP+OSD does not. Do newer scalable decoders? Tested here: **Tesseract** (arXiv:2503.10988), **Relay-BP** (arXiv:2506.01779), **Frontier** and **BP-guided Frontier** (arXiv:2612.15295), with BP+OSD as in `experiments/memory/`.

A decoder *realizes the distance* of a circuit if it decodes correctly **every** set of at most (d − 1)/2 faults. This is checked by exact enumeration, not by sampling: one failing pair at d = 5 means a logical error rate of order p² instead of p³, even if that pair is too rare to be seen in a simulation.

## Outcome

Yes, on every circuit tested: **Tesseract with the package's "long beam"** and **Guided Frontier with the window Δ = (22, 40)**, both with *uniform priors* (see Method), correct every set of at most two faults on all 100 circuits at d = 5 and every set of at most three faults on all 34 circuits at d = 7, for flags on one type of gadget and on both. BP+OSD and Relay-BP do not. The package defaults of Tesseract and Frontier are not enough at d = 7.

Number of circuits on which the decoder corrects **every** set of at most (d − 1)/2 faults (`own` / `XZ`, sector detectors), and the same for Eq. (1) when the decoder sees all detectors (`XZall`, 2 circuits per distance):

| decoder | prior | d = 5, of 100 | d = 7, of 34 | `XZall`, d = 5 / d = 7 | realizes the distance? |
|---|---|---|---|---|---|
| BP+OSD | uniform; p = 10⁻³ to 10⁻⁵ | 0 / 0 | 0 / 0 | 0 / 0 of 2 (10⁻⁵) | no; also fails on pairs at d = 7 |
| Relay-BP, package default | uniform; 10⁻⁴, 10⁻⁵ | 0 / 0 | 0 / 0 of 2 | – / 0 of 2 (10⁻⁵) | no; also fails on pairs at d = 7 for some circuits |
| Relay-BP, 100 solutions | 10⁻⁵ | 69 / 65 | 0 / 0 of 2; all pairs right on 34 / 34 | – / 0 of 2 | no |
| Tesseract, package default | uniform | **100 / 100** | 6 / 8 | not run | d = 5 yes, d = 7 no |
| Tesseract, long beam | uniform | **100 / 100** | **34 / 34** | **2 / 2 of 2** | **yes, on all circuits tested** |
| Guided Frontier, package default | uniform | 86 / 88 | 0 / 0 | 0 / 0 of 2 (10⁻⁵) | no |
| Guided Frontier, Δ = (22, 40) | uniform | **100 / 100** | **34 / 34** | **2 / 2 of 2** | **yes, on all circuits tested** |
| Frontier, Δ = (22, 40) | uniform | **100 / 100** | **2 / 2** of 2 | not run | yes where tested (d = 7: Eq. (1) only) |

"of 2": Eq. (1) only, with and without idle errors. In the X basis (`XZ_X`, d = 5, 16 circuits) the picture is the same: Tesseract with the default beam and both Frontier versions with Δ = (22, 40) 16 of 16.

Uniform priors cost something at a finite p: on Eq. (1) the logical error rate is 1.3 to 1.6 (Guided Frontier) and 1.4 to 2.0 (Tesseract) times that of the minimum-weight decoder at the sampled p. With prior = the actual p, both agree with the minimum-weight decoder within the intervals, but then the enumeration at a fixed prior is no proof for all p.

## Circuits

Those of `experiments/memory/` (Z-basis memory, `twoflag_stim.circuits`): d = 5 with 3 rounds, d = 7 with 1 round, with (`standard`) and without (`noidle`) idle errors, the same noise model and the same decoding problem (detectors × classes of faults, priors rate × p). Schedules: Eq. (1) of the article first, then the schedules of the memory census whose exact circuit distance is d (49 at d = 5, 16 at d = 7). A *circuit* below is one schedule with one noise model, so there are 100 at d = 5 and 34 at d = 7.

| variant | flags | detectors given to the decoder | detectors, classes of faults: d = 5 | d = 7 |
|---|---|---|---|---|
| `own` | X-type gadgets only (the circuits of the article) | Z-type syndromes, flags of the X-type gadgets | 59, 266 | 48, 199 |
| `XZ` | both types of gadget (`flagged="XZ"`): the real syndrome-extraction round | the same | 59, 266 | 48, 199 |
| `XZ_X` | both, memory in the X basis | X-type syndromes, flags of the Z-type gadgets | 59, 266 | not run |
| `XZall` | both | all: both syndromes, all flags | 102, 1325 | 66, 331 |

In `own` and `XZ` the decoder sees one sector, as in the memory experiment: X errors only. `XZall` keeps the correlations between X and Z errors (Y errors) and makes the check matrix five times larger at d = 5.

## Method

**What is exact.** A fault is one location with one of its Pauli components. Faults with the same detectors and the same effect on the observable form a class. `declib.FaultSets` lists all sets of 1, 2 (and at d = 7: 3) classes, decodes every distinct syndrome once and counts, with inclusion–exclusion for coinciding locations, the exact integer number of sets of faults at different locations that are decoded wrongly. For Eq. (1) with idle errors these are 39,585,333 pairs at d = 5 and 25,708,618,036 triples at d = 7 (`own`). A shot that a decoder gives up on counts as wrong.

**The prior matters.** All these decoders look for the *most likely* error (Frontier: the most likely class of errors), and this depends on the p in the priors. At p = 10⁻³ with idle errors, three likely faults can beat two unlikely ones, so even an exact most-likely-error decoder "fails" on some pairs. This is right at that p and is not a loss of distance; it disappears as p → 0. `prior_threshold.py` finds where, with a search without pruning. The question of the distance is therefore asked at small priors (p = 10⁻⁴, 10⁻⁵, in the settings scan also 10⁻⁶) and with *uniform* priors: the same prior for every class of faults, for which most likely means fewest faults.

**What a zero means.** With uniform priors the decoder does not depend on p. Zero failing sets of at most (d − 1)/2 faults then prove, for that circuit, a logical error rate of order p^((d+1)/2). With prior = p a zero at 10⁻⁵ is a statement about the decoder with that prior only.

**What is sampled.** `sample.py`, Eq. (1) only: the Stim circuit is sampled at several p, the same shots for all decoders, prior = the actual p, 95 % Wilson intervals. Reference: the exact minimum-weight decoder of `experiments/memory/memlib.py`.

## Validation (`validate.py`, `results/validation.json`, `logs/validate.log`)

| check | result |
|---|---|
| fault tables (computed here by propagating every fault with `stim.FlipSimulator`) against `memlib.py` and against Stim's detector error models | same classes and rates, 13 of 13 circuits (`memlib.py`: the 9 with at most 63 detectors) |
| number of failing pairs against a direct enumeration of all pairs of faults (BP+OSD0) | equal: 733,613 |
| f₁, f₂ (f₃) of the minimum-weight decoder against the census of `experiments/memory` | 16 of 16 |
| recorded BP+OSD values of `experiments/memory` | 23 of 23 to all recorded digits on the Mac; 20 of 23 on the x86 cluster, where the rounding of the message passing differs |
| minimum-weight decoder on all circuits used here with at most 63 detectors | zero failing sets, as it must be |
| Eq. (1), d = 5, `own`, six decoders at priors 10⁻⁵ and uniform: enumeration repeated on the Mac | same counts as on the cluster, except BP+OSD with uniform priors (7,544 / 3,420 instead of 7,672 / 3,548; rounding again) |
| sampling against enumeration: BP+OSD minus minimum weight, divided by p², d = 5, `own` | with idle errors 1424 ± 96 (p = 5·10⁻⁵) and 1238 ± 87 (10⁻⁴), from the enumeration 1379 (prior 10⁻⁵) and 1332 (10⁻⁴) |

## Settings

Chosen on one circuit, Eq. (1) at d = 5 with three rounds and idle errors (`tune.py`, seven priors, 55 settings; all of them are in the first table of `results/tables.md`), then kept fixed (`settings.py`).

| name | settings | tried |
|---|---|---|
| BP+OSD | as in the article: min-sum 0.625, 100 iterations, OSD-CS 10 | 11 settings already in `experiments/memory` |
| Tesseract | package default: beam 5, no climbing | beam 0, 1, 2, 5, 10, ∞, "short beam", "long beam"; beam 0 and 1 fail |
| Relay-BP, package default | γ₀ = 0.1, 80/60 iterations, 60 sets, stop at 5 solutions | |
| Relay-BP | the same with 300 sets, stop at 100 solutions | stop at 1, 5, 20, 100, 1000 solutions; 60 to 1000 sets; five ranges of γ; γ₀ = 0, 0.1, 0.65, 0.9; α = 0.625, 0.9, 1; iterations. No failing pair at all priors ≤ 10⁻⁴ and uniform only with ≥ 100 solutions, default γ₀, γ, α and ≥ 60 iterations per set |
| (Guided) Frontier, package default | Δ = (13, 22), BP screening; guided: β = 0.75, unguided: β = 0 | |
| (Guided) Frontier | Δ = (22, 40), no screening | Δ = (6, 13) to (40, 80); K = 32 to 262,144; screening; block size |

**Added after the first enumerations, not chosen on Eq. (1) at d = 5:** "Tesseract, long beam" (beam 20, climbing, 21 detector orders; the package's own preset), because the default beam failed at d = 7; "(Guided) Frontier, wider window" (Δ = (40, 80)), because Δ = (22, 40) failed at d = 7 with prior 10⁻⁵.

## Results

All tables, with every prior: `results/tables.md`. Below, the largest number of failing sets over the circuits and the number for Eq. (1) with / without idle errors; flags on X-type gadgets (`own`). The numbers for `XZ` are similar.

| decoder, prior | d = 5, pairs: Eq. (1) | largest of 100 | d = 7, sets of ≤ 3: Eq. (1) | largest of 34 |
|---|---|---|---|---|
| BP+OSD, uniform | 7,672 / 3,548 | 40,797 | 21,882,661 / 5,490,505 | 35,336,135 |
| BP+OSD, 10⁻⁵ | 43,284 / 6,566 | 58,998 | 25,095,788 / 7,305,137 | – |
| Relay-BP, package default, 10⁻⁵ | 64,646 / 14,072 | 94,280 | 26,465,748 / 4,466,062 | – |
| Relay-BP, 100 solutions, 10⁻⁵ | 0 / 0 | 2,357 | 5,266,305 / 970,670 | – |
| Tesseract, package default, uniform | 0 / 0 | 0 | 1,440 / 320 | 17,472 |
| Tesseract, long beam, uniform | 0 / 0 | 0 | 0 / 0 | 0 |
| Tesseract, long beam, 10⁻⁵ | 0 / 0 | 0 | 0 / 0 | 14,336 |
| Guided Frontier, package default, uniform | 0 / 0 | 9,747 | 746,160 / 85,386 | 1,315,177 |
| Guided Frontier, Δ = (22, 40), uniform | 0 / 0 | 0 | 0 / 0 | 0 |
| Guided Frontier, Δ = (22, 40), 10⁻⁵ | 0 / 0 | 0 | 12,016 / 73,887 | – |

(–: run for Eq. (1) only.) BP+OSD also fails on pairs at d = 7 (64 to 1,568 per circuit with uniform priors), so its logical error rate is of order p² at both distances.

**All detectors (`XZall`, Eq. (1)).** With uniform priors, Tesseract (long beam) and Guided Frontier (Δ = (22, 40)) have no failing set at d = 5 and d = 7. At prior 10⁻⁵ all decoders have some: Tesseract with the default beam 2 / 0 pairs at d = 5 and 9,616 / 1,612 triples at d = 7, Guided Frontier 30 / 25 and 12,096 / 59,731, BP+OSD 201,536 / 56,759 and about 3.4·10⁷ / 7.8·10⁶. The normal use of guided-frontier for a CSS code, two sectors one after the other, fails on 13,941 / 4,130 pairs at d = 5.

### Why the remaining failures happen (`explain.py`, `prior_threshold.py`, `class_sum.py`)

- **Relay-BP finds too few solutions.** On the failing syndromes examined the search without pruning is right at every prior. At d = 5 (9 failing circuits examined) 300 solutions repair most and 1000 all of them; at d = 7, Eq. (1), 7 of 77 syndromes stay wrong with 1000.
- **Default Tesseract at d = 7: beam too narrow.** A beam of 10 or more repairs all failing syndromes of Eq. (1).
- **Tesseract with the long beam at prior 10⁻⁵: the prior, not the search.** It fails on 5 (`own`) and 7 (`XZ`) of the 34 circuits at d = 7, all with idle errors. On all 12 the search without pruning is wrong on exactly as many of the same syndromes, and at 10⁻⁶, 10⁻⁷ and uniform priors none is left.
- **(Guided) Frontier at prior 10⁻⁵, d = 7, Eq. (1) with idle errors: partly the window, partly its criterion.** Frontier returns the most likely *class* of errors, so many errors of four faults together can beat one error of three. `class_sum.py` adds up the probabilities of all errors with at most six fault classes, for the 6 (`own`) and 6 (`XZ`) syndromes that Δ = (22, 40) gets wrong. On 2 and 3 of them the wrong class has the larger total (1.15 to 1.46 times), and these are exactly the ones that Δ = (40, 80) still gets wrong. On the other 4 and 3 the right class has the larger total, and the wider window corrects them.
- **How small must p be?** At d = 5 with idle errors the most likely error stops being the one with the fewest faults, on the first of the 50 schedules, between p = 5.0·10⁻⁵ and 5.4·10⁻⁵ (`own`) and between 4.1·10⁻⁵ and 4.5·10⁻⁵ (`XZ`); for Eq. (1) at 1.2·10⁻⁴ and 7.1·10⁻⁵. Without idle errors this does not happen up to 10⁻². All failures of default Tesseract at d = 5 with priors 10⁻⁴ and 10⁻³ are of this kind.

### Logical error rates by sampling, Eq. (1), `own`

Failures relative to the minimum-weight decoder on the same shots, from the smallest to the largest p. Rates with intervals are in `results/tables.md`.

| decoder (prior = p unless stated) | d = 5, idle: 5·10⁻⁵, 10⁻⁴, 3·10⁻⁴, 10⁻³ | d = 5, no idle: 2·10⁻⁴, 5·10⁻⁴, 10⁻³, 3·10⁻³ | d = 7, idle: 3·10⁻⁴, 5·10⁻⁴, 10⁻³, 2·10⁻³ | d = 7, no idle: 10⁻³, 2·10⁻³, 4·10⁻³ |
|---|---|---|---|---|
| minimum weight: failures | 111, 363, 957, 2914 | 72, 184, 413, 882 | 113, 157, 207, 280 | 117, 167, 201 |
| BP+OSD | 4.21, 2.36, 1.46, 1.11 | 5.42, 2.39, 1.74, 1.31 | 1.85, 1.48, 1.31, 1.02 | 3.56, 2.13, 1.73 |
| Relay-BP, package default | 8.22, 4.15, 1.81, 1.16 | 6.15, 4.02, 1.89, 1.36 | 3.23, 2.32, 1.76, 1.14 | 3.46, 2.14, 1.63 |
| Relay-BP, 100 solutions | 1.01, 1.01, 1.01, 0.97 | 1.04, 1.14, 1.05, 1.06 | 1.47, 1.22, 1.12, 0.94 | 1.40, 1.25, 1.04 |
| Tesseract, package default | 1.00, 1.00, 1.00, 0.97 | 1.03, 1.11, 1.03, 1.04 | 1.04, 0.99, 1.01, 0.90 | 0.99, 1.07, 0.95 |
| Guided Frontier, Δ = (22, 40) | 1.01, 1.00, 0.98, 0.96 | 1.00, 1.00, 1.00, 0.99 | 1.03, 0.96, 0.97, 0.88 | 1.00, 0.99, 0.95 |
| Tesseract, long beam, uniform prior | 1.97, 1.84, 1.75, 1.58 | 1.85, 2.04, 1.72, 1.68 | 1.73, 1.71, 1.66, 1.40 | 1.54, 1.56, 1.51 |
| Guided Frontier, Δ = (22, 40), uniform prior | 1.59, 1.53, 1.53, 1.43 | 1.33, 1.54, 1.45, 1.39 | 1.60, 1.61, 1.58, 1.37 | 1.37, 1.35, 1.47 |

- The excess of BP+OSD and of default Relay-BP grows as p falls, as an extra term of order p² must.
- The default Tesseract at d = 7 fails on some sets of three faults and still agrees with the minimum-weight decoder here: 1,440 or 8,400 of 2.6·10¹⁰ sets are far too few to show up. Sampling alone could not have answered the question.
- Uniform priors cost a constant factor, because they ignore that some faults are more likely than others.
- With flags on both types of gadget, all detectors instead of one sector halve the logical error rate at d = 5 (Tesseract and Frontier: 0.47 to 0.58 of minimum weight on one sector for p ≤ 3·10⁻⁴ with idle errors) and lower it by 5 to 21 % at d = 7 with one round. BP+OSD gets worse at d = 5.


## Limits

- Only d = 5 (3 rounds) and d = 7 (1 round), and a sample of the valid schedules. Nothing here proves that a decoder realizes the distance at larger d or with more rounds. The settings that suffice grew from d = 5 to d = 7 (Tesseract needs a wider beam, Frontier a wider window), so larger codes may need larger ones still.
- "Scalable" is the claim of the papers for these decoders. The run time per syndrome was recorded, but its growth with d was not studied.
- Sampling covers Eq. (1) only.
- Uniform priors give the zeros but cost a factor of 1.3 to 2 in the logical error rate. A very small fixed p in the priors (10⁻⁶ or less) should keep the zeros and use the rates to break ties; it corrects all failures of the long beam seen at 10⁻⁵, but was not enumerated for all circuits.
- Frontier without guidance was run with uniform priors at d = 7 for Eq. (1) only.
- All circuits, and therefore all numbers here, rest on Stim and on third-party decoders; they are experiments, not certified results.
- `XZall` was run for Eq. (1) only, to stay within the agreed computing time. The minimum-weight decoder cannot use all detectors (more than 63), so there the sampled reference sees one sector.

## How to run

Python 3.11.15, stim 1.16.0, numpy 2.4.6, scipy 1.17.1, ldpc 2.4.1, `relay-bp` 0.3.0, `tesseract-decoder` 0.1.1.dev20260822020007, `guided-frontier` 1.1.2. The last one is not on PyPI: gitlab.inria.fr/leverrie/guided-frontier, tag v1.1.2, commit 9376bf4, licence AGPL-3.0. It is only imported; none of its code is in this repository.

```bash
uv pip install relay-bp==0.3.0 tesseract-decoder==0.1.1.dev20260822020007
uv pip install /path/to/guided-frontier          # needs a C++ compiler
cd experiments/decoders
python validate.py                               # under a minute on a laptop
python tune.py --procs 48 --out results/tune.jsonl
python enumerate_sets.py --d 5 --variant own --schedules eq1 --only "Tesseract;Guided Frontier" --procs 6 --out /tmp/x.jsonl   # small test
python prior_threshold.py --schedules all --procs 48
python explain.py --d 7 --variant own --noise standard --label V9-0 --decoder "Tesseract, long beam" --prior 1e-5 --procs 48
python class_sum.py --variant own                # half a minute on a laptop
python sample.py --d 5 --variant own --noise standard --procs 48 --out results/sample_d5_own_standard.jsonl   # --uniform: uniform priors
python summarize.py                              # results/tables.md, results/summary.json
```

The full set was run on the Duke cluster (CPU only, at most 144 cores, about 950 core-hours) with `hpc/decoders.sbatch` and `hpc/decoders_all.sh STAGE`; the stages and their exact arguments are in that script.

| file | content |
|---|---|
| `declib.py` | circuits, fault table, exact counting, one class per decoder |
| `settings.py`, `tune.py` | chosen settings; settings scan |
| `enumerate_sets.py` | exact enumeration for all circuits |
| `prior_threshold.py`, `explain.py`, `class_sum.py` | where the prior alone causes failures; why a given failure happens |
| `sample.py` | logical error rates by sampling |
| `results/tables.md` | **all tables**, generated |
| `results/*.jsonl` | raw results, one line per circuit, decoder and prior |
