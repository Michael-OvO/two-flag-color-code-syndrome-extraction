#!/bin/bash
# SUB(D_d) by the frontier DP with the hypotenuse order (experiments/beyond_d9/r5/frontier2.py plans, ft1.cpp):
# d = 17, 19 regression (expect 17, 19; controls 16, 18), then d = 21..31 (expect d, controls d-1).
# 2^(d+3) states, 1 byte each, two copies: d = 31 -> ~32 GB.
#SBATCH --job-name=hypdp-small
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=08:00:00
#SBATCH --output=/work/jw927/hypdp/hypdp-small-%j.log
set -u
cd ~/twoflag-hypdp
g++ -std=c++20 -O3 -pthread -o ft1 ft1.cpp || exit 1
sha256sum ft1.cpp
for d in 17 19 21 23 25 27 29 31; do for m in sub ctrl; do
  echo "== d=$d $m $(sha256sum plan_hyp_${d}_${m}.txt | cut -c1-16) $(date +%T)"
  /usr/bin/env bash -c "time ./ft1 plan_hyp_${d}_${m}.txt 16"
done; done
echo "== done $(date)"
