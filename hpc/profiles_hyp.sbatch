#!/bin/bash
# Block savings profiles of D_d computed directly (experiments/beyond_d9/scripts/profiles_check.py, hypotenuse
# qubit order), against the closed-form types used in the frontier-DP plans. d = 17, 19 regression (earlier
# index-order run: 0 mismatches), then d = 21..33. Expect "mismatches 0" at every d.
#SBATCH --job-name=profiles-hyp
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=16
#SBATCH --mem=48G
#SBATCH --time=08:00:00
#SBATCH --output=/work/jw927/hypdp/profiles-hyp-%j.log
set -u
cd ~/twoflag-profiles
sha256sum *.py
/usr/bin/python3 make_types.py && sha256sum T.npy
for d in 17 19 21 23 25 27 29 31 33; do
  /usr/bin/env bash -c "time /usr/bin/python3 profiles_check.py $d 16 hyp"
done
echo "== done $(date)"
