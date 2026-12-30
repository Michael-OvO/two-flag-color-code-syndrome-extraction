#!/bin/bash
# Independent sparse search with a negative control at every distance.
#SBATCH --job-name=tf-sparse
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=00:12:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/tf-sp.XXXXXXXX")
trap 'rm -f "$dir/sparse"; rmdir "$dir"' EXIT
hostname
date -u
grep -m1 'model name' /proc/cpuinfo
"${CXX:-g++}" --version
sha256sum twoflag/cpp/frontier_dd.hpp experiments/sweep/sparse.cpp
"${CXX:-g++}" -std=c++20 -O3 -march=native -DMAX_DISTANCE=19 -Itwoflag/cpp -o "$dir/sparse" experiments/sweep/sparse.cpp
for d in 5 7 9 11 13 15 17 19; do
    "$dir/sparse" "$d"
done
for d in 9 11 13 15 17 19; do
    "$dir/sparse" "$d" uniform
done
