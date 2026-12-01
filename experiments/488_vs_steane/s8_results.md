# S8: 4.8.8 d = 9 two-flag against the concatenated Steane code

> **Superseded in part by S10 (`s10_results.md`):** every 4.8.8 curve here used a time decoder that overcounted faults on two-flag gadgets (fixed in 7cb9ad6). Steane numbers stand.

Result (2026-11-30, Monte Carlo, not yet a RESEARCH_LOG claim): **at d = 9,
near threshold, the two codes perform about the same.** The best ranked
two-flag schedule has pseudothreshold 1.60e-3; concatenated Steane has
1.62e-3 (`baseline_repro.md`). The choice of valid schedule changes p_L at
p = 1e-3 by up to about 22%, but moves the pseudothreshold by at most 5%.

## Setup

Both codes use the same protocol: `iti` noise, no idle noise; time decoder
`twotail_twopart.zx.delta_no_flags.exit_early`; LUT space decoder with t = 4
plus MIM with radius 3. About 1,000 logical errors per point, so each p_L has
about 3.2% relative error (1 sigma), and a ratio of two points about 4.5%.

- 4.8.8 circuits: `schema488.py` (S6), decoder support in `baseline/` (S7).
- Jobs: DCC 63035243 to 63035246 (`hpc/s8_curve.sbatch`, 4 threads each,
  30 min to 1h18 wall). Raw output is in `/work/jw927/s8/curve/` on DCC.
- The w* = 8 control has no conflict-free t = 4 table, so it is decoded with a
  t = 3 table plus MIM (`online_decode --lut_t 3`).

## Schedule choice (fixed before any curve was run)

Ranking by the one-round 5-fault failure fraction (`lut488 --sample5`, 1e7
random 5-fault sets each) over a seeded uniform sample of 200 of the 14,592
valid schedules (`rank_schedules.py make --n 200 --seed 2026`; job 63032518;
`results/s8_ranking.json`). Range 0.341% to 0.579%, median 0.420%.

| Role | Schedule | 5-fault failure fraction |
|---|---|---|
| best | `1DDD2DD1DDD2 25043167` | 0.341% |
| median | `D1DDD2DD1DD2 13405267` | 0.421% |
| worst | `D1DD12DDDD2D 67145023` | 0.579% |
| invalid control (w* = 8) | `D1D2DDDD1DD2 47312506` | n/a |

## Data (p_L)

| p | Steane | best | median | worst | w* = 8 control |
|---|---|---|---|---|---|
| 1.00e-3 | 1.399e-4 | 1.415e-4 | 1.575e-4 | 1.731e-4 | 1.815e-4 |
| 1.26e-3 | 3.905e-4 | 4.181e-4 | 4.046e-4 | 4.584e-4 | 4.938e-4 |
| 1.60e-3 | 1.028e-3 | 1.062e-3 | 1.028e-3 | 1.199e-3 | 1.349e-3 |
| 2.00e-3 | 2.602e-3 | 2.374e-3 | 2.511e-3 | 2.989e-3 | 2.955e-3 |
| 2.50e-3 | 5.793e-3 | 5.717e-3 | 5.571e-3 | 6.399e-3 | 6.709e-3 |
| 3.20e-3 | 1.444e-2 | 1.371e-2 | 1.340e-2 | 1.429e-2 | 1.413e-2 |
| 4.00e-3 | 2.933e-2 | 2.569e-2 | 2.912e-2 | 2.989e-2 | 2.740e-2 |

## Summary

Pseudothreshold by log-log interpolation against p_L = 2p/3, in the bracket
that contains the crossing (as in `baseline_repro.md`).

| | p* | p_L(1e-3) / Steane | log-log slope, 1e-3 to 1.26e-3 |
|---|---|---|---|
| Steane | 1.619e-3 | 1.00 | 4.4 |
| best | 1.603e-3 | 1.01 | 4.7 |
| median | 1.620e-3 | 1.13 | 4.1 |
| worst | 1.539e-3 | 1.24 | 4.2 |
| w* = 8 control | 1.487e-3 | 1.30 | 4.3 |

## What this does and does not show

- Near threshold the two codes are statistically tied. The best schedule
  matches Steane at p = 1e-3 (ratio 1.01 ± 0.05) and is 1–12% lower at
  p >= 2e-3, at most about 2.7 sigma per point.
- At p = 1e-3 the ranking proxy predicts the order of the valid schedules
  (best < median < worst), and the control is worst. The pseudothreshold
  hardly separates them.
- This p range cannot tell a p^4 slope from a p^5 slope: each slope here has
  about ±0.2 statistical error, and higher-order terms still contribute at
  1e-3. Seeing the control's lower order (and any real advantage of a valid
  schedule) needs the low-p tail, S9.
- One round of the effective model is used only for ranking. The curves
  themselves are full circuit-level simulations through the adaptive protocol.
- Idle noise is off for both codes, as in the parent paper. The d = 5 memory
  experiment found an idle penalty for valid schedules, so S9's idle-noise
  curve may change the comparison.
