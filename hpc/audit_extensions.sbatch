#!/bin/bash
# Stand-alone combinatorial checks and independent circuit distance tests.
#SBATCH --job-name=tf-extensions
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:45:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
exp=experiments/sweep
export PYTHONPATH="$PWD:$PWD/$exp" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export CXX="${CXX:-g++}" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export TMPDIR="${SLURM_TMPDIR:-/tmp}"
py=${PYTHON:-.venv/bin/python}
dir=$(mktemp -d "$TMPDIR/tf-extension.XXXXXXXX")
trap 'rm -f "$dir"/{check_extra,check_identity,fixed_rounds}; rmdir "$dir"' EXIT
hostname
date -u
"$py" -V
"$CXX" --version
sha256sum twoflag/cpp/*.{cpp,hpp} \
    "$exp"/{check_extra,check_identity,fixed_rounds}.cpp \
    "$exp"/{symbolic_geometry,motifs,local_menus,fixed_d5,check_mixed,check_memory,benchmark,compare_patterns}.py \
    paper/scripts/measure_patterns.py proof/checks/critical_patterns.py experiments/beyond_d9/scripts/ft1.cpp \
    experiments/beyond_d9/r5/logs/plan_hyp_{5,7,9,11}_sub.txt
for name in check_identity check_extra fixed_rounds; do
    "$CXX" -O3 -std=c++20 -pthread "$exp/$name.cpp" -o "$dir/$name"
done
"$dir/check_identity"
"$dir/check_extra" 0 11 21 31 35 51 101 151 201 301
"$dir/check_extra" 500 5 7 9 11 13 15 17 31 35 51
"$py" "$exp/symbolic_geometry.py"
"$py" "$exp/motifs.py" --verify
"$py" "$exp/local_menus.py"
"$py" "$exp/fixed_d5.py"
"$dir/fixed_rounds"
"$py" "$exp/check_mixed.py" --stim
"$py" "$exp/check_memory.py" --max-distance 9
"$py" "$exp/compare_patterns.py" --out "patterns-$SLURM_JOB_ID.json"
date -u
