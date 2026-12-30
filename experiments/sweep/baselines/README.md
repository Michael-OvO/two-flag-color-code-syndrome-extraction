# Development baselines

These two historical sources are frozen solely for [the timing comparison](../compare_versions.py).
`first.cpp` is the first accelerated build and `first_dcc.cpp` is the intermediate
build. Both include the unchanged original `twoflag.cpp`. They have their own
distance limits and do not implement the current API. Use the sources under
`twoflag/cpp` for any new calculations.

To rerun on one CPU from the repository root use

~~~sh
python3 experiments/sweep/compare_versions.py \
    --early experiments/sweep/baselines/first.cpp \
    --intermediate experiments/sweep/baselines/first_dcc.cpp \
    --out /tmp/revisions.json
~~~

All four variants run on the same host with the same compiler options.
The program rotates the launch order, verifies every output, and records
each wall and internal time. Use a fresh path for every output.

The [two Python files](methods-65278243/) preserve the exact sources used
for the original [method audit](../results/tf-methods-65278243.log).
That run predates the compact sweep and the reduction to 21 tests. Their
fingerprints are verified under their original filenames in the job log.

`patterns-65278225/measure_patterns.py` is the article's timing script as it was for the comparison
[patterns-65278225](../results/patterns-65278225.json) and its local repetition. The current script also times
`compact_sweep`; the function that the comparison uses, `classify()`, is unchanged.
