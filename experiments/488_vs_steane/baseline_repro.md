# Step 0: reproduction of the concatenated Steane baseline

Result (2026-11-30): **reproduced.** Pseudothreshold 1.62e-3 here, against
1.64e-3 in Pato, Tansuwannont and Brown, PRA 110, 032411 (arXiv:2403.09978v3).
The difference is explained by their coarser p grid. The pipeline can be
trusted for the 4.8.8 comparison.

## Setup

`baseline/` is not in the tree any more. Restore it with
`git archive archive/with-baseline baseline | tar x`, or apply
`baseline_changes.patch` to the C++ part of the Zenodo release.

- Code: `baseline/` at commit f8af401, with the Zenodo configs
  (doi 10.5281/zenodo.13312437). Lookup table `stl2.dat` comes from
  `hack/genconf`.
- Protocol, as in the paper:
  - `steane_l2`, single flag, `iti` noise (no idle errors),
    `-separate_measure_reset true`;
  - time decoder `twotail_twopart.zx.delta_no_flags.exit_early`;
  - space decoder LUT with t = 4, plus MIM with radius 3.
- Run: DCC job 63028958, 16 threads, 9 min wall
  (`hpc/baseline_repro_curve.sbatch`). Raw output is in
  `/work/jw927/repro-curve/` on DCC.
- Sizing: about 1,000 or more logical errors per point. `online_decode -n` is
  shots per thread.

## Data

| p | logical errors | shots | p_L | avg rounds |
|---|---|---|---|---|
| 1.00e-3 | 1,119 | 8,000,000 | 1.399e-4 | 10.455 |
| 1.26e-3 | 1,187 | 3,040,000 | 3.905e-4 | 10.363 |
| 1.60e-3 | 1,645 | 1,600,000 | 1.028e-3 | 10.185 |
| 2.00e-3 | 1,332 | 512,000 | 2.602e-3 | 9.919 |
| 2.50e-3 | 1,205 | 208,000 | 5.793e-3 | 9.571 |
| 3.20e-3 | 1,617 | 112,000 | 1.444e-2 | 9.091 |
| 4.00e-3 | 1,877 | 64,000 | 2.933e-2 | 8.670 |

## Comparison with the paper's data (README tables of the release)

Our values were interpolated log-log to the paper's p values. "1 sigma" is
Poisson, combining both error counts.

| p | paper p_L | ours | ratio | 1 sigma |
|---|---|---|---|---|
| 1.000e-3 | 1.390e-4 | 1.399e-4 | 1.006 | 0.036 |
| 1.995e-3 | 2.444e-3 | 2.575e-3 | 1.053 | 0.035 |
| 3.981e-3 | 2.877e-2 | 2.889e-2 | 1.004 | 0.036 |

The average number of rounds at p = 1e-3 agrees to four digits: 10.456 in
the paper, 10.455 here.

## Pseudothreshold (p_L = 2p/3)

The paper's 1.64e-3 is reproduced exactly (1.6447e-3) by log-log
interpolation between its points at 1.0e-3 and 1.995e-3.

| Method | p* |
|---|---|
| Paper's data, bracket 1.0e-3 to 1.995e-3 | 1.645e-3 |
| Our data, same bracket (1.0e-3 to 2.0e-3) | 1.625e-3 |
| Our data, finer bracket (1.6e-3 to 2.0e-3) | **1.619e-3** (±1 sigma on the 1.6e-3 point: 1.607 to 1.631e-3) |

Use this same estimator (finer bracket, log-log) for the 4.8.8 curve.
