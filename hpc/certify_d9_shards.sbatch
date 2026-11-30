#!/bin/bash
# Plain search on the D9-valid schedules (the second of the two proofs that a
# certificate needs for every valid schedule), one shard per array task.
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
# (hpc/README.md lists the gap and difference stages, which the summary also reports.)
#
# Environment:
#     REPO      repository root (default: the directory sbatch was run from)
#     PYTHON    interpreter (default: $REPO/.venv/bin/python)
#     NSHARDS   number of shards (default: SLURM_ARRAY_TASK_COUNT)
#     TWOFLAG_THREADS   certcheck threads; the driver reads this variable as the
#               default of --threads and passes it to certcheck (default:
#               SLURM_CPUS_PER_TASK; THREADS, the former name, is still accepted)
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
export TWOFLAG_THREADS=${TWOFLAG_THREADS:-${THREADS:-${SLURM_CPUS_PER_TASK:-1}}}

cd "$REPO"
echo "host=$(hostname) shard=$SHARD/$NSHARDS threads=$TWOFLAG_THREADS"
# --threads defaults to $TWOFLAG_THREADS.
"$PYTHON" -m certify.run_certification exhaustive \
    --distance 9 --shard "$SHARD" --nshards "$NSHARDS"
