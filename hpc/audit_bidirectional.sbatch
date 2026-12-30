#!/bin/bash
# Check the independent two-ended implementation on identical inputs.
#SBATCH --job-name=tf-bidir
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
dir=$(mktemp -d "${SLURM_TMPDIR:-/tmp}/tf-bidir.XXXXXXXX")
trap 'rm -f "$dir/bidir"; rmdir "$dir"' EXIT
hostname
date -u
grep -m1 'model name' /proc/cpuinfo
"${CXX:-g++}" --version
sha256sum twoflag/cpp/{frontier_dd,row_frontier}.hpp experiments/sweep/{bidirectional.hpp,audit_bidirectional.cpp}
"${CXX:-g++}" -O3 -std=c++20 -o "$dir/bidir" experiments/sweep/audit_bidirectional.cpp
for mode in minimal sub all; do
    for d in 5 7 9 11 13 31 35 51 101; do
        for test in normal ctrl; do
            "$dir/bidir" "$d" "$mode" "$test" audit
        done
    done
    for d in 5 7 9 11; do
        count=100
        if [[ "$d" == 11 ]]; then count=10; fi
        "$dir/bidir" "$d" "$mode" normal random "$count"
    done
    for d in 101 201 501; do
        # Repeat in both orders. Check the reconstructed distance on every run.
        for action in rows solve solve rows rows solve; do
            "$dir/bidir" "$d" "$mode" ctrl "$action"
        done
    done
done
for d in 1001 2001; do
    for test in normal ctrl; do
        "$dir/bidir" "$d" minimal "$test" solve
        "$dir/bidir" "$d" minimal "$test" rows
    done
done
date -u
