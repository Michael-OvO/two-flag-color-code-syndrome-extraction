#!/bin/bash
# Reproduce the concatenated Steane [[49,1,9]] circuit-level curve of
# Pato-Tansuwannont-Brown 2024 around its pseudothreshold (1.64e-3):
# single flag, iti noise without idles, ZX two-tailed time decoder, LUT + MIM.
# Shots per point are sized for about 1,000 logical errors from the paper's own
# p_L values; note that online_decode's -n is shots PER THREAD.
# Needs stl2.dat in baseline/ (hpc/baseline_genconf.sbatch) and ~/proj/cs-venv.
#
# Submit from ~/proj/tf:  sbatch hpc/baseline_repro_curve.sbatch
#SBATCH --job-name=repro-curve
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=16
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/work/jw927/repro-curve-%j.log

set -euo pipefail
cd "$HOME/proj/tf/baseline"
T=$SLURM_CPUS_PER_TASK
OUT=/work/jw927/repro-curve
mkdir -p "$OUT"
echo "== $(date) on $(hostname), commit $(git rev-parse --short HEAD), $T threads"

# p : shots per thread (16 threads)
for spec in 0.0010:500000 0.00126:190000 0.0016:100000 0.0020:32000 \
            0.0025:13000 0.0032:7000 0.0040:4000; do
  P=${spec%%:*}; N=${spec##*:}
  "$HOME/proj/cs-venv/bin/python" -m concatenated_steane.main -code steane_l2 \
    -ancilla single_flag -job_type online -prob "$P" -noise_model iti \
    -separate_measure_reset true > "$OUT/stl2_p$P.json"
  start=$(date +%s)
  build/online_decode --in "$OUT/stl2_p$P.json" -p "$P" -o "$OUT/p${P}_" -n "$N" \
    -c steane_l2 -a twotail_twopart.zx.delta_no_flags.exit_early --mim \
    -j "$T" --max_errors 100000000 > "$OUT/p$P.stdout" 2>&1
  echo "== p=$P shots/thread=$N wall=$(( $(date +%s) - start ))s"
done

echo "== summary (p, errors, shots, p_L, avg rounds)"
for f in "$OUT"/p*_*.csv; do tail -n +2 "$f"; done | awk -F';' '
  { e[$3]+=$1; n[$3]+=$2; r[$3]+=$4 }
  END { for (p in e) printf "%s %d %d %.4e %.3f\n", p, e[p], n[p], e[p]/n[p], r[p]/n[p] }' | sort -g
echo "== $(date) done"
