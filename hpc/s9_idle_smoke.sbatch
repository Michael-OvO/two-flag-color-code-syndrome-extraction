#!/bin/bash
# S9 idle-noise smoke run: rough p_L for both codes with the baseline's sd
# (idle = p) and wi10 (idle = p/10) models, to place the p grid of the idle
# curves. Small runs (at most 4e5 shots or 200 errors per point).
#
# Submit from ~/proj/tf:  sbatch hpc/s9_idle_smoke.sbatch
#SBATCH --job-name=s9-idle-smoke
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=02:00:00
#SBATCH --output=/work/jw927/s9-idle-smoke-%j.log

set -uo pipefail
B="$HOME/proj/tf/baseline/build/online_decode"
T=$SLURM_CPUS_PER_TASK
for d in /work/jw927/s9/idle/*; do
  cd "$d"
  case "$(basename "$d")" in *steane) CODE=steane_l2;; *) CODE=488_d9;; esac
  for P in 0.0001 0.0003 0.0005 0.001; do
    start=$(date +%s)
    "$B" --in "p$P.json" -p "$P" -o "smoke_p${P}_" -n 100000 -c "$CODE" \
      -a twotail_twopart.zx.delta_no_flags.exit_early --mim -j "$T" \
      --max_errors 50 > "smoke_p$P.stdout" 2>&1
    r=$(tail -q -n +2 smoke_p${P}_*.csv | awk -F';' '{e+=$1; n+=$2; r+=$4} END {printf "errors %d shots %d p_L %.3e rounds %.2f", e, n, e/n, r/n}')
    echo "$(basename "$d") p=$P $r wall=$(( $(date +%s) - start ))s"
  done
done
echo "== $(date) done"
