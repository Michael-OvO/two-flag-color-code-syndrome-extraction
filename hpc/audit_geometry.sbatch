#!/bin/bash
# Cross-check the path regrouping and the detector signatures.
#SBATCH --job-name=tf-geometry
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=3G
#SBATCH --time=00:30:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
exp=experiments/sweep
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
py=${PYTHON:-.venv/bin/python}
hostname
date -u
"$py" -V
sha256sum "$exp"/formal/{chain_slots,reconstruct}.py "$exp"/{stim_detectors,crossing_all_d}.py \
    twoflag/family.py hpc/audit_geometry.sbatch
"$py" -OO "$exp/formal/chain_slots.py" --project {0..100} 150 250
"$py" -OO "$exp/formal/reconstruct.py" 301
"$py" -OO "$exp/stim_detectors.py" --all-k --max-d 21
date -u
