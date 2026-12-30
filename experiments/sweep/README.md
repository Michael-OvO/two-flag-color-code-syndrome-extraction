# Exact schedule sweeps and all-distance results

[中文证明导读](ALL_DISTANCES_CN.md) · [Chain proof](chain.pdf) · [Lean verification](formal/README.md) · [21 tests](MINIMAL.md) · [Changing schedules](mixed_rounds.pdf) · [Fixed subrounds](fixed_order.pdf) · [Duke records](results/)

For the project's triangular 4.8.8 family, the shared schedules that
preserve every odd distance from five onward are exactly the **14,592**
in the [certified distance-nine list](../../certify/results/d9_valid.txt.gz).
There are $954\cdot8!=38,465,280$ schedules, with flag names identified
and time reversal retained.

This directory contains research proofs, implementations and checks.
The [independent certificates](../../certify/README.md) have their original scope
at distances 5, 7, 9 and 11. The extension to all odd distances follows by
the chain argument. [Lean checks](formal/CircuitDistance.lean) the one-round
Pauli-frame theorem, the [exact counts](formal/Census.lean) and the
[7,296 time-reversal classes](formal/TimeCount.lean). The proof includes
the no-octagon case at three. The repeated-round drafts have separate
assumptions and remain outside this formalization.
A second [specification](../formal_spec/README.md), written independently,
states the theorem from the definitions of the article. None of these results
estimates the logical failure probability at a physical noise rate.

**Status (2026-12-30).** The article uses the chain proof, its Lean check, the 21 tests with `compact_sweep`, and the
theorem on changing schedules for d >= 7. These were checked again with separate programs (`proof/checks/ancilla_subsets.py`,
`chain_bound.py`, `changing_schedules.py`) and rewritten for the supplement. The other notes (width and complexity
bounds, weight lower bounds, separators, crossing families, largest local sets, fixed subround order, the runs at very
large d) are research drafts that nobody else has reviewed, and the article does not use them.

## What the proof adds

Let $V_d$ be the valid shared schedules. Use a single noisy round and a
perfect later syndrome, with private flags, the fixed weight-four order,
and the vertex numbering in [the proof](chain.tex). For each octagon $f$,
let $T_f$ be its required price and $\kappa_f$ the cost of a flag-neutral
error on that block. The simultaneous bound is

$$
 \operatorname{wt}\left(y\oplus\bigoplus_f\iota_f E_f\right)
            +\sum_f T_f(E_f)\ge d
$$

for every odd zero-syndrome vector $y$ and arbitrary masks on **all**
octagons at once. This is the sufficiency step left open by the single-block
requirements in [the project's T9](../../report/proof/08_alldistances.tex).
The version of the proof used by the article is Theorem T10 in
[09_sufficiency.tex](../../report/proof/09_sufficiency.tex).
The proof splits the price into signed face costs, nonnegative qubit
penalties and leg terms. A missing leg contribution forces two units of
cost on a disjoint chain ending at the hypotenuse. The sum is at least
$1+2(L+1)=d$ with $L=(d-3)/2$. Nine seeds and elementary translations
give sharp logical operators at each allowed position.

Consequently, even with different gadgets on different blocks, distance
is preserved exactly when $\kappa_f\ge T_f$ pointwise for every block.
For a shared schedule the union of requirements stabilizes.

| Odd distance | Required table | Number of schedules |
|---|---|---:|
| 5 | $T_0$ | 794,880 |
| 7 | $\max(T_1,T_2)$ | 17,664 |
| 9 and higher | $\max(T_1,T_3)$ | 14,592 |

The [independent triple graph](MOTIFS.md) counts all three sets without
iterating over $8!$ orders. Its expanded lists match all three certified
hashes. For a specified failing schedule the [streaming construction](WITNESSES.md)
produces a witness using one octagon and ordinary faults.

## Running the solver

Use the repository root, a C++20 compiler, and Python 3.11 or later.
The package compiles the selected binary on first use. The times below
exclude compilation. Use fresh output locations if keeping earlier runs.

~~~sh
python -m twoflag sweep --distance 9 --out /tmp/valid9.csv --counts /tmp/counts9.csv
python -m twoflag sweep --distance 101
python -m twoflag sweep --distance 1000000001 --engine compact
python -m twoflag sweep --distance 1000000001 --engine chain
python -m twoflag sweep --distance 9 --engine reference
python -m twoflag check --distance 35 --placement-id 0 --pi 01234567 --engine chain
python -m twoflag check --distance 35 --placement-id 0 --pi 01234567 --engine compact
python -m twoflag check --distance 35 --placement-id 0 --pi 01234567 --engine frontier
python -m twoflag.linear_witness 9 1D2DDD1DDD2D 20673415
~~~

| Task | Method | Guarantee and limits |
|---|---|---|
| Full sweep, default | `frontier` | Construct the patch and compute the joint minimum once. Then classify all schedules. Odd $5\le d\le32767$ subject to memory. |
| Fast count or list | `compact` | Apply 21 tests and count the compatible triples directly. No patch construction. Odd $5\le d\le2^{31}-1$ in C++. Use `--counts` for the full historical orbit metadata. |
| Full sweep or one verdict | `chain` | Check local inequalities and close the zero-penalty chain states. Apply the family theorem without constructing the lattice. Odd $5\le d\le2^{31}-1$ in C++. |
| Reproduce the historical generator | `reference` | Original per-table DP for 5, 7 and 9. Distance 3 has no octagon. The original certificate and reproduction workflows retain their old generators. |
| Minimum weight of an invalid schedule | `check` or `cppcore.min_weights` | Exact capped minimum by default. The frontier solver uses bounds only when independently sufficient. A miss triggers the full computation. |
| A specific failure | `linear_witness`, `sparse_check` | Construct and independently replay one-block witnesses. Python supports larger integer coordinates. |

For instance, at $d=35$ placement 0 and order `01234567` have a
first compact witness of weight **34**, a best one-block witness of
weight **33** and a true minimum of **19**. The chain and compact
checks report `witness_weight`. In Python, both engines require
`verdict_only=True` when calling `cppcore.min_weights`.

## Latest one-CPU comparison

On [Duke job 65281351](results/compact-65281351.json) each workload ran
24 times on one Intel Xeon Gold 6252 CPU. Every trial launched a new
native process. The run rotated and reversed the order of the engines.
Compilation and the comparisons of output bytes occurred outside the
timer. The internal timer includes native setup and requested output.
The wall timer also covers process launch and exit.

| Task | Frontier internal | Compact internal | Speedup | Frontier wall | Compact wall | Speedup |
|---|---:|---:|---:|---:|---:|---:|
| 5, count | 802.6 µs | 72.42 µs | 11.1× | 2.384 ms | 1.615 ms | 1.48× |
| 7, count | 1,210 µs | 83.19 µs | 14.6× | 2.772 ms | 1.598 ms | 1.73× |
| 9, count | 1,104 µs | 83.61 µs | 13.2× | 2.701 ms | 1.564 ms | 1.73× |
| 9, valid CSV | 1,903 µs | 688.2 µs | 2.77× | 3.550 ms | 2.306 ms | 1.54× |
| 9, both CSVs | 2,071 µs | 1,602 µs | 1.29× | 3.813 ms | 3.262 ms | 1.17× |
| 11, count | 1,271 µs | 82.14 µs | 15.5× | 2.826 ms | 1.568 ms | 1.80× |
| 101, count | 10,424 µs | 89.51 µs | 116.5× | 12.526 ms | 1.982 ms | 6.32× |

At nine the chain engine took 784.5 µs internally for a count. Compact
is 9.38× faster for that comparison. Its count at 1,000,000,001 took
85.65 µs by applying the theorem. No billion-distance lattice was allocated.
Compact skips orbit construction unless requested. Both-CSV runs reproduce
the legacy metadata and ordered valid list byte for byte. The
[local rerun](results/compact-local.json) has 12 samples per task. Ratios
from different jobs are reported separately.

## Earlier same-host comparisons

Ratios use medians of elapsed time within each job on Duke DCC. Each
native sample starts a fresh process. Wall times include input handling,
program startup and requested output. The compiler flags are
`-std=c++20 -O3 -pthread`. Counts, summaries and the requested lists
are checked outside the timer. The first two comparisons include both
CSV files. Count-only modes write neither file.

| At $d=9$, one CPU | Earlier time | Current frontier | Speedup | Evidence |
|---|---:|---:|---:|---|
| Original C++ per-table sweep, CSV | 41.252353 s | 5.272 ms | 7,825× | [65278218](results/sweep-65278218.json) |
| First accelerated build, CSV | 77.632 ms | 4.299 ms | 18.1× | [65278244](results/revisions-65278244.json) |
| Paper critical-pattern count with plan evaluation | 749.974 ms | 3.412 ms | 219.8× | [65278225](results/patterns-65278225.json) |

The first row uses three historical samples and eleven per fast engine,
interleaved. The second rotates and reverses four builds, 24 runs each.
The third uses the [paper's Python classifier](../../paper/scripts/measure_patterns.py)
and original `ft1.cpp` plan evaluation, with one warm-up and eleven measured
runs. The Python interpreter remains warm, the toll cache is cleared and
the expanded list is checked separately. The paper code here is from
commit `1f58bec`. Machine and storage effects matter. For example the
same count comparison on [the local machine](results/patterns-local.json)
gives 44.9× at nine.

| Task, Duke | Original C++ | Frontier | Chain |
|---|---:|---:|---:|
| 5, CSV | 34.890 s | 37.797 ms | 171.952 ms |
| 5, count | 34.590 s | 4.958 ms | 4.606 ms |
| 7, CSV | 34.118 s | 6.025 ms | 5.728 ms |
| 7, count | 34.022 s | 4.543 ms | 4.446 ms |
| 9, CSV | 41.252 s | 5.272 ms | 4.951 ms |
| 9, count | 41.145 s | 4.379 ms | 3.879 ms |
| 11, text, eight CPUs | 196.082 s | 6.566 ms | 5.989 ms |

At five the valid CSV alone has 16,174,116 bytes. The individual chain
CSV observations in job 65278218 range from 35.4 to 411.6 ms.
The 24-run session gives 30.097 ms for frontier and 30.835 ms for chain.
Against the first accelerated build the five CSV speedup is 4.83×,
compared with 22.6× for its count. At eleven [job 65278220](results/sweep-65278220.json)
uses `kdp11 --sweep`, which also computes a weight histogram. Its time
describes a different workload with the same final text list.

The original 21–26 ms figure was an internal time on the local machine.
In the [paired local rerun](results/revisions-local.json), at nine with CSV,
the internal medians were 24.413 ms and 0.703 ms (34.7×). Cold wall
medians were 27.443 ms and 3.594 ms (7.64×). Comparing internal times
against a different machine's wall times would give a spurious ratio.

## High distances

A separate [one-CPU sweep](results/sweep-65278221.json) writes both CSVs
and verifies the predicted list against distance nine. The last two
explicit sizes use [one sample each](results/sweep-65278250.json), all
others use medians of three.

| $d$ | Explicit patch and CSV | Chain and CSV | Nodes at largest batch boundary |
|---:|---:|---:|---:|
| 35 | 9.79 ms | 5.87 ms | 199 |
| 101 | 16.93 ms | 5.67 ms | 613 |
| 501 | 0.226 s | 6.68 ms | 3,113 |
| 1,001 | 0.909 s | 6.53 ms | 6,238 |
| 2,001 | 3.765 s | 6.63 ms | 12,488 |
| 3,001 | 8.313 s | 6.45 ms | 18,738 |
| 4,001 | 14.978 s | 6.80 ms | 24,988 |
| 1,000,000,001 | no patch built | 5.79 ms | — |

The large explicit check uses a price relaxation common to all schedules.
No individual minimum is evaluated 38 million times. In a separate
[row audit](results/tf-rows-65278224.log) the 4,001 calculation used
10,007,001 items and 3,295,704 KiB peak RSS. Decreasing one price by
one lowered its computed minimum to 4,000. This is an intentionally
modified table. The chain engine cannot be used to test an arbitrary
modification.

The [local compact memory run](results/memory-local.json) measured each
native process separately with `wait4`. It used one thread, 16 launches
per distance, count only, on macOS arm64. The median peak resident set
was 1.95 MiB at five and 1.97 MiB at every other tested size (7, 9, 101,
4,001, 1,000,000,001 and 2,147,483,647). These figures include the
native process and exclude the parent Python interpreter and compiler.
The Duke row measurement uses a different machine and an explicit patch.

At 2,001, building and solving identical plans took 29.98 s one item at
a time and 3.30 s with row batches. The negative control took 104.28 s
and 8.35 s respectively. The [two-ended experiment](BIDIRECTIONAL.md)
further improves some localized controls, with [a separate comparison](results/tf-bidir-65278381.log).
It adds overhead on some regular profiles and remains optional.

## Time and space

* **Shared classification.** The number of flags and targets is fixed.
  On a word RAM with $O(\log d)$-bit words, the chain criterion takes a
  constant number of operations and working words in $d$ for a verdict.
  This leaves the fixed schedule domain and the cost of requested
  output. Compact generates the [safe triple graph](MOTIFS.md) from
  [21 selections](MINIMAL.md) per placement and reduces the 954 graphs
  to 33 distinct ones. The chain engine checks 6,144 local assignments, finds six
  reachable bulk states and rules out a zero-cost exit. The
  [symbolic geometry check](SYMBOLIC_GEOMETRY.md) covers the indexing
  identities by 206 parameterized charts. It supplies a separate audit of
  the geometry on which this reduction depends.
* **Explicit patch.** The [min-plus decision diagram](frontier.md)
  stores normalized costs for suffixes of the unfinished parity checks.
  The [row compiler](ROW_FRONTIER.md) batches consecutive items and uses
  exact dominance tests. The full plan uses $O(d^2)$ words and
  $O(d^2\log d)$ construction time. A budget exhaustion discards the
  affected computation and invokes an exact alternative. The local
  depth-first fallback can take exponential time.
* **Width.** The [strip derivation](STRIP_CERTIFICATE.md),
  [direct construction](DIRECT_AUDIT.md) and
  [exact width argument](EXACT_WIDTH.md) concern the unmodified T9
  table in the normal order. They give a computer-assisted route to
  bounded canonical width. For odd $d\ge7$, the Minimal and Sub peak
  widths are eight. All has width six at seven, eight at nine and
  eleven, and twelve thereafter. The [complexity discussion](POLYNOMIAL_WIDTH.md)
  separates this property from the size of intermediate transfer states.
  The direct builder at 10,001 constructed one central cut with 52,500
  finite nodes. It did not run a full sweep at that size.
* **Individual minima.** [Slack](WEIGHT_BOUNDS.md),
  [additional chain and label bounds](EXTRA_WEIGHT_BOUNDS.md) and
  [toll bounds](toll_bounds.md) can prove some exact weights without a
  complete traversal. At $d=51$, 83 of 500 seeded real tables on DCC
  received matching bounds, up from 45. Every hit agreed with the
  unrestricted frontier. Misses make no claim. The [record](results/tf-extensions-65278225.log)
  includes the fixed and random cases. A shared schedule can have
  several profitable blocks, so the one-block estimate alone is insufficient.
* **General positive prices.** The [sparse geometric separator](SPARSE_SEPARATOR.md)
  uses the fact that improving on the data logical of weight $d$ takes
  at most $d-1$ nontrivial sites. The theoretical recursion takes
  $2^{O(\sqrt d)}$ time and $O(d^2\log^2 d)$ working bits with sparse
  incidence lists. For a value only, recomputing the geometry with
  read-only capped tables gives $O(\sqrt d\log d)$ auxiliary bits.
  The [Python prototype](sparse_separator.py) materializes masks.
  The [hybrid version](HYBRID_WEIGHTS.md) budgets a sparse search before
  the separator restart. These prototypes have separate implementations
  from the production frontier. See also [sparse search](sparse.md) and
  [the geometric cut solver](separator.md). A general polynomial-time
  algorithm for arbitrary positive block tables remains open here.

## Changing schedules between checks or rounds

Use the specified T6 memory experiment with fresh private flags detected
per execution. The [mixed-round proof](mixed_rounds.pdf) allows arbitrary
round count, independent choices and the stated crossing condition.

* $V_9$ is the unique largest common set safe for every odd $d\ge5$.
  For any fixed odd $d\ge7$ all of $V_d$ is usable. At $d=5$ two
  schedules in $V_5$ can have distance three when combined. See
  [the two examples](FIXED_D5.md) and [the circuit checks](check_memory.py).
* With independent local choices and arbitrary legal interleavings,
  [the largest local sets](LOCAL_MENUS.md), measured by the number of schedules
  and required to work for every round count and every order of the X and Z
  checks, have 760,320 schedules for
  each of the $L$ blocks adjacent to the hypotenuse and 96,768 for each
  of the $L(L-1)/2$ interior blocks.
* With fixed $XZ$ or fixed $ZX$ subround order, every block can use its
  entire one-round local set, including all 794,880 boundary choices.
  The [hand proof](fixed_order.pdf) uses two inequalities that telescope.
  The [alternative finite proof](FIXED_STRIP.md) checks an induction
  on 384 states, with an [independent 576-state calculation](independent_strip.py).
  A [syndrome and parity calculation](FIXED_ROUNDS.md) gives a direct
  check for 5, 7 and 9 over arbitrarily many rounds.
* For fixed per-site precedences, the [exact static mask criterion](CROSSING_ALL_D.md)
  characterizes which same-face masks are safe for every legal choice of
  the remaining fixed directions and schedules. Write $K$ for the sites
  where X goes first, in the normalized strip coordinates. On $F_0$,
  $K$ must meet `0x53` evenly. On each other boundary octagon it must
  meet `0x17`, `0x47` and `0x53` evenly. Failure permits a two-round
  example of distance $d-1$. A prescribed circuit may still retain $d$.
  The proof uses the [row timing criterion](ROW_TIMING.md),
  [boundary argument](PARTIAL_ORDER.md) and [three-shape test](strip_three_shapes.md).
  See also the [restricted five-schedule example](CROSSING_FAMILY.md).
* At $d=5$ the [exact timing formula](CHANGING_K.md) allows the precedence
  to change. For a prescribed circuit it takes one pass over the rounds
  and constant working space. The only extra test for repetitions of
  the same timed period is the last-to-first join. The
  [two-round examples](CROSSING_COUNTEREXAMPLE.md) include distance four
  even with unchanged precedence.

## Evidence and reproduction

Run the offline checks from the repository root. `validate_results.py`
recomputes recorded digests and median timings, checks certificate
references, and checks positive and negative controls. It also compares
the [Lean transcript](formal/verified.txt) against the proof sources and
the list of audited declarations. It needs only the Python standard
library. The numerical checks reproduce inputs to the arguments.
They cannot substitute for the reasoning that covers all lengths.

~~~sh
python -OO experiments/sweep/validate_results.py
python -BOO experiments/sweep/benchmark_memory.py --out /tmp/twoflag-memory.json
python -OO experiments/sweep/verify_21.py experiments/sweep/results/common_witnesses.tsv
python -B experiments/sweep/formal/verify.py --replay --frames --lists
python -OO experiments/sweep/motifs.py --verify
python -OO experiments/sweep/audit_chain.py
python -OO experiments/sweep/symbolic_geometry.py
python -OO experiments/sweep/strip_geometry.py
python -OO experiments/sweep/fixed_strip.py
python -OO experiments/sweep/independent_strip.py
python -OO experiments/sweep/audit_local_strip.py
python -OO experiments/sweep/audit_three_shapes.py
python -OO experiments/sweep/check_timed_d5.py
python -OO experiments/sweep/timing_masks.py 7 0 1 0x09 --replay
python -OO experiments/sweep/crossing_all_d.py --all-k
python -OO experiments/sweep/stim_detectors.py --all-k --max-d 21
PYTHONPATH=. python -OO experiments/sweep/formal/chain_slots.py --project 0 1 2 3 4 50 100 250
python -OO experiments/sweep/formal/reconstruct.py 301
PYTHONPATH=. python -OO experiments/sweep/audit_static_K.py
python -m pytest -q tests/twoflag/test_frontier.py tests/twoflag/test_linear_witness.py
~~~

The [Slurm accounting records](results/slurm.log) show 21 completed jobs.
The columns give job ID, name, state, elapsed time, exit code and allocated
CPUs. The timings below and in the benchmark files exclude queue time.

| Duke job | Selected checks |
|---|---|
| [65281644](results/tf-regress-65281644.log) | Final full regression with compact included and heavy certificate checks on, 623 passed in 1,142.87 s on eight CPUs |
| [65281351](results/tf-compact-65281351.log) | Every lookup cell, every placement, three complete verdict vectors, 33 masks and interleaved timings at six distances |
| [65281185](results/tf-minimal-65281185.log) | 299, 40 and 21 selections agree on every schedule at all three profiles. Each of 21 witnesses fails only the nominated test among 4,096. |
| [65280149](results/tf-geometry-65280149.log) | 5,553 chains against the project generator up to 503, reconstruction of every kernel basis through 301, and 29,952 deterministic Stim detector signatures for the crossing witnesses and controls in both bases through 21 |
| [65279202](results/tf-repeated-65279202.log) | 16 symbolic strip charts, two independent inductions, 203 exact gate comparisons, 16,384 mask pairs, 1,990 independently replayed witness and control pairs, all 1,408 crossing cases through 11 and 44 of them also checked in Stim |
| [65278223](results/tf-regress-65278223.log) | Full project suite with heavy certificate checks, 605 passed, zero skipped. The matching supplement auxiliary file was available. |
| [65278222](results/tf-audit-65278222.log) | 1,953,792 local prices, all $547\cdot40320$ stabilizer and verdict checks at each of four distances, 120,000 random transfers against 13,687,248 dense values, single-block costs, chain closure and all nine seeds |
| [65278243](results/tf-methods-65278243.log) | Direct and C++ diagrams on 3,420 cuts, 1,344 schedule weights at each of four distances, 4,230 replays, and a streamed 999,999-fault failure at 1,000,001 |
| [65278224](results/tf-rows-65278224.log), [65278381](results/tf-bidir-65278381.log) | 930 random plans per solver, per-batch equality, dense comparisons, explicit resource fallbacks and large negative controls |
| [65278225](results/tf-extensions-65278225.log) | 890,400 site identities, additional price checks, triple graph, local sets, 49 Stim distance comparisons including 41 full-depolarizing and eight projected-sector cases |
| [65278245](results/tf-bound-65278245.log), [65278246](results/tf-bound-65278246.log), [65278247](results/tf-bound-65278247.log) | Separate single-item positive and negative controls through 2,001 (Minimal), 151 (All) and every odd size to 101 (Sub) |
| [65278248](results/tf-sparse-65278248.log), [65278249](results/tf-separator-65278249.log) | Sparse search through 19 and fixed-cache cut solver through 27 with negative controls |

The archived [development snapshots](baselines/README.md) reproduce
the first-build comparisons. Use `--out` with a new path on every run.
For Duke or another Slurm installation, select the appropriate account
and partition as described in [the HPC notes](../../hpc/README.md).
Run only the jobs relevant to the question.

~~~sh
export PYTHON="$PWD/.venv/bin/python"
sbatch hpc/benchmark_compact.sbatch
sbatch hpc/audit_minimal.sbatch
sbatch hpc/benchmark_sweep.sbatch --fast-runs 11
sbatch -c 8 --mem=4G -t 00:45:00 hpc/benchmark_sweep.sbatch --distances 11 --fast-runs 11
sbatch --mem=4G hpc/benchmark_sweep.sbatch --distances 13 35 101 201 501 1001 2001 1000000001
sbatch --mem=6G hpc/benchmark_sweep.sbatch --runs 1 --distances 3001 4001
sbatch hpc/audit_sweep.sbatch
sbatch hpc/audit_algorithms.sbatch
sbatch hpc/audit_extensions.sbatch
sbatch hpc/audit_repeated.sbatch
sbatch hpc/audit_geometry.sbatch
sbatch hpc/audit_rows.sbatch
sbatch hpc/audit_bidirectional.sbatch
sbatch --mem=4G hpc/benchmark_bound.sbatch minimal solve 5 7 9 11 13 17 21 33 35 51 101 201 301 501 751 1001 2001
sbatch hpc/benchmark_bound.sbatch all audit 5 7 9 11 13 17 25 31 33 35 41 51 61 81 101 151
sbatch hpc/benchmark_bound.sbatch sub audit $(seq 5 2 101)
sbatch hpc/benchmark_sparse.sbatch
sbatch hpc/benchmark_separator.sbatch
~~~

The scripts use temporary executables on compute nodes. The job ID appears
in new logs and JSON files. To reproduce the native comparison on an
allocated host without Slurm, run `python3 experiments/sweep/benchmark.py
--distances 9 --fast-runs 11 --out /tmp/bench9.json`. Run
`python experiments/sweep/compare_patterns.py --out /tmp/patterns.json`
for the article comparison. Both launch the native programs themselves.

For the full suite use `CERTIFY_HEAVY=1 TWOFLAG_THREADS=8 python -m pytest -q -rs`.
Build the three PDF drafts with two passes of pdfLaTeX on each source.
Place the auxiliary files in a temporary output directory.
