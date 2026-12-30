#!/bin/bash
# Interleaved timings on one CPU, including summary-only and both file modes.
#SBATCH --job-name=tf-compact
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=3G
#SBATCH --time=00:12:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
exp=experiments/sweep
export CXX="${CXX:-g++}" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export TMPDIR="${SLURM_TMPDIR:-/tmp}"
py=${PYTHON:-.venv/bin/python}
hostname
date -u
"$py" -V
"$CXX" -dumpfullversion
sha256sum "$exp"/{benchmark_compact.py,benchmark.py,audit_compact.cpp} \
    twoflag/cpp/{compact_sweep,fast_sweep,twoflag}.cpp twoflag/cpp/*.hpp hpc/benchmark_compact.sbatch
"$py" -OO "$exp/benchmark_compact.py" --out "compact-$SLURM_JOB_ID.json" "$@"
date -u
