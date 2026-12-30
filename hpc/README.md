# hpc/: SLURM scripts

The scripts `baseline_*` and `s7_*` to `s10_*` need the patched release of Pato et al. at
`baseline/`: `git archive archive/with-baseline baseline | tar x` (see the top-level README).

Batch scripts for the jobs that are too long for a laptop. Nothing in this
directory is needed for the quickstart. The full `twoflag` sweeps take seconds
and run locally.

| script | runs |
|---|---|
| `certify_d9_shards.sbatch` | `python -m certify.run_certification exhaustive --distance 9 --shard $SLURM_ARRAY_TASK_ID --nshards N` (the plain search on the D9-valid list, the second of the two proofs a certificate needs; one array task per shard) |
| `certify_d11.sbatch` | `python -m certify.d11_shards run --method METHOD --shard $SLURM_ARRAY_TASK_ID --nshards N` (certcheck on the D9-valid list at d = 11, by one method per submission; both are needed) |
| `stim_campaign.sbatch` | `python -m twoflag_stim.campaign SET --exps ...` (one campaign per job) |
| `decoders.sbatch`, `decoders_all.sh` | the decoder tests of `experiments/decoders/`; `bash hpc/decoders_all.sh STAGE` submits one stage |
| `benchmark_sweep.sbatch` | Same-node cold-process timings, with exact comparisons of all requested outputs |
| `benchmark_compact.sbatch` | Compare frontier, chain and compact on one CPU, separating counts, valid lists and full CSV output |
| `audit_minimal.sbatch` | Cross-check 299, 40 and 21 tests at all three distance profiles and verify 21 isolated witnesses |
| `audit_sweep.sbatch`, `audit_algorithms.sbatch`, `audit_extensions.sbatch` | Independent threshold, weight, symbolic, combinatorial and circuit checks |
| `audit_repeated.sbatch` | Verify strip inductions, timing-mask criteria, repeated-round distances and gate-level controls with Stim |
| `audit_geometry.sbatch` | Cross-check the chain coordinates, recover the binary kernel basis, and verify deterministic Stim signatures in both bases |
| `audit_rows.sbatch`, `audit_bidirectional.sbatch` | Compare row batches and two-ended scans with full transfers and randomized dense cases |
| `benchmark_bound.sbatch`, `benchmark_sparse.sbatch`, `benchmark_separator.sbatch` | Explicit joint lower bound and independent polynomial-space experiments |

The new sweep jobs use one node on Duke's `common` partition with
`brownlab` as the default account. Override both with your own Slurm
settings when needed. Submit from the repository root with `PYTHON` set
to an absolute Python 3.11+ interpreter with the project dependencies.
The [sweep report](../experiments/sweep/README.md) includes commands,
source hashes and measured results. These jobs leave the stored certificates
unchanged.

## Before you submit

1. **Cluster settings.** Each script has `#SBATCH` placeholders at the top:
   `--account=ACCOUNT`, `--partition=PARTITION`, `--time`, `--cpus-per-task`
   and `--mem`. Edit them for your cluster, or override them on the command
   line (`sbatch -A myacct -p common -t 2:00:00 ...`). The `.out`/`.err` logs
   go to the directory you submit from.
2. **Environment.** Submit from the repository root on the cluster. The
   scripts `cd` to `$SLURM_SUBMIT_DIR` and use `.venv/bin/python` by default.
   Set `REPO=...` or `PYTHON=...` to change either. To create the environment:
   ```bash
   uv venv --python 3.11 && uv pip install -e '.[test]'
   ```
   You also need a C++20 compiler, because `twoflag`, `certify` and
   `twoflag_stim` compile their C++ programs on first use. All three use
   `$CXX` if it is set, else `clang++`, else `g++`. For example, use
   `export CXX=g++` on a GCC-only node.
3. **Threads.** Both scripts export `TWOFLAG_THREADS` and set it to
   `--cpus-per-task` unless you set it yourself. Every Python driver of this
   repository reads that variable as the default of its `--threads` option and
   passes the number on to the compiled programs. The compiled programs
   themselves do not read it: run by hand, they use all cores unless
   `--threads N` is given.

## Certificate, d = 9

A certificate needs two proofs of every valid schedule (see
`certify/README.md`). The stream stage gives the first, by certcheck's block
method, in seconds. The second, by the plain search, is the long part at
d = 9. In the recorded certificate (`certify/results/certificate_summary.json`
and the shard files in `certify/results/shards/`) the three shards of 4,864
schedules took 123.955, 147.439 and 147.638 s on 10 threads of a laptop. That
is 0.25 to 0.3 core-seconds per schedule and 21 to 25 core-minutes per shard.
The plain search keeps 50,422,494 entries of 8 bytes per thread at d = 9, so
allow 0.4 GB of memory per thread. The `exhaustive` shards run it. Run the
first two steps once, on a login or interactive node (the stream stage took
16.017 s on 10 threads in the recorded run):

```bash
.venv/bin/python -m certify.run_certification build
.venv/bin/python -m certify.run_certification stream --distance 9
sbatch --array=0-2 hpc/certify_d9_shards.sbatch         # 3 shards, 21 to 25 core-minutes each
# when every task has finished:
.venv/bin/python -m certify.run_certification summarize
```

`summarize` writes `certify/results/certificate_summary.json` for d = 5, 7
and 9 together and needs the stream stage of all three. For a fresh
certificate, also run `stream` and `exhaustive` for `--distance 5` and
`--distance 7` first; they took under 10 s each in the recorded run and need
no shards.

The summary holds two more certified statements, each with its own
`certified` flag. Each needs one run by the block method and one by the plain
search; one method alone is not certified.

```bash
.venv/bin/python -m certify.run_certification gap --distance 9                    # block method
.venv/bin/python -m certify.run_certification gap --distance 9 --method mitm      # plain search
.venv/bin/python -m certify.run_certification difference --distance 7                 # block method
.venv/bin/python -m certify.run_certification difference --distance 7 --method mitm   # plain search
```

- `gap --distance 9`: the 3,072 schedules valid at d = 7 but not at d = 9
  have a smallest bad set of exactly 8 faults. It reads the valid lists of
  d = 7 and d = 9. Recorded: 0.106 s by the block method and 92.263 s by the
  plain search, on 10 threads (15 core-minutes; 0.4 GB per thread).
- `difference --distance 7`: of the 777,216 schedules valid at d = 5 but not
  at d = 7, 269,760 have a smallest bad set of 5 faults and 507,456 of 6. It
  reads the valid lists of d = 5 and d = 7. Recorded: 16.636 s by the block
  method and 120.395 s by the plain search, on 6 threads (12 core-minutes).

Neither has a batch script here: wrap the command in `sbatch --wrap` or run
it on an interactive node with `TWOFLAG_THREADS` set.

`NSHARDS` defaults to the array size (`SLURM_ARRAY_TASK_COUNT`), and the
array must start at 0. Each task writes
`certify/results/shards/d9_shard<i>of<N>.json`. `summarize` checks that the
shards cover the valid list exactly. Shard files left over from a run with a
different `N` make it fail, so delete them first. Threads default to
`--cpus-per-task` (override with `TWOFLAG_THREADS`); give the job at least
0.4 GB of memory per thread. You can
chain the steps with `sbatch --dependency=afterok:<jobid>` if you prefer.

## Certificate, d = 11

This step proves that the 14,592 D9-valid schedules are valid at d = 11. It
runs both methods on every schedule (`certify/README.md`, "d = 11"). The
other inclusion needs the d = 11 witness stream, and its generator is not in
the repository yet (same section). `certify_d11.sbatch` runs
`certify/d11_shards.py` with one method per submission, as an array over
shards. The account is `brownlab` (group cap 200 CPUs and 750G), on partition
`scavenger` with `--requeue`, or `common` as a fallback.

Measured on a DCC compute node (Xeon Platinum 8562Y+, g++ 11.5, shared with
other jobs; `certify/README.md` has the table):

| method | per D9-valid schedule | total | shards | per shard (8 CPUs) |
|---|---|---:|---|---|
| plain search | 434–650 s on one thread, 436 MB | 1,760–2,640 core-hours | 912 × 16 schedules | 2 rounds, 15–22 min, about 2.7 core-hours |
| block | 1.46 core-s | about 6 core-hours | 16 × 912 schedules | about 3 min |

With `%25` (25 tasks × 8 CPUs = 200 CPUs, 25 × 6G = 150G), the plain search
takes about 912 / 25 × 22 min ≈ 13 hours of wall time if the cap is
available. A task asks for 1 hour.

```bash
# once, on a login node; the checkout lives in /work/$USER/twoflag
cd /work/$USER/twoflag
python3 -m certify.d11_shards prepare --work-dir /work/$USER/twoflag   # builds certcheck, self-test, list.txt, run_info.json
sbatch --array=0-911%25 --export=ALL,METHOD=mitm  hpc/certify_d11.sbatch
sbatch --array=0-15     --export=ALL,METHOD=block -t 00:30:00 hpc/certify_d11.sbatch
# if scavenger is crowded, the same array on common (finished shards are skipped):
sbatch -p common --array=0-911%25 --export=ALL,METHOD=mitm hpc/certify_d11.sbatch
# when both arrays are done:
python3 -m certify.d11_shards merge --work-dir /work/$USER/twoflag     # exit 0 = certified
```

`certify/d11_shards.py` and `certify/run_certification.py` use only the
Python standard library, so the node's `python3` (3.9) is enough. Without
clang++ the build uses g++.

- **Directories.** `WORK` is the checkout (default `/work/$USER/twoflag`).
  `OUT` is the `--work-dir` of the shard files (default `$WORK`). With the
  code in `$HOME`, set `WORK=$HOME/twoflag OUT=/work/$USER/twoflag` and pass
  the same directory to `prepare` and `merge`. The wrapper was tried this way
  on a DCC node, by hand without SLURM: 3 schedules, 2 shards, block method,
  one rerun skipped.
- **Outputs.** `$OUT/d11/<method>/shard<I>of<N>.txt` holds the
  verdict lines, and `.json` holds certcheck's summary plus exit status, wall
  time, host and certcheck source hash.
- **Restarts.** A shard is finished when its `.json` exists. Each file is
  written under a temporary name and renamed, the `.txt` first. A task that
  scavenger preempts is requeued and redoes its shard. A finished shard is
  skipped, so resubmitting a whole array only runs what is missing. A shard
  whose certcheck failed leaves `.failed.json` and exits non-zero. Look at
  it before resubmitting.
- **Same N throughout.** Every task of one method must use the same number
  of shards. The array starts at 0 and `NSHARDS` defaults to its size.
- **What `merge` checks.** For each method it checks every shard 0..N−1:
  certcheck exit status 0; the prepared distance, bound and method; the
  certcheck source hash recorded by `prepare`; the list's line count and
  SHA-256; the slice bounds and their SHA-256, recomputed from `list.txt`;
  and one verdict per schedule, in order. It then concatenates the verdicts,
  computes the verdict hash (SHA-256 of `<schedule> VALID|BAD` lines, as in
  `run_certification.py`), and requires equal hashes for the two methods and
  VALID everywhere. It writes `d11/merged.json` and `d11/<method>_verdicts.txt`.
- **No source changes during a run.** `prepare` refuses a work dir prepared
  with another list or another certcheck source, and every `run` refuses if
  `certify/certcheck.cpp` changed since `prepare`.

## Stim campaigns

Pass the run settings as environment variables. `--export` splits on commas,
so separate the experiments with `:`:

```bash
sbatch --export=ALL,SET=d7valid@9,EXPS=A:AX:B2 hpc/stim_campaign.sbatch
sbatch --export=ALL,SET=d7valid@9,EXPS=B3,TAG=r3 -t 12:00:00 hpc/stim_campaign.sbatch
sbatch --export=ALL,SET=d5rand@5,EXPS=A,LIMIT=20000 hpc/stim_campaign.sbatch
```

Sets: `d7valid@7`, `d7valid@9`, `d9valid@9`, `d5valid@5`, `d5rand@5`,
`d7rand@7`. Experiments: `A`, `AX`, `B2`, `B3`, `B2X`, `Adep`, `Both`. The
docstring of `twoflag_stim/campaign.py` explains each one. The worker count
is `--cpus-per-task`. The campaign deadline defaults to the job time limit
minus 5 minutes, so a job that runs out of time still writes partial results
(marked `"complete": false`). Outputs go to
`<RESULTS_DIR>/<set>__<exps>[__<tag>].{json,csv.gz}`; `RESULTS_DIR` defaults
to the tracked directory `twoflag_stim/results`, where a run without `TAG`
replaces the stored result of the same set and experiments.

Other variables: `LIMIT`, `SEED`, `TIMEOUT` (per search, in seconds),
`DEADLINE` (in seconds), `TAG`, `RESULTS_DIR`, `TWOFLAG_THREADS`. See the
header of `stim_campaign.sbatch`.
