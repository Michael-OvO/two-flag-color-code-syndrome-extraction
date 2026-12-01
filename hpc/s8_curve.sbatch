#!/bin/bash
# S8 curve (TASKS.md): logical error rate of one D9 two-flag schedule on the
# p grid of the concatenated Steane reproduction (hpc/baseline_repro_curve.sbatch),
# same time decoder, MIM radius 3, iti noise, no idle noise. Each point stops
# at about 1,000 logical errors (max_errors is per thread).
#
# Schemas: /work/jw927/s8/curve/<NAME>/p<P>.json, from
#   experiments/488_vs_steane/schema488.py --placement .. --pi .. -p <P>
# Submit from ~/proj/tf:  sbatch --export=ALL,NAME=<placement>_<pi> hpc/s8_curve.sbatch
# An invalid control has no conflict-free t = 4 table: add LUT_T=3.
# ROOT overrides the parent directory (S10 reruns: ROOT=/work/jw927/s10/curve).
#SBATCH --job-name=s8-curve
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=08:00:00
#SBATCH --output=/work/jw927/s8-curve-%j.log

set -uo pipefail
: "${NAME:?set NAME=<placement>_<pi>}"
T=$SLURM_CPUS_PER_TASK
LUT_T=${LUT_T:-4}
B="$HOME/proj/tf/baseline/build"
DIR=${ROOT:-/work/jw927/s8/curve}/$NAME
cd "$DIR"
echo "== $(date) on $(hostname), $NAME, $T threads, lut t=$LUT_T"
# the table, once (online_decode reads 488d9_<placement>_<pi>.dat from cwd)
ls 488d9_*.dat > /dev/null 2>&1 || "$B/lut488" --in p0.0010.json --t "$LUT_T" | grep -E "RESULT|wrote"

PER_THREAD_ERRORS=$(( (1000 + T - 1) / T ))
for P in 0.0010 0.00126 0.0016 0.0020 0.0025 0.0032 0.0040; do
  start=$(date +%s)
  "$B/online_decode" --in "p$P.json" -p "$P" -o "out_p${P}_" -n 100000000 \
    -c 488_d9 --lut_t "$LUT_T" -a twotail_twopart.zx.delta_no_flags.exit_early --mim \
    -j "$T" --max_errors "$PER_THREAD_ERRORS" > "p$P.stdout" 2>&1
  echo "== p=$P exit=$? wall=$(( $(date +%s) - start ))s"
done

echo "== summary (p, errors, shots, p_L, avg rounds)"
for f in out_p*_*.csv; do tail -n +2 "$f"; done | awk -F';' '
  { e[$3]+=$1; n[$3]+=$2; r[$3]+=$4 }
  END { for (p in e) printf "%s %d %d %.4e %.3f\n", p, e[p], n[p], e[p]/n[p], r[p]/n[p] }' | sort -g
echo "== $(date) done"
