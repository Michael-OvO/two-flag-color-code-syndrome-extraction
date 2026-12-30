#!/bin/bash
# Independent checks of exact individual prices, symbolic width and sparse algorithms.
#SBATCH --job-name=tf-methods
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=4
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
dir=$(mktemp -d "$TMPDIR/tf-methods.XXXXXXXX")
trap 'rm -f "$dir"/{bounds,snapshot,fast,kdp11}; rmdir "$dir"' EXIT
hostname
date -u
"$py" -V
"$CXX" --version
sha256sum twoflag/cpp/*.{cpp,hpp} twoflag/{cppcore,linear_witness,sparse_check}.py \
    "$exp"/{audit_bounds.cpp,strip_review/snapshot.cpp,strip_review/verify_direct.py} \
    "$exp"/{exact_tracks,exact_width,constant_width,partial_query,direct_dd,toll_bounds,check_weights}.py \
    "$exp"/{check_separator,check_sparse_toy,sparse_separator,hybrid_weights,check_hybrid_weights}.py
flags=(-O3 -std=c++20 -pthread)
"$CXX" "${flags[@]}" "$exp/audit_bounds.cpp" -o "$dir/bounds"
"$CXX" "${flags[@]}" "$exp/strip_review/snapshot.cpp" -o "$dir/snapshot"
"$CXX" "${flags[@]}" twoflag/cpp/fast_sweep.cpp -o "$dir/fast"
"$CXX" "${flags[@]}" twoflag/cpp/kdp11.cpp -o "$dir/kdp11"
"$dir/bounds" 500 5 7 9 11 13
"$dir/bounds" 150 15 17 19 21
for program in toll_bounds check_separator check_sparse_toy; do
    "$py" "$exp/$program.py"
done
"$py" "$exp/check_hybrid_weights.py" --engine "$dir/fast"
"$py" "$exp/hybrid_weights.py" 7 34 06723145 --limit 0
"$py" "$exp/sparse_separator.py" 9 34 06723145
for program in exact_tracks constant_width exact_width; do
    "$py" "$exp/$program.py"
done
"$py" "$exp/strip_review/verify_direct.py" "$dir/snapshot" 7 9 11 13 15 17 19 21
"$py" "$exp/direct_dd.py" 10001 --item 0 0
"$py" "$exp/check_weights.py" "$dir/kdp11" --threads "$SLURM_CPUS_PER_TASK"
date -u
