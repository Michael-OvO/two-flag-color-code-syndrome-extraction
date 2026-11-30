#!/bin/bash
# S7 gate (TASKS.md): build lut488 and online_decode with the two-flag 4.8.8
# support, then build the t = 4 lookup table for each test schema. Valid
# schedules must finish ("distinguishable"); the w* = 8 control must throw.
# Schemas in /work/jw927/s7/*.json come from experiments/488_vs_steane/schema488.py.
#
# Submit from ~/proj/tf:  sbatch hpc/s7_lut_gate.sbatch
#SBATCH --job-name=s7-lut-gate
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/work/jw927/s7-lut-gate-%j.log

set -uo pipefail
export PATH="$HOME/proj/tf-venv/bin:$PATH"
cd "$HOME/proj/tf/baseline"
echo "== $(date) on $(hostname)"
cmake -S . -B build -G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5 > /dev/null
cmake --build build --target lut488 online_decode -j "$SLURM_CPUS_PER_TASK" 2>&1 \
  | grep -E 'error|warning: unused|FAILED' || true
test -x build/lut488 || { echo "BUILD FAILED"; exit 1; }

cd /work/jw927/s7
for f in valid_a valid_b valid_c gap_w8; do
  echo "== $(date) $f"
  start=$(date +%s)
  "$HOME/proj/tf/baseline/build/lut488" --in $f.json 2>&1 | tr '\r' '\n' \
    | grep -E 'schedule|unique cols|entries|wrote|RESULT'
  echo "   exit=${PIPESTATUS[0]} wall=$(( $(date +%s) - start ))s"
done
ls -la /work/jw927/s7/*.dat
echo "== $(date) done"
