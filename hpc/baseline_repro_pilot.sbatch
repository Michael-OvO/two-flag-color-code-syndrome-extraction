#!/bin/bash
# Pilot for reproducing the concatenated Steane circuit-level curve
# (Pato-Tansuwannont-Brown 2024): builds online_decode and times a fixed
# number of shots at p = 1.6e-3, with the paper's protocol
# (single flag, iti noise, ZX two-tailed time decoder, LUT + MIM).
# Needs stl2.dat in baseline/ (hpc/baseline_genconf.sbatch) and ~/proj/cs-venv.
#
# Submit from ~/proj/tf:  sbatch hpc/baseline_repro_pilot.sbatch
#SBATCH --job-name=repro-pilot
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/work/jw927/repro-pilot-%j.log

set -euo pipefail
export PATH="$HOME/proj/tf-venv/bin:$PATH"
cd "$HOME/proj/tf/baseline"
P=0.0016
SHOTS=${SHOTS:-200000}
OUT=/work/jw927/repro-pilot
mkdir -p "$OUT"

echo "== $(date) on $(hostname), commit $(git rev-parse --short HEAD)"
cmake --build build --target online_decode -j "$SLURM_CPUS_PER_TASK"

"$HOME/proj/cs-venv/bin/python" -m concatenated_steane.main -code steane_l2 \
  -ancilla single_flag -job_type online -prob $P -noise_model iti \
  -separate_measure_reset true > "$OUT/stl2_p$P.json"

echo "== $(date) decoding $SHOTS shots at p=$P on $SLURM_CPUS_PER_TASK threads"
start=$(date +%s)
build/online_decode --in "$OUT/stl2_p$P.json" -p $P -o "$OUT/pilot" -n $SHOTS \
  -c steane_l2 -a twotail_twopart.zx.delta_no_flags.exit_early --mim \
  -j "$SLURM_CPUS_PER_TASK" --max_errors 1000000 2>&1 | tr '\r' '\n' | grep -v -E 'ETA' | tail -20
end=$(date +%s)
echo "== wall seconds: $((end - start))"
cat "$OUT"/pilot*.csv
