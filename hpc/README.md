# hpc/: SLURM scripts

Batch scripts for the jobs that are too long for a laptop. Nothing in this
directory is needed for the quickstart. The full `twoflag` sweeps take seconds
and run locally.

| script | runs |
|---|---|
| `certify_d9_shards.sbatch` | `python -m certify.run_certification exhaustive --distance 9 --shard $SLURM_ARRAY_TASK_ID --nshards N` (the plain-search cross-check of the D9-valid list, one array task per shard) |
| `stim_campaign.sbatch` | `python -m twoflag_stim.campaign SET --exps ...` (one campaign per job) |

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
   `twoflag_stim` compile their C++ cores on first use. `twoflag` and
   `certify` read `CXX`, which defaults to `clang++`. For example, use
   `export CXX=g++` on a GCC-only node. `twoflag_stim/distance.py` always
   calls `clang++`, so load a clang module before a Stim campaign.

## Certificate, d = 9

A certificate needs two proofs of every valid schedule (see
`certify/README.md`). The stream stage gives the first, by certcheck's block
method, in seconds. The second, by the plain search, is the long part at
d = 9: about 0.2 core-seconds for each of the 14,592 schedules and 0.4 GB of
memory per thread. The `exhaustive` shards run it. Run the first two steps
once, on a login or interactive node; they take under a minute:

```bash
.venv/bin/python -m certify.run_certification build
.venv/bin/python -m certify.run_certification stream --distance 9
sbatch --array=0-2 hpc/certify_d9_shards.sbatch         # 3 shards, about 15 core-minutes each
# when every task has finished:
.venv/bin/python -m certify.run_certification summarize
```

`summarize` writes `certify/results/certificate_summary.json` for d = 5, 7
and 9 together. For a fresh certificate, also run `stream` and `exhaustive`
for `--distance 5` and `--distance 7` first; they take seconds each and need
no shards. `NSHARDS` defaults to the array size (`SLURM_ARRAY_TASK_COUNT`),
and the array must start at 0. Each task writes
`certify/results/shards/d9_shard<i>of<N>.json`. `summarize` checks that the
shards cover the valid list exactly. Shard files left over from a run with a
different `N` make it fail, so delete them first. Threads default to
`--cpus-per-task`; give the job at least 0.4 GB of memory per thread. You can
chain the steps with `sbatch --dependency=afterok:<jobid>` if you prefer.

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
`twoflag_stim/results/<set>__<exps>[__<tag>].{json,csv.gz}`.

Other variables: `LIMIT`, `SEED`, `TIMEOUT` (per search, in seconds),
`DEADLINE` (in seconds), `TAG`. See the header of `stim_campaign.sbatch`.
