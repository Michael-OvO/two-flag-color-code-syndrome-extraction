#!/bin/bash
# Compare the same plans, with and without row batching, on one CPU.
#SBATCH --job-name=tf-rows
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=6G
#SBATCH --time=00:35:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/tf-rows.XXXXXXXX")
trap 'rm -f "$dir/rows"; rmdir "$dir"' EXIT
hostname
date -u
grep -m1 'model name' /proc/cpuinfo
"${CXX:-g++}" --version
sha256sum twoflag/cpp/{frontier_dd,row_frontier}.hpp experiments/sweep/audit_rows.cpp
"${CXX:-g++}" -O3 -std=c++20 -o "$dir/rows" experiments/sweep/audit_rows.cpp
"$dir/rows" 5 all ctrl fallback
for mode in minimal sub all; do
    for d in 5 7 9 11 13 31 35 51 101; do
        for test in normal ctrl; do
            "$dir/rows" "$d" "$mode" "$test" audit
        done
    done
    for d in 5 7 9 11; do
        count=100
        if [[ "$d" == 11 ]]; then count=10; fi
        "$dir/rows" "$d" "$mode" normal random "$count"
    done
done
for d in 5 7 9 11 13 17 21 31 33 35 51 101 201 301 501 751 1001 2001 3001 4001; do
    for test in normal ctrl; do
        "$dir/rows" "$d" minimal "$test" solve
        case "$d" in
            101|201|501|1001|2001) "$dir/rows" "$d" minimal "$test" legacy ;;
        esac
    done
done
date -u
