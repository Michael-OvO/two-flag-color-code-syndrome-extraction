#!/bin/bash
# S9 idle-noise curve: one code under the baseline's wi100 model (idle = p/100,
# fully serial circuit, as in concatenated_steane's Noise.WI), same decoder as
# S8. Each point stops at about 1,000 logical errors, or at 2e7 shots.
#
# DIR = /work/jw927/s9/idle/wi100_<name>, with p<P>.json and the table.
# Submit from ~/proj/tf:
#   sbatch --export=ALL,DIR=...,CODE=488_d9|steane_l2 hpc/s9_idle_curve.sbatch
#SBATCH --job-name=s9-idle
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=10:00:00
#SBATCH --output=/work/jw927/s9-idle-%j.log

set -uo pipefail
: "${DIR:?}" "${CODE:?}"
T=$SLURM_CPUS_PER_TASK
B="$HOME/proj/tf/baseline/build/online_decode"
cd "$DIR"
echo "== $(date) on $(hostname), $DIR $CODE, $T threads"
PER_THREAD_ERRORS=$(( (1000 + T - 1) / T ))
for P in 0.0016 0.00126 0.0010 0.0007 0.0005 0.00032 0.0002; do
  start=$(date +%s)
  "$B" --in "p$P.json" -p "$P" -o "out_p${P}_" -n $(( 20000000 / T )) -c "$CODE" \
    -a twotail_twopart.zx.delta_no_flags.exit_early --mim -j "$T" \
    --max_errors "$PER_THREAD_ERRORS" > "p$P.stdout" 2>&1
  echo "== p=$P exit=$? wall=$(( $(date +%s) - start ))s"
done
echo "== summary (p, errors, shots, p_L, avg rounds)"
for f in out_p*_*.csv; do tail -n +2 "$f"; done | awk -F';' '
  { e[$3]+=$1; n[$3]+=$2; r[$3]+=$4 }
  END { for (p in e) printf "%s %d %d %.4e %.3f\n", p, e[p], n[p], e[p]/n[p], r[p]/n[p] }' | sort -g
echo "== $(date) done"
