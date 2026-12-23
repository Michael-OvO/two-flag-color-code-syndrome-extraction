#!/bin/bash
# Negative control for the d = 11 certificate (R3 audit, item 3): the 3,072 schedules of V7 \ V9 must
# fail at d = 11 by exactly 10 faults under both methods (W = 10 -> BAD of size 10), and pass at W = 9.
# certcheck 2.1 (certcheck.cpp ca206baa...1257), built fresh here.
#SBATCH --job-name=d11-negctl
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=16
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/work/jw927/d11-negctl/negctl-%j.log
set -u
cd ~/twoflag-d11
OUT=/work/jw927/d11-negctl
g++ -std=c++20 -O3 -o $OUT/certcheck certify/certcheck.cpp || exit 1
sha256sum certify/certcheck.cpp $OUT/certcheck $OUT/v7_minus_v9.txt
$OUT/certcheck --self-test
run() { # method weight tag
  echo "== $3 $(date +%T)"
  /usr/bin/env bash -c "time $OUT/certcheck --distance 11 --threads 16 --method $1 --max-weight $2 --check-list $OUT/v7_minus_v9.txt > $OUT/$3.txt 2> $OUT/$3.err"
  echo "rc=$? lines=$(wc -l < $OUT/$3.txt)"; tail -1 $OUT/$3.err
  awk '{print $3, NF-3}' $OUT/$3.txt | sort | uniq -c
}
run block 10 block_w10
run block 9 block_w9
run mitm 10 mitm_w10
echo "== done $(date)"
