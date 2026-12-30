#!/bin/bash
# Exhaustive comparison of suffix tests and certified lists on one CPU.
#SBATCH --job-name=tf-minimal
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:08:00
#SBATCH --output=%x-%j.log
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
exp=experiments/sweep
export CXX="${CXX:-g++}" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export TMPDIR="${SLURM_TMPDIR:-/tmp}"
py=${PYTHON:-.venv/bin/python}
out=$(mktemp -d "$TMPDIR/tf-minimal.XXXXXXXX")
trap 'rm -f "$out"/audit/{common_witnesses.tsv,d{5,7,9}_{masks.tsv,witnesses.tsv,valid.txt}}; rmdir "$out/audit" "$out"' EXIT
hostname
date -u
"$py" -V
"$CXX" -dumpfullversion
sha256sum "$exp"/{run_21.py,verify_21.py,twentyone.cpp,results/common_witnesses.tsv} \
          hpc/audit_minimal.sbatch certify/results/{certificate_summary.json,d{5,7,9}_valid.txt.gz}
"$py" -OO "$exp/run_21.py" "$out/audit"
cmp "$exp/results/common_witnesses.tsv" "$out/audit/common_witnesses.tsv"
echo "Common isolated witnesses match"
date -u
