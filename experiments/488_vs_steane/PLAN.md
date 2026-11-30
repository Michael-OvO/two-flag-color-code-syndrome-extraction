# Plan: d = 9 4.8.8 code with two flags vs the concatenated Steane code

Status: scoping only (2026-11-30). Nothing has been built or run yet.

## Question

Pato, Tansuwannont and Brown (PRA 110, 032411; arXiv:2403.09978v3, Sec. VI)
leave open whether the [[49,1,9]] 4.8.8 color code could beat the [[49,1,9]]
concatenated Steane code once it gets enough flags. They suspect it would do
worse, because more flags mean more fault locations. Now that two-flag
schedules that preserve d = 9 are certified (C11, C12), we can answer the
question with their own protocol, decoders and noise model.

## Like-for-like conditions (from the parent paper)

| Item | Parent paper | This experiment |
|---|---|---|
| Noise | circuit level: depolarizing after 1- and 2-qubit gates (p/3, p/15), bit flip p after prep and before measurement, **no idle noise** | same |
| Boundaries | perfect initial state; ends with an ideal syndrome round and ideal recovery | same |
| Time decoder | ZX separated two-tailed adaptive (`twotail_twopart.zx.delta_no_flags.exit_early`); Z checks measured before X checks | same, with flag bits for the two-flag octagons |
| Space decoder | lookup table up to t = 4 faults plus MIM with radius 3 | same |
| Baseline numbers | pseudothreshold 1.64e-3 (concatenated Steane), 1.43e-3 (6.6.6 [[61,1,9]]) | reproduce the first, then compare |

Measuring Z checks before X checks is the separated sub-round case, so the
crossing condition holds and the paper's Theorem (repeated rounds) gives
circuit distance exactly 9 for every valid schedule.

## Fault-location count per round and per check type (parent paper's Table I convention)

| Code | Gates (CNOT + flag H) | Prep + measurement |
|---|---|---|
| Concatenated Steane [[49,1,9]] | 216 | 96 |
| 6.6.6 [[61,1,9]] | 276 | 120 |
| **4.8.8 [[49,1,9]], two flags on octagons** | **240** Z-type (180 CNOT + 60 flag H), **228** X-type (180 CNOT + 48 ancilla H) | **108** |

4.8.8 d = 9 has 18 squares and 6 octagons. Squares use the single-flag gadget
`d0 F d1 d2 F d3`; octagons use one ancilla and two flags. The concatenated
Steane code has one flag per check, so its two types tie at 216. Here there are
30 flags but only 24 ancillas, so the types differ. On average that is about 8 %
more locations than the concatenated Steane code, and fewer than the 6.6.6 code.
The parent paper's "more flags means many more locations" worry is therefore
small here. These counts were measured on the generated circuits (step 1), with
the counting convention calibrated on the baseline's own schema, which gives
216 / 96.

## What exists

- `baseline/`: Balint's pipeline. Schema JSON (ordered checks plus Stim
  circuits for noisy and ideal X and Z rounds) → `online_decode` (Stim as a
  C++ library, adaptive time decoder, LUT + MIM) → samples CSV. It builds on
  macOS.
- Single-flag only: `propagator_single_flag` in `src/lib/flags.h`
  (`lookup_tables` builds the LUT from it), `SingleFlagExtractor` and
  `SingleFlagSyndromeBitLayout`.
- Tag `archive/pre-cleanup` has a D5-only attempt:
  `two_flag_time_decoder.h` (76 lines), `two_flag_layouts.h` (hard-coded D5
  bit layouts) and `stim_analysis/monte_carlo/schema_generator.py`. Use these
  as a reference only. The same era produced the reversed-CNOT D9 Stim bug
  (C9).
- Missing: `conf/stl2_star_ordering.json` and `conf/tccd9-schema.json`
  (never committed, presumably in Zenodo 10.5281/zenodo.13312437). They are
  needed to reproduce the concatenated Steane baseline.
- Top level: certified schedules (`certify/results/d9_valid.txt.gz`), exact
  fault columns and toll tables (`twoflag/`), and the exact DEM distance
  (`twoflag_stim/dem_mindist.cpp`).

## Steps

0. **Reproduce the baseline first.** Get the two config files from Zenodo
   (a download, so ask first), run `hack/genconf` and `reproduce.py` at
   reduced shots, and match the concatenated Steane curve near 1e-3 to 4e-3.
   Gate: if the baseline doesn't reproduce, stop and fix that before anything
   else.
1. **Schema generator for D9 two-flag** (new code at the top level, leaving
   `baseline/` untouched). It takes a schedule (placement, π), writes noisy
   and ideal X and Z circuits in Z-then-X order, and writes the ordered check
   matrix. Gates:
   - DEM exact distance = 9 on valid schedules and < 9 on an invalid control,
     using `dem_mindist`.
   - Fault columns agree with `twoflag/columns.py`.
   - The location count matches the table above.
2. **LUT for multi-flag gadgets.** Generalise the propagator to take a flag
   placement for each check, or build the table from the circuit's fault
   columns. Gates:
   - Every combination of at most 4 faults decodes correctly. That is
     distance preservation at the decoder level.
   - Report the LUT size. Expect about 1.5x the 34.4M entries of the
     concatenated Steane code, about 0.7 GB.
3. **Time decoder bit layout** for 9 squares plus 3 octagons per type. Port
   the archived `TwoFlagTwoTailedSFATimeDecoder` with layouts generated from
   the schema, not hard-coded. Gate: unit tests with forced single faults.
4. **Choose schedules.** Which valid schedule is used changes only the
   5-fault coefficient. Rank the valid schedules (up to symmetry: 224 + 8
   orbits) by their number of weight-5 failing fault sets, which is cheap from
   the toll tables. Run the best, a median one, and one invalid control. The
   control should show a p^4 slope, while the valid ones show p^5.
5. **Pilot locally.** Measure shots per second, then run p = 1e-3 to 8e-3
   with about 1,000 logical errors per point. That is enough for the
   pseudothreshold, and the parent paper used 6e3 to 2e7 shots per point in
   this range.
6. **Low-p tail** (p ≤ 5e-4 needs up to about 5e10 shots): DCC only, and
   only after asking. Optional for the headline comparison.
7. **Secondary run** with idle noise added to both codes. The memory
   experiment found an idle penalty for valid schedules at d = 5, so report
   that honestly as a separate curve.

## Deliverables

- Pseudothreshold and pL(p) for 4.8.8 two-flag against the concatenated
  Steane code on one plot, with the parent paper's error-bar convention
  (likelihood ratio 10^3).
- A new claim in RESEARCH_LOG.md. Status: `supported` (Monte Carlo), with
  the verification gates above recorded as evidence.

## Risks

- The baseline config files may not be in Zenodo. If not, ask Balint.
- The flag bit layout in the adaptive time decoder is the most error-prone
  part (the archived D5 version hard-coded it).
- Whichever code comes out ahead, the result is a fair answer to their
  question. Run step 4's ranking first so the choice of schedule isn't
  questioned afterwards.
