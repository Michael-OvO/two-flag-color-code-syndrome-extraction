# S10: fault-counting check and fixed-decoder rerun

Result (2026-12-01, Monte Carlo, not yet a RESEARCH_LOG claim): **the S8/S9
4.8.8 decoder overcounted faults. With the fix, 4.8.8 d = 9 two-flag and
concatenated Steane are tied near threshold and within noise in the tail.**
The best schedule's pseudothreshold is 1.619e-3 (Steane 1.619e-3). At
p = 5e-4, p_L is 6.05e-6 against Steane's 5.58e-6 (ratio 1.09 ± 0.07). S9
reported 1.33 ± 0.08 there; that gap came mostly from the bug.

## The bug

The baseline's time decoder (`TwoTailedSFATimeDecoder`, used through
`twotail_twopart.zx.delta_no_flags.exit_early`) decides when a syndrome is
trustworthy from a lower bound on the number of faults seen so far. It
counts every raised flag bit as one fault. That is right for the parent
paper's single-flag gadgets. In a two-flag octagon gadget, though, one fault
can raise both flags. The S7 integration (`two_flag_488.h`) packed the second
flag into a padded (PAD, flag2) pair, so the decoder counted that fault twice.
An overcount makes the decoder believe it has seen more faults than it has,
so it can accept a syndrome sequence too early.

How it was found: the baseline's fault-counting mode (`online_decode -v`,
which counts every non-identity fault drawn in a shot) checks the decoder's
bound against the true count. On the best schedule at p = 3.2e-3, it stopped
within seconds with "true fault count: 2, estimated lower bound: 3"
(`results/s10_smoke.log`, DCC job 63072986).

Fix (commit 7cb9ad6): with a two-flag schema, the decoder counts gadgets with
a raised flag, not flag bits (`TwoTailedSFATimeDecoder::flag_pair_group`, from
`TwoFlagSchemaInfo::flag_pair_groups`). It is still a valid lower bound: a
fault raises flags only in its own gadget, and two flag measurement errors in
one gadget are counted as one, which errs on the safe side.
`online_decode --no_flag_groups` restores the old rule. Steane is unaffected.

## Fault-counting smoke, p = 3.2e-3, 15 min × 4 threads

| | shots | logical errors with <= 4 faults | failure fraction at 5 faults |
|---|---|---|---|
| Steane (job 63072987) | about 615,000 | 0 | 0 to 0.011% |
| 4.8.8 best, fixed (job 63073408) | about 470,000 | 0 | 0.014% |
| 4.8.8 best, old decoder (job 63072986) | stopped on the overcount check | n/a | n/a |

This is sampling, not exhaustive enumeration: there are on the order of
10^18 sets of 4 faults.

## Rerun with the fixed decoder

Same protocol, grids and shot counts as S8/S9. Jobs: best 63074151 (curve)
and 63074152 (tail, 6 chunks); w* = 8 control 63081098 (curve) and 63081099
(tail, 5 chunks). Raw output: `results/s10_raw.log`.

| p | Steane | best, fixed | best, old (S8/S9) | control, fixed | control, old |
|---|---|---|---|---|---|
| 5.0e-4 | 5.58e-6 | 6.05e-6 (484 / 8e7) | 7.43e-6 | 7.05e-6 (423 / 6e7) | 8.15e-6 |
| 7.0e-4 | 2.88e-5 | 2.83e-5 (1131 / 4e7) | 2.86e-5 | 3.38e-5 (1350 / 4e7) | 3.60e-5 |
| 1.00e-3 | 1.399e-4 | 1.425e-4 | 1.415e-4 | 1.780e-4 | 1.815e-4 |
| 1.26e-3 | 3.905e-4 | 3.866e-4 | 4.181e-4 | 4.805e-4 | 4.938e-4 |
| 1.60e-3 | 1.028e-3 | 1.029e-3 | 1.062e-3 | 1.330e-3 | 1.349e-3 |
| 2.00e-3 | 2.602e-3 | 2.561e-3 | 2.374e-3 | 3.261e-3 | 2.955e-3 |
| 2.50e-3 | 5.793e-3 | 5.529e-3 | 5.717e-3 | 7.099e-3 | 6.709e-3 |
| 3.20e-3 | 1.444e-2 | 1.276e-2 | 1.371e-2 | 1.624e-2 | 1.413e-2 |
| 4.00e-3 | 2.933e-2 | 2.574e-2 | 2.569e-2 | 3.169e-2 | 2.740e-2 |

| | p* | ratio to Steane, 5e-4 | slope 5e-4 to 7e-4 | slope 7e-4 to 1e-3 |
|---|---|---|---|---|
| Steane | 1.619e-3 | 1 | 4.88 ± 0.17 | 4.4 |
| best, fixed | 1.619e-3 | 1.09 ± 0.07 | 4.58 ± 0.16 | 4.5 |
| best, old | 1.603e-3 | 1.33 ± 0.08 | 4.01 ± 0.15 | 4.5 |
| control, fixed | 1.495e-3 | 1.26 ± 0.08 | 4.65 ± 0.17 | 4.7 |
| control, old | 1.487e-3 | 1.46 ± 0.10 | 4.41 ± 0.16 | 4.5 |

## What this does and does not show

- Near threshold nothing changes: the best schedule and Steane have the same
  pseudothreshold, and per-point ratios are 0.88 to 1.02.
- In the tail, the fix lowers the best schedule's p_L at 5e-4 by 19% and
  raises its local slope from 4.0 to 4.6. The gap to Steane at 5e-4 drops
  from 4 sigma to 1.3 sigma. "Steane better below threshold" is no longer
  supported at p >= 5e-4. Steane's local slope is still slightly steeper
  (4.9 vs 4.6, 1.3 sigma), so a small Steane advantage at lower p is not ruled
  out.
- The w* = 8 control is about 1.2× worse than the best valid schedule at
  every p from 5e-4 to 1e-3, and its pseudothreshold is 8% lower. Its local
  slope is not shallower (4.65 vs 4.58). Its few weight-4 failure sets are
  rare enough that they don't dominate at p >= 5e-4. These p values therefore
  cannot show the p^4 vs p^5 difference directly. The distance gap shows up
  only as a constant factor.
- The idle-noise curve (wi100) was rerun with the fixed decoder as S11; see
  "S11: idle noise" below. Unlike the no-idle tail, the gap did not close.
- These are Monte Carlo results. The fault-counting smoke supports, but does
  not prove, that the fixed protocol corrects every set of at most 4 faults.

## S11: idle noise (wi100) with the fixed decoder

DCC job 63090194 (`hpc/s9_idle_curve.sbatch`, 2026-12-01/02, 6.5 h on 4 CPUs),
best schedule `1DDD2DD1DDD2 25043167`, same idle model and stopping rule as S9
(1,000 errors or 2e7 shots). Raw log: `results/s11_idle_raw.log`. Steane was
not rerun (its decoder path is unchanged); Steane numbers are S9 job 63044731.

| p | Steane (S9) | 4.8.8 best, fixed | 4.8.8 best, old (S9) | ratio fixed/Steane |
|---|---|---|---|---|
| 2.0e-4 | 1.50e-6 (30 err) | 2.60e-6 (52 err) | 3.05e-6 (61 err) | 1.73 ± 0.40 |
| 3.2e-4 | 1.65e-5 (330) | 2.23e-5 (445) | 2.31e-5 (462) | 1.35 ± 0.10 |
| 5.0e-4 | 1.36e-4 | 1.52e-4 | 1.49e-4 | 1.12 ± 0.05 |
| 7.0e-4 | 5.71e-4 | 6.16e-4 | 6.19e-4 | 1.08 ± 0.05 |
| 1.0e-3 | 2.36e-3 | 2.56e-3 | 2.71e-3 | 1.09 ± 0.05 |
| 1.26e-3 | 5.90e-3 | 6.00e-3 | 6.01e-3 | 1.02 ± 0.05 |
| 1.6e-3 | 1.38e-2 | 1.45e-2 | 1.32e-2 | 1.05 ± 0.05 |

Pseudothreshold (log-log against 2p/3): Steane 6.58e-4, 4.8.8 best 6.41e-4
(old decoder 6.42e-4). Slope 2e-4 to 3.2e-4: Steane 5.1 ± 0.4, 4.8.8 4.6 ± 0.3.

Reading: with idle noise the decoder fix changes almost nothing (new/old 0.85
to 1.10, within statistics). The pseudothresholds stay tied, but below
threshold the concatenated Steane code is ahead: 1.35 ± 0.10 at 3.2e-4
(about 3.5 sigma) and 1.7 ± 0.4 at 2e-4. This matches Sec. sec:memory, where
idle errors penalize valid schedules. Corroboration only; not cited in the
paper unless the owner decides to add it.
