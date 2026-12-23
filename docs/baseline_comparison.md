# Comparison with the baselines

How do the exact checkers of this repository compare, in results and in
speed, with (a) Balint Pato's original code in `baseline/` and (b) the
owner's earlier two-flag checker, which was removed from the tree and is kept
at the git tag `archive/pre-cleanup`?

Measured on 2026-11-29 at d = 5 and d = 7 (d = 9 was left out by the owner's
scope decision), then re-checked against certcheck 2.0 on commit `18a6cfb` on
2026-11-30 (section 6).

Paths under `baseline/` below refer to the tag `archive/with-baseline`; restore the
directory with `git archive archive/with-baseline baseline | tar x`.

**Status of this document.** The comparison was run from scratch space. Its
scripts, sample lists and raw outputs are **not in the repository**, and
nothing in `baseline/` or in the tag was modified. The numbers below are
therefore a record of a measurement, not something a test re-checks. Section
8 lists how to rebuild both baselines from the repository so that the
measurement can be repeated.

**Summary.**

All of the following is about samples inside the legacy714 space, at d = 5
and d = 7. "This repository's checkers" are, in the measurement of
2026-11-29, the plain search of a certcheck 1.1 binary and two prototypes of
the block method (section 1); section 6 repeats the result comparison with
certcheck 2.0.

- Verdicts ("preserves d" or not), with the number of schedules compared for
  each program:
  - the earlier two-flag checker against this repository's checkers: 4,500
    schedules at d = 5 and 2,200 at d = 7, 0 mismatches;
  - Pato's `spark_logical`, run on the earlier checker's matrices, against
    this repository's checkers: 500 schedules at d = 5 and 200 at d = 7,
    0 mismatches.

  Agreement is an observation on these samples, not a statement about the
  whole space (section 7).
- Pato's unmodified D5 program reproduces the output quoted in his README.
  On the 7 flag windows that his `flags.h` can express, 21,000 single-flag
  gadgets all fail d = 5, in agreement with this repository's single-flag
  formula (claim C15).
- Two differences in **reported minimum weights**. On the schedules and
  gadgets compared, neither changed a verdict. The earlier searches return
  the first bad set they find, not the smallest; this cannot change a
  verdict, because they stop early only at a bad set within their limit.
  `spark_logical` misses some bad sets of weight 2 and reports 3; this would
  change a verdict wherever the value it returns reached d, and in every case
  compared it stayed below d.
- Time per D7-valid schedule, single thread: `spark_logical` 1.14 s, earlier
  checker 13.3 ms, plain search (certcheck 1.1) 1.45 ms, block method
  (prototype `algcheck`) 0.070 ms.

## 1. What was compared

| label | program | source | modified? |
|---|---|---|---|
| **Pato, D5 logicals** | `find_488_d5_logicals` | `baseline/src/experiments/find_488_d5_logicals.cpp` | no |
| **Pato, single flag** | a 30-line `main` around `effective_parity_single_flag<8,17,52>` and `spark_logical<17,77>` | `baseline/src/lib/flags.h`, `baseline/src/lib/linalg.h` | headers unmodified; the `main` is new (section 8) |
| **Pato, `spark_logical` on two-flag matrices** | `spark_logical` applied to the effective parity matrices H_eff dumped from the earlier checker | `baseline/src/lib/linalg.h` | header unmodified |
| **earlier checker** | `fingerprint_config_check` | `src/experiments/fingerprint_config_check.cpp` at tag `archive/pre-cleanup` | no |
| **earlier checker, per schedule** | a driver that `#include`s the unmodified file (its `main` renamed by a macro) and calls its functions one schedule at a time | same | file unmodified |
| **plain search** | a certcheck 1.1 binary (certcheck 1.0 plus the `--max-weight` option; meet-in-the-middle only) | `certify/certcheck.cpp` as of commit `7b9b4ef` | reference binary of the design work |
| **block method** | prototype `algcheck` of the design that certcheck 2.0 adopted; a second prototype `blockcheck` of a sibling design | scratch space | prototypes |

The earlier checker has three verifiers, and all three were exercised:

- the **bit path**, a packed-bit meet-in-the-middle (its default production
  path);
- the **classic path**: the two-flag effective parity matrix H_eff of the
  earlier `flags.h` followed by `compute_code_distance`, the owner's rewrite
  of `spark_logical`;
- an optional **fingerprint** breadth-first search.

The prototypes are not the program in the repository. Section 6 repeats the
result comparison with the two methods of certcheck 2.0 itself.

## 2. Samples

All samples lie inside the legacy714 space (714 × 8! schedules), because the
earlier checker cannot express the other 240 placements. They were drawn with
fixed seeds from `certify/results/d{5,7}_valid.txt.gz` and from uniformly
random schedules, and each schedule was written twice: as a legacy714 config
index for the earlier checker and as a canonical `<placement> <pi>` line for
certcheck. The certified lists restricted to the 714 placements have 679,680
(d = 5) and 16,128 (d = 7) schedules, equal to the earlier counts (claims C4,
C5, C25).

| list | content |
|---|---|
| d5 sample (500) | 200 from the D5-valid list + 300 uniformly random (7 of the random ones are valid) |
| d7 sample (200) | 80 from the D7-valid list + 40 valid at d = 5 but not at d = 7 + 80 uniformly random |
| d5 timing lists (2,000 + 2,000) | valid, random; also compared for verdicts |
| d7 timing lists (1,000 + 1,000) | valid, random; also compared for verdicts |

## 3. Results: two-flag schedules

"minW" is the minimum bad-set weight: the smallest W in 1..d for which a
checker of this repository reports `BAD` with `--max-weight W`. A schedule is
valid at d exactly when minW ≥ d.

**The checkers of this repository among themselves.** minW from the plain
search and from both block-method prototypes is identical on all 500 (d = 5)
and 200 (d = 7) schedules. Histograms: d = 5: {2: 10, 3: 118, 4: 165,
5: 207}; d = 7: {3: 1, 4: 8, 5: 68, 6: 43, 7: 80}.

**Verdicts.**

| compared with the verdict of this repository's checkers | d = 5: n | mismatches | d = 7: n | mismatches |
|---|---:|---:|---:|---:|
| earlier checker, unmodified binary (its valid-list output) | 500 | 0 | 200 | 0 |
| earlier checker, bit path | 500 | 0 | 200 | 0 |
| earlier checker, classic path (search limit d + 1) | 500 | 0 | 200 | 0 |
| earlier checker, classic path (search limit d − 1) | 500 | 0 | 200 | 0 |
| earlier checker, fingerprint search | 500 | 0 | not run (section 7) | – |
| Pato's `spark_logical` on the earlier checker's H_eff | 500 | 0 | 200 | 0 |
| earlier bit path against each of the three checkers, timing lists, W = d − 1 | 4,000 | 0 | 2,000 | 0 |
| membership in the certified list against the verdict | 200 | 0 | 120 | 0 |

In total 4,500 distinct schedules at d = 5 and 2,200 at d = 7, with no
verdict disagreement between the earlier checker and this repository's
checkers. Pato's `spark_logical` was run on the d5 and d7 samples only (500
and 200 schedules).

**Reported values.** Where a baseline program reports a distance or a
minimum weight, it was compared with minW:

| baseline value | d = 5: reported / equal / larger / smaller | d = 7: reported / equal / larger / smaller |
|---|---|---|
| earlier bit path (reports only below d) | 293 / 251 / 42 (4 for 3) / 0 | 120 / 95 / 25 (6 for 5) / 0 |
| earlier classic path, limit d + 1 | 500 / 495 / 5 (4 for 3) / 0 | 200 / 199 / 1 (4 for 3) / 0 |
| earlier fingerprint search | 500 / 372 / 128 (4 for 3: 118; 4 for 2: 10) / 0 | – |
| Pato's `spark_logical` on H_eff | 500 / 490 / 10 (3 for 2) / 0 | 200 / 200 / 0 / 0 |

No baseline value is below minW on these samples, and none of the
differences crosses the threshold d. They have two causes.

1. **First-found early exit** (earlier bit path, earlier
   `compute_code_distance`, fingerprint search). These return the weight of
   the first bad set found within the limit, not the minimum.
   `compute_bit_distance` returns at the first cache hit, and
   `compute_code_distance` returns as soon as its best value is within the
   limit; at level t, a match of t + t faults can be met before a match of
   (t − 1) + t. Hence values exactly 1 above minW (4 for 3, 6 for 5). The
   fingerprint value is the weight of the first state found below d, also an
   upper bound. Evidence that this is the cause: `spark_logical`, which scans
   a whole level and keeps the minimum, equals minW on all 200 schedules at
   d = 7 and on 490 of 500 at d = 5.
2. **De-duplication in `spark_logical`** (the "distance-2" issue that the
   owner fixed in the earlier code in commit `e040787`). The function keeps
   one column per signature. It drops a second column that has the same
   syndrome-and-flag signature but the opposite logical bit, so a bad set of
   weight 2 made of two such columns is missed and 3 is returned. The 10
   cases at d = 5 are exactly the schedules with minW = 2, and the earlier
   `compute_code_distance`, which contains the fix, returns 2 on all 10.
   Unlike cause 1, this can change a verdict in principle: a schedule whose
   only bad sets below d are missed this way would be reported as preserving
   d. It did not happen on any schedule or gadget compared here, because
   every value `spark_logical` reported stayed below d where minW was.

**Fault model.** Read from the code of `fingerprint_config_check.cpp`, the
earlier checker's columns are: one X error per data qubit; one flip per flag
measurement (9 flags at D5, 18 at D7); and, for every gadget, the suffix sums
of its CNOT event list (an X on the syndrome ancilla before event p). The
weight-4 gadget is `d0 F d1 d2 F d3` in listed support order, and the
supports and their order are those of `twoflag/codes.py`. The logical bit is
the parity of the residual after a pseudo-inverse recovery, which for a
zero-syndrome error is the odd-parity criterion. This is the column set and
the criterion in the header of `certify/certcheck.cpp`. The only difference
between the two code bases is coverage: 714 of 954 placements (claim C8).

## 4. Results: Pato's single-flag baseline at D5

- `find_488_d5_logicals`, unmodified, prints the 8 × 17 parity-check matrix,
  10 weight-5 logicals that overlap the octagon in 4 qubits and 25 that
  overlap it in 2. The first lines match the output quoted at the end of
  `baseline/README.md`. His check supports are the same sets as D5 in
  `twoflag/codes.py`.
- Single-flag effective distance with his unmodified
  `effective_parity_single_flag` and `spark_logical`. `flags.h` can place the
  octagon's flag window only in 7 of the 36 possible ways: (s, 7) for
  s = 1..6, and (7, 8). (The window is set through the arguments named
  `HACK_g8_*`; the second assignment in `propagator_single_flag` overwrites
  `flag_start_after`, so `g8_start` has no effect.) For each window, 3,000
  CNOT orders were run (the identity and 2,999 random ones): 21,000 gadgets.
- The expected values come from the single-flag formula of this repository
  (claim C15): `single_flag_events` and `_single_flag_tolls` (which calls
  `kappa_table`) in `twoflag/analysis/literature.py`, and `danger_profile` in
  `twoflag/analysis/common.py`, combined as in `pato_no_go`. At the time of
  the measurement the toll function was called `toll_table_with_split`; it
  was renamed in the analysis refactor (commit `546e820`). certcheck handles only two-flag
  gadgets, so it has no part in this comparison.

| | n | result |
|---|---:|---|
| verdict "does not preserve d = 5": Pato's code against this repository | 21,000 | 21,000 agree; all fail, so the no-go is reproduced on these windows |
| `spark_logical` value against this repository's minimum weight | 21,000 | 19,313 equal; 1,687 differ (Pato 3, repository 2) |
| earlier `compute_code_distance` on the same H_eff against this repository | 21,000 | 20,176 equal; 824 differ (4 for 3, first-found early exit); all 1,687 weight-2 cases give 2 |

The 1,687 differences are cause 2 of section 3 again. They occur only for
the windows (4, 7), (5, 7), (6, 7) and (7, 8), and they vanish when the fixed
function is run on the identical matrix.

Not covered: the other 29 windows, which his code cannot express without
modification, and all 8! orders per window.

## 5. Timing

Single thread, seconds per schedule, on a shared 18-core arm64 laptop with
load average 9 to 14 during the runs, so figures carry noise of a few tens of
per cent. "Valid" means schedules valid at d (the worst case: no early
exit); "random" means uniformly random schedules, almost all invalid. For
the checkers of this repository the figure is the wall time of one process
over the list divided by the list length (process start and table set-up
included; median of 3 runs; bound d − 1). For the earlier checker it is the
in-process time per schedule.

| program | d = 5 valid | d = 5 random | d = 7 valid | d = 7 random |
|---|---:|---:|---:|---:|
| earlier checker, unmodified binary, bit path | 3.6e-5 | 1.3e-5 | 1.33e-2 | 2.2e-4 |
| earlier checker, bit path through the driver | 2.8e-5 | 7.9e-6 | 1.69e-2 | 2.2e-4 |
| earlier checker, classic path (limit d + 1) | 6.1e-5 | 4.1e-5 | 2.30e-2 | 1.48e-3 |
| Pato's `spark_logical` on H_eff (search only; the d5 and d7 samples) | 9.8e-4 | 7.6e-5 | 1.14 | 1.6e-2 |
| earlier checker, fingerprint search | 8.1e-3 (mixed 500) | | > 60 s and > 4 GB, stopped | |
| plain search (certcheck 1.1) | 1.35e-5 | 3.3e-5 | 1.45e-3 | 4.5e-3 |
| block method (prototype `algcheck`) | 2.0e-5 | 2.0e-5 | 7.0e-5 | 7.3e-5 |
| block method (prototype `blockcheck`) | 3.7e-5 | 3.8e-5 | 1.13e-4 | 1.11e-4 |

Ratios on valid schedules, time of the row divided by the time of the block
method (`algcheck`; `blockcheck` in brackets):

| | d = 5 | d = 7 |
|---|---:|---:|
| earlier checker, bit path | 1.8 (1.0) | 190 (118) |
| earlier checker, classic path | 3.0 (1.7) | 330 (200) |
| Pato's `spark_logical` on H_eff | 49 (27) | 16,000 (10,000) |
| plain search | 0.7 (0.4) | 21 (13) |

At d = 5 all programs are within a small factor of each other, and the
per-schedule figures of this repository's checkers are dominated by their
fixed start-up cost on lists of 2,000. The plain search is the fastest
program there. The d = 7 figure of the unmodified earlier binary corresponds
to 13.3 s for 1,000 valid schedules; the same list through the driver gave
16.9 ms per schedule, which shows the noise level.

## 6. Re-check with certcheck 2.0

The tables above were measured with prototypes. On 2026-11-30 the same
sample lists were run through `certify/build/certcheck` built from commit
`18a6cfb`, with `--method block` and with `--method mitm`, and compared with
the stored outputs of the baseline programs:

- minW from both methods, for every bound 1..d: identical to each other and
  to the three programs of section 3 on all 500 + 200 schedules (same
  histograms);
- verdicts at W = d − 1 on the four timing lists (2,000 + 2,000 at d = 5,
  1,000 + 1,000 at d = 7): 0 mismatches with the earlier bit path, by either
  method;
- verdicts against `spark_logical` on the d5 and d7 samples: 0 mismatches;
  the 10 schedules where `spark_logical` reports 3 for 2 are the same 10.

Time per valid schedule as printed by certcheck 2.0 itself (`time_s`, one
thread, three runs each, load average about 10): block method 0.06 ms at
d = 7 and 0.017 ms at d = 5; plain search 0.82 ms at d = 7 and 0.009 ms at
d = 5. These exclude process start, so they are not directly comparable with
the table of section 5, but they give the same picture: about 13 times faster
than the plain search at d = 7, about half as fast at d = 5.

## 7. Caveats

- The agreement is on samples, not exhaustive: 6,700 two-flag schedules for
  the earlier checker and this repository's checkers, 700 of them for
  `spark_logical`, and 21,000 single-flag gadgets.
  The exhaustive statement is separate: the earlier counts 679,680 and 16,128
  equal the certified lists restricted to the 714 placements (claim C25).
- d = 9 was not compared.
- The fingerprint search of the earlier checker was not compared at d = 7:
  on one D7-valid schedule it had not finished after 60 s and had reached
  4 GB.
- Pato's single-flag code was run on 7 of 36 windows, 3,000 orders each, at
  D5 only.
- Pato's CMake build and gtest suite were not run for this comparison; only
  the header-only parts were compiled directly. (`RESEARCH_LOG.md`,
  Iteration 6, records the full build: 66 of 71 C++ tests pass and the other
  5 need configuration files that were never committed.)
- The plain-search figures of section 5 are for the certcheck 1.1 binary, not
  rebuilt from the current source; section 6 gives certcheck 2.0.
- Timings were taken on a loaded shared machine. Ratios of 10 or more are
  robust; small ratios are not.

## 8. How to rebuild the two baselines

Everything below works from a clone of this repository. Use an empty work
directory outside the repository; `REPO` is the repository root.

**Dependencies.** Pato's CMake build fetches Eigen, fmt, sparse-map and
others from the network and must sit inside a git checkout. If the baseline
has been built once (`baseline/README.md`, or the README of this repository),
the sources are in `baseline/build/_deps/*-src` and can be reused, so that
the programs compile directly with one compiler call each:

```bash
mkdir work && cd work && mkdir bin deps legacy
cp -R $REPO/baseline/build/_deps/{eigen,fmt,sparse_map,stduuid,stim,googletest,nlohmann_json}-src deps/
git -C $REPO archive HEAD baseline | tar -x -C .                 # ./baseline: Pato's release
git -C $REPO archive archive/pre-cleanup | tar -x -C legacy      # ./legacy: the tree before the cleanup
```

**(a) Pato's unmodified D5 program:**

```bash
D=deps
clang++ -std=c++20 -O3 -w -DFMT_HEADER_ONLY \
  -I$D/eigen-src -I$D/fmt-src/include -I$D/sparse_map-src/include \
  -I$D/stduuid-src/include -I$D/stduuid-src/gsl -I$D/stim-src/src \
  -I$D/nlohmann_json-src/include -I$D/googletest-src/googletest/include \
  -I$D/googletest-src/googlemock/include -Ibaseline/deps/tclap-1.4.0-rc1/include \
  -o bin/find_488_d5_logicals baseline/src/experiments/find_488_d5_logicals.cpp
./bin/find_488_d5_logicals        # compare the first lines with the end of baseline/README.md
```

**(b) Pato's single-flag distance with his unmodified headers.** Save this as
`single_flag_d5.cpp` in the work directory. Input lines are `<s> <pi>`: flag
window (s, 7) for s = 1..6, or (7, 8) for s = 7; the l-th data CNOT of the
octagon acts on `support[pi[l]]`.

```cpp
#include "baseline/src/lib/flags.h"
#include "baseline/src/lib/linalg.h"
#include <iostream>
using namespace codez;
int main() {
  std::vector<std::vector<uint32_t>> sup{{0, 1, 2, 3}, {0, 2, 4, 5}, {4, 5, 8, 9}, {8, 9, 12, 13},
      {7, 11, 15, 16}, {6, 7, 10, 11}, {10, 11, 14, 15}, {2, 3, 5, 6, 9, 10, 13, 14}};
  Matrix<GF2, 8, 17> h; h.setZero();
  for (int i = 0; i < 8; i++) for (auto q : sup[i]) h(i, q) = 1;
  int s; std::string pi;
  while (std::cin >> s >> pi) {
    auto ord = sup;
    for (int l = 0; l < 8; l++) ord[7][l] = sup[7][pi[l] - '0'];
    int g8_end = (s == 7) ? 1 : 9 - s;   // flags.h: flag_start_after = 8 - g8_end
    Matrix<GF2, 17, 77> h_eff = effective_parity_single_flag<8, 17, 52>(h, ord, false, 0, g8_end);
    std::cout << s << " " << pi << " " << spark_logical<17, 77>(h_eff, -1, false) << "\n";
  }
}
```

```bash
clang++ -std=c++20 -O3 -w -DFMT_HEADER_ONLY -I. \
  -I$D/eigen-src -I$D/fmt-src/include -I$D/sparse_map-src/include \
  -o bin/single_flag_d5 single_flag_d5.cpp baseline/src/lib/progress.cpp
echo "3 01234567" | ./bin/single_flag_d5
```

The value to compare with comes from `twoflag.analysis.literature` in this
repository (the functions named in section 4).

**(c) The earlier two-flag checker, unmodified:**

```bash
clang++ -std=c++20 -O3 -w -DFMT_HEADER_ONLY \
  -I$D/eigen-src -I$D/fmt-src/include -I$D/sparse_map-src/include \
  -o bin/fingerprint_config_check \
  legacy/src/experiments/fingerprint_config_check.cpp legacy/src/lib/progress.cpp
./bin/fingerprint_config_check --distance 5 --range --start-config 3440360 --max-rows 1 \
  --ignore-expected-distance --compare-classic --valid-out valid.csv
# -> "bit preserves count: 1", "classic distance counts: 5:1"
python -m twoflag check --distance 5 --legacy-index 3440360      # this repository: preserves true
```

The earlier checker addresses a schedule by its legacy714 config index,
`pair * 40320 + lehmer_rank(pi)`, either as a range (`--range
--start-config N --max-rows M`) or from a CSV file with the columns
`job_id,config_index,flag1_gaps,flag2_gaps,cnot_order,twist_gap,distance`
(`--csv`; `--help` lists the options). To translate a canonical schedule of
this repository, use `twoflag.schedule.Schedule(pi, placement).legacy714_index`,
which is `None` for the 240 placements the earlier checker lacks, and
`Schedule.from_legacy714(index)` for the way back. `python -m twoflag check`
prints the index as `legacy_config_index`.

**(d) Per-schedule values and times of the earlier checker, and
`spark_logical` on its matrices.** These need two small drivers that are not
in the repository: one that defines `main` away
(`#define main legacy_main_unused`), includes
`legacy/src/experiments/fingerprint_config_check.cpp` and calls its
verifier functions for each config index, optionally dumping H_eff; and one
that reads the dumped H_eff and calls `spark_logical` from
`baseline/src/lib/linalg.h`. They compile with the command of (c).

**(e) This repository's side:**

```bash
python -m certify.run_certification build
certify/build/certcheck --distance 7 --threads 1 --check-list LIST.txt                  # block method, W = 6
certify/build/certcheck --distance 7 --threads 1 --check-list LIST.txt --method mitm    # plain search
certify/build/certcheck --distance 7 --threads 1 --check-list LIST.txt --max-weight 5   # any bound 1..8
```

`LIST.txt` has one `<placement> <pi>` line per schedule, as in
`certify/results/d7_valid.txt.gz`.
