#!/bin/bash
# Example: sbatch hpc/benchmark_bound.sbatch sub audit 5 7 9 11 13 15 17 19 21
#SBATCH --job-name=tf-bound
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:25:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
mode=$1
action=$2
shift 2
dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/tf-bound.XXXXXXXX")
trap 'rm -f "$dir/bound"; rmdir "$dir"' EXIT
hostname
date -u
grep -m1 'model name' /proc/cpuinfo
"${CXX:-g++}" --version
sha256sum twoflag/cpp/frontier_dd.hpp experiments/sweep/audit_bound.cpp
"${CXX:-g++}" -std=c++20 -O3 -o "$dir/bound" experiments/sweep/audit_bound.cpp
for d in "$@"; do
    "$dir/bound" "$d" "$mode" normal "$action"
    "$dir/bound" "$d" "$mode" ctrl "$action"
done
