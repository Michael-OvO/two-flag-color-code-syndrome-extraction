#!/bin/bash
# Submit from the repo root. One host, identical compiler and CPU budget per pair.
#   sbatch hpc/benchmark_sweep.sbatch --fast-runs 11
#   sbatch -c 8 --mem=4G -t 00:40:00 hpc/benchmark_sweep.sbatch --distances 11 --fast-runs 11
#   sbatch hpc/benchmark_sweep.sbatch --distances 13 35 101 201 501 1001 1000000001
#SBATCH --job-name=tf-sweep
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:25:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export TMPDIR="${SLURM_TMPDIR:-/tmp}"
exec python3 -u experiments/sweep/benchmark.py --threads "$SLURM_CPUS_PER_TASK" \
    --out "sweep-$SLURM_JOB_ID.json" "$@"
