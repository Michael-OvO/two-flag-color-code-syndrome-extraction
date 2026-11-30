#!/bin/bash
# Plain-search cross-check of the D9-valid schedules, one shard per array task.
#
# Edit the #SBATCH placeholders below for your cluster (or override them on the
# sbatch command line). Prerequisite, once per checkout (see hpc/README.md):
#     python -m certify.run_certification build
#     python -m certify.run_certification stream --distance 9
#
# Submit with a 0-based array whose size is the number of shards:
#     sbatch --array=0-2 hpc/certify_d9_shards.sbatch          # 3 shards
# then, after all tasks finish:
#     python -m certify.run_certification summarize
#
# Environment:
#     REPO      repository root (default: the directory sbatch was run from)
#     PYTHON    interpreter (default: $REPO/.venv/bin/python)
#     NSHARDS   number of shards (default: SLURM_ARRAY_TASK_COUNT)
#     THREADS   certcheck threads (default: SLURM_CPUS_PER_TASK)
#
# Memory: the plain search needs about 0.4 GB per thread at d = 9.
#
#SBATCH --job-name=certify-d9
#SBATCH --account=ACCOUNT
#SBATCH --partition=PARTITION
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=8G
#SBATCH --output=%x-%A_%a.out
#SBATCH --error=%x-%A_%a.err
set -euo pipefail

REPO=${REPO:-${SLURM_SUBMIT_DIR:-$PWD}}
PYTHON=${PYTHON:-$REPO/.venv/bin/python}
NSHARDS=${NSHARDS:-${SLURM_ARRAY_TASK_COUNT:?submit as an array job or set NSHARDS}}
SHARD=${SLURM_ARRAY_TASK_ID:?submit as an array job (sbatch --array=0-N)}
THREADS=${THREADS:-${SLURM_CPUS_PER_TASK:-1}}

cd "$REPO"
echo "host=$(hostname) shard=$SHARD/$NSHARDS threads=$THREADS"
"$PYTHON" -m certify.run_certification exhaustive \
    --distance 9 --shard "$SHARD" --nshards "$NSHARDS" --threads "$THREADS"
