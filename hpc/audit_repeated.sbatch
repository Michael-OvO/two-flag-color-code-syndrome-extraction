#!/bin/bash
# Local proofs, timing-mask classification and independent exact circuit controls.
#SBATCH --job-name=tf-repeated
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=3G
#SBATCH --time=00:15:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
exp=experiments/sweep
export PYTHONPATH="$PWD:$PWD/$exp" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
py=${PYTHON:-.venv/bin/python}
hostname
date -u
"$py" -V
"$py" -c 'import stim; print("stim", stim.__version__)'
sha256sum "$exp"/{fixed_strip,independent_strip,strip_geometry,audit_local_strip,audit_three_shapes}.py \
    "$exp"/{crossing_counterexample,crossing_family,crossing_all_d,audit_static_K,timing_masks,check_timing_masks}.py \
    "$exp"/{check_mixed,fixed_d5,symbolic_geometry,anchors,audit_chain,timed_d5,check_timed_d5,changing_k}.py \
    twoflag/{family,schedule,tables}.py hpc/audit_repeated.sbatch
for name in strip_geometry fixed_strip independent_strip audit_local_strip audit_three_shapes \
            changing_k check_timed_d5 audit_static_K check_timing_masks; do
    echo "$name"
    "$py" -OO "$exp/$name.py"
done
"$py" -OO "$exp/crossing_counterexample.py" --all-k --stim
"$py" -OO "$exp/crossing_family.py" --stim
"$py" -OO "$exp/crossing_all_d.py" --all-k --max-d 11
"$py" -OO "$exp/crossing_all_d.py" --stim --max-d 11
date -u
