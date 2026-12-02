#!/bin/bash
# Frontier DP (experiments/beyond_d9/scripts/ft1.cpp) for SUB(D_d): d=17 regression (expect 17),
# d=19 sub (expect 19 if Conjecture SUB holds at 19), d=19 control with one toll lowered (expect 18).
# Plans from export_plan.py with closed-form type tables T0..T3 (equal to the computed-profile T.npy).
# 1 byte per state, two arrays: d=19 has 2^36 states -> ~128 GB peak.
#SBATCH --job-name=d19-frontier
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=16
#SBATCH --mem=160G
#SBATCH --time=05:00:00
#SBATCH --output=/work/jw927/d19/d19-frontier-%j.log
set -u
cd ~/twoflag-d19
g++ -std=c++20 -O3 -pthread -o ft1 ft1.cpp || exit 1
sha256sum ft1.cpp plan_*.txt
for p in plan_17_sub plan_19_sub plan_19_ctrl; do
  echo "== $p $(date)"
  /usr/bin/env bash -c "time ./ft1 $p.txt 16"
done
echo "== done $(date)"
