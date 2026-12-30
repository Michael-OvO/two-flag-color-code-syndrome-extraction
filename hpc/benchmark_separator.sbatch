#!/bin/bash
# Independent geometric cuts. Each run sets a fixed cap on cache bits.
#SBATCH --job-name=tf-separator
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=3G
#SBATCH --time=00:12:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/tf-sep.XXXXXXXX")
trap 'rm -f "$dir/sep"; rmdir "$dir"' EXIT
hostname
date -u
grep -m1 'model name' /proc/cpuinfo
"${CXX:-g++}" --version
sha256sum twoflag/cpp/frontier_dd.hpp experiments/sweep/separator.cpp
"${CXX:-g++}" -std=c++20 -O3 -Itwoflag/cpp -o "$dir/sep" experiments/sweep/separator.cpp
for test in normal ctrl; do
    "$dir/sep" 5 "$test" 6 2 wide
    "$dir/sep" 7 "$test" 8 2 wide
    "$dir/sep" 9 "$test" 8 1
    "$dir/sep" 11 "$test" 12 20
    "$dir/sep" 13 "$test" 12 20
    "$dir/sep" 15 "$test" 14 24
    "$dir/sep" 17 "$test" 16 96
    "$dir/sep" 19 "$test" 19 96
    "$dir/sep" 21 "$test" 21 96
    "$dir/sep" 23 "$test" 23 128
    "$dir/sep" 25 "$test" 25 128
    "$dir/sep" 27 "$test" 27 128
done
