#!/bin/bash
# Decoder tests (experiments/decoders/README.md).  CPU only; every job runs one script and exits.
#   sbatch --cpus-per-task=32 --mem=64G --time=2:00:00 hpc/decoders.sbatch tune.py --procs 32
# In a job array every task takes its share of the units: "@SHARD" in the arguments becomes the task
# number (output file names) and --shard task/tasks is added.
#SBATCH --job-name=decoders
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --output=/work/jw927/decoders/%x-%A_%a.log
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 RAYON_NUM_THREADS=1
cd "$HOME/twoflag-decoders/experiments/decoders"
hostname; date
if [ -n "${SLURM_ARRAY_TASK_ID:-}" ]; then
  set -- "${@//@SHARD/$SLURM_ARRAY_TASK_ID}" --shard "$SLURM_ARRAY_TASK_ID/$SLURM_ARRAY_TASK_COUNT"
fi
"$HOME/twoflag-decoders/.venv/bin/python" -u "$@"
date
