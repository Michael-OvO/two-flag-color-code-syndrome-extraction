# S9: low-p tail and idle noise, 4.8.8 d = 9 two-flag against concatenated Steane

> **Superseded in part by S10 (`s10_results.md`):** every 4.8.8 curve here used a time decoder that overcounted faults on two-flag gadgets (fixed in 7cb9ad6). Steane numbers stand.

Result (2026-12-01, Monte Carlo, not yet a RESEARCH_LOG claim): **below
threshold the concatenated Steane code pulls ahead.** At p = 5e-4 (no idle
noise), Steane has p_L = 5.6e-6 and the best two-flag schedule 7.4e-6, a
ratio of 1.33 ± 0.08. The two-flag curve still falls like about p^4 there;
Steane falls like about p^5. With idle noise (wi100) both pseudothresholds
drop to about 6.5e-4 and stay tied (6.41e-4 vs 6.58e-4). Below that, 4.8.8
is again worse: 1.4× at p = 3.2e-4.

## Setup

Same protocol as S8 (`s8_results.md`): time decoder
`twotail_twopart.zx.delta_no_flags.exit_early`, LUT t = 4 plus MIM radius 3
(t = 3 for the w* = 8 control). Schedules: best `1DDD2DD1DDD2 25043167`,
control `D1D2DDDD1DD2 47312506`.

- Tail, iti noise (no idle): DCC array 63044426, 17 chunks of 4 threads ×
  5e6 shots (`hpc/s9_tail.sbatch`); online_decode seeds each chunk from
  random_device. Raw: `results/s9_raw.log`.
- Idle: `schema488.py --noise wiN` copies the baseline's serial idle model
  (`concatenated_steane` Noise.WI): every operation gets its own moment, and
  every idle system qubit gets DEPOLARIZE1(p/N) in that moment. Jobs 63044730
  (4.8.8) and 63044731 (Steane), `hpc/s9_idle_curve.sbatch`, stopping at
  1,000 errors or 2e7 shots.

## Low-p tail (no idle noise)

The p = 1e-3 points are from S8 and `baseline_repro.md`.

| p | Steane | best | w* = 8 control |
|---|---|---|---|
| 5e-4 | 5.58e-6 (446 / 8e7) | 7.43e-6 (594 / 8e7) | 8.15e-6 (489 / 6e7) |
| 7e-4 | 2.88e-5 (1150 / 4e7) | 2.86e-5 (1145 / 4e7) | 3.60e-5 (1440 / 4e7) |
| 1e-3 | 1.40e-4 | 1.42e-4 | 1.82e-4 |

| | ratio to Steane, 7e-4 | ratio to Steane, 5e-4 | slope 7e-4 to 1e-3 | slope 5e-4 to 7e-4 |
|---|---|---|---|---|
| Steane | 1 | 1 | 4.4 | 4.88 ± 0.17 |
| best | 1.00 ± 0.04 | 1.33 ± 0.08 | 4.5 | 4.01 ± 0.15 |
| w* = 8 control | 1.25 ± 0.05 | 1.46 ± 0.10 | 4.5 | 4.41 ± 0.16 |

## Idle noise (wi100, idle error p/100 per serial moment)

| p | Steane | 4.8.8 best | ratio |
|---|---|---|---|
| 2.0e-4 | 1.50e-6 (30 err) | 3.05e-6 (61 err) | 2.0 ± 0.5 |
| 3.2e-4 | 1.65e-5 | 2.31e-5 | 1.40 ± 0.10 |
| 5.0e-4 | 1.36e-4 | 1.49e-4 | 1.10 ± 0.05 |
| 7.0e-4 | 5.71e-4 | 6.19e-4 | 1.08 ± 0.05 |
| 1.0e-3 | 2.36e-3 | 2.71e-3 | 1.15 ± 0.05 |
| 1.26e-3 | 5.90e-3 | 6.01e-3 | 1.02 ± 0.05 |
| 1.6e-3 | 1.38e-2 | 1.32e-2 | 0.96 ± 0.04 |

Pseudothreshold (log-log against 2p/3): Steane 6.58e-4, 4.8.8 best
6.41e-4.

Smoke runs (`results/s9_idle_smoke.log`) for the stronger idle models:
- `sd` (idle error = p): both codes have p_L ≈ 0.4 to 0.5 already at
  p = 1e-4, so there is no curve.
- `wi10` (idle error = p/10): both are above pseudothreshold at p = 1e-4
  (4.8.8 3.4e-4, Steane 3.0e-4).

The baseline's circuits are fully serial (one operation per moment), so
idle noise piles up over about 100 idle qubits per moment. This is a property
of the parent paper's idle model, not of either code.

## What this does and does not show

- Near threshold the two codes are tied with and without idle noise (S8 and
  above). Below threshold, Steane is better by a factor that grows as p falls:
  1.33 at 5e-4 without idle noise, 1.4 at 3.2e-4 with wi100.
- The best valid schedule's local slope at 5e-4 to 7e-4 is 4.0 ± 0.15. That
  is not the p^5 a circuit distance of 9 allows. Steane's is 4.9 ± 0.2. The
  w* = 8 control is not shallower than the valid schedule (4.4 ± 0.2), and at
  5e-4 it is only 1.10 ± 0.07× the best schedule. In this protocol, the
  distance of the extraction circuit (w* = 9 vs 8) is not what limits the
  tail at these p.
- A likely cause is weight-4 failures somewhere other than one extraction
  round: the multi-round adaptive protocol and its time decoder. S7's gate
  only covered one round of the effective model. Another possibility is that
  5-fault terms, which are much more numerous for 4.8.8, still dominate at
  5e-4. These data cannot tell the two apart. A direct test would inject every
  combination of at most 4 faults through the full protocol (or a sample of
  them, weighted by location count), as the parent paper does for Steane.
- So these results support "tie near threshold, Steane better in the tail
  under this protocol". They do not show that 4.8.8 two-flag extraction is
  inherently worse at low p, and they say nothing about the two-flag circuit
  distance results, which are certified separately.
- The 2e-4 idle point has only 30 and 61 errors. Read it as a direction only.
