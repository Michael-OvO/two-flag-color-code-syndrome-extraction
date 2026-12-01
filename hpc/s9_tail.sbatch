#!/bin/bash
# S9 low-p tail (TASKS.md): one array task = one chunk of shots for one
# (schedule or code, p). Rows of /work/jw927/s9/tail/tasks.txt:
#   DIR CODE P SHOTS_PER_THREAD LUT_T
# DIR holds p<P>.json and the lookup table (488d9_*.dat, or a stl2.dat link).
# Seeds come from stim::externally_seeded_rng (random_device), so chunks are
# independent; add up the CSVs. Same protocol as S8 (iti, twotail_twopart,
# LUT + MIM 3).
#
# Submit from ~/proj/tf:
#   sbatch --array=1-$(wc -l < /work/jw927/s9/tail/tasks.txt) hpc/s9_tail.sbatch
#SBATCH --job-name=s9-tail
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=04:00:00
#SBATCH --output=/work/jw927/s9-tail-%A_%a.log
# TASKS overrides the task list (S10 reruns: TASKS=/work/jw927/s10/tail/tasks.txt).

set -uo pipefail
read -r DIR CODE P N LUT_T < <(sed -n "${SLURM_ARRAY_TASK_ID}p" "${TASKS:-/work/jw927/s9/tail/tasks.txt}")
B="$HOME/proj/tf/baseline/build/online_decode"
cd "$DIR"
echo "== $(date) on $(hostname): $DIR $CODE p=$P shots/thread=$N lut_t=$LUT_T"
EXTRA=()
[ "$CODE" = 488_d9 ] && EXTRA=(--lut_t "$LUT_T")
start=$(date +%s)
"$B" --in "p$P.json" -p "$P" -o "tail_p${P}_t${SLURM_ARRAY_TASK_ID}_" -n "$N" \
  -c "$CODE" "${EXTRA[@]}" -a twotail_twopart.zx.delta_no_flags.exit_early --mim \
  -j "$SLURM_CPUS_PER_TASK" --max_errors 100000000 \
  > "tail_p${P}_t${SLURM_ARRAY_TASK_ID}.stdout" 2>&1
echo "== exit=$? wall=$(( $(date +%s) - start ))s"
tail -q -n +2 tail_p${P}_t${SLURM_ARRAY_TASK_ID}_*.csv | awk -F';' \
  '{e+=$1; n+=$2} END {printf "errors %d shots %d p_L %.4e\n", e, n, e/n}'
