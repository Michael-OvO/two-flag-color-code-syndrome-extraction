#!/bin/bash
# Pure Python proof checks need Python 3.11+. The independent strip review also needs NumPy.
#SBATCH --job-name=tf-audit
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:35:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python_bin=${PYTHON:-.venv/bin/python}
cpp=${CXX:-g++}
dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/tf-audit.XXXXXXXX")
trap 'rm -f "$dir"/{audit_tables,check_random,audit_prices,audit_bound,kdp11}; rmdir "$dir"' EXIT
exp=experiments/sweep
hostname
date -u
"$python_bin" -V
"$cpp" --version
sha256sum twoflag/cpp/*.{hpp,cpp} \
    "$exp"/{audit_tables,audit_prices,audit_bound,check_random}.cpp \
    "$exp"/{audit_chain,anchors,all_d_certificate,exact_tracks,check_strips,check_plan,check_profiles,strip_review/check_strip}.py
for name in audit_tables check_random audit_prices audit_bound; do
    "$cpp" -O3 -std=c++20 -pthread "$exp/$name.cpp" -o "$dir/$name"
    if [[ $name != audit_bound ]]; then "$dir/$name"; fi
done
"$cpp" -O3 -std=c++20 -pthread twoflag/cpp/kdp11.cpp -o "$dir/kdp11"
"$python_bin" "$exp/check_profiles.py" "$dir/kdp11"
"$python_bin" "$exp/audit_chain.py"
"$python_bin" "$exp/anchors.py" 51
"$python_bin" "$exp/exact_tracks.py"
"$python_bin" "$exp/strip_review/check_strip.py"
"$python_bin" "$exp/check_strips.py" "$dir/audit_bound" 7 9 11 13 17 21 31 33 35 51 61 81 101
# The archived Python plan generator is the slowest part of this check.
"$python_bin" "$exp/check_plan.py" "$dir/audit_bound" $(seq 5 2 61) 81 101
date -u
