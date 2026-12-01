#!/bin/bash
# S10 smoke (TASKS.md): does the full multi-round protocol fail on <= 4 faults?
# online_decode -v (FaultCountingPauliFrameSimulatorDevice) counts every
# non-identity fault drawn in a shot. A logical error with at most 4 counted
# faults is printed as "WARNING: loss of distance!" with its frames and
# syndromes; the counted number is an upper bound on the fault weight, so such
# a shot is a genuine <= 4-fault failure. The process exits after 11 printed
# errors. The progress lines print the failure fraction per fault count.
#
# DIR holds p<P>.json and the table (488d9_*.dat or stl2.dat).
# Submit from ~/proj/tf:
#   sbatch --export=ALL,DIR=/work/jw927/s10/smoke/best,CODE=488_d9,P=0.0032 hpc/s10_smoke.sbatch
#SBATCH --job-name=s10-smoke
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=00:30:00
#SBATCH --output=/work/jw927/s10-smoke-%j.log

set -uo pipefail
: "${DIR:?}" "${CODE:?}" "${P:?}"
WALL=${WALL:-900}
B="$HOME/proj/tf/baseline/build/online_decode"
cd "$DIR"
echo "== $(date) on $(hostname): $DIR $CODE p=$P wall limit ${WALL}s"
EXTRA=()
[ "$CODE" = 488_d9 ] && EXTRA=(--lut_t 4)
timeout "$WALL" "$B" --in "p$P.json" -p "$P" -o "v_p${P}_" -n 1000000000 \
  -c "$CODE" "${EXTRA[@]}" -a twotail_twopart.zx.delta_no_flags.exit_early --mim \
  -v -j "$SLURM_CPUS_PER_TASK" --max_errors 100000000 > "v_p${P}.stdout" 2>&1
echo "== exit=$?"
echo "== loss-of-distance events: $(grep -c 'loss of distance' "v_p${P}.stdout")"
grep -B2 -A12 'Logical error rate per fault' "v_p${P}.stdout" | tail -30
grep -A40 -m3 'Number of faults' "v_p${P}.stdout" | head -60
