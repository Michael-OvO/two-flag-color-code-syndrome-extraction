#!/bin/bash
# Generate Balint's lookup tables (hack/genconf: stl2.dat for the concatenated
# Steane code, tccd9.dat for the 6.6.6 d = 9 code) on DCC, then rerun the
# test that needs tccd9.dat. Run hpc/baseline_tests.sbatch first (it builds).
#
# Submit from ~/proj/tf:  sbatch hpc/baseline_genconf.sbatch
#SBATCH --job-name=baseline-genconf
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/work/jw927/baseline-genconf-%j.log

set -euo pipefail
export PATH="$HOME/proj/tf-venv/bin:$PATH"
cd "$HOME/proj/tf/baseline"

echo "== $(date) on $(hostname), commit $(git rev-parse --short HEAD)"
cmake --build build --target lookup_tables -j "${SLURM_CPUS_PER_TASK:-4}"

echo "== $(date) generating tables"
# hack/genconf = hack/run lookup_tables, then copy both tables into build/.
# (DCC has no /usr/bin/time; elapsed time is in the timestamps, memory in sacct MaxRSS.)
stdbuf -oL hack/genconf 2>&1 | tr '\r' '\n' \
  | grep --line-buffered -v -E 'ETA: [0-9:]+ *$'
ls -la stl2.dat tccd9.dat build/stl2.dat build/tccd9.dat

echo "== $(date) rerunning the MIM test"
cd build
export STEANE_CONF="../conf"
./steane_test --gtest_print_time=1 --gtest_filter='LutDecoderTests.*' 2>&1 \
  | grep -E '^\[ *(RUN|OK|FAILED|PASSED|=+) *\]|Failure' \
  || echo "== steane_test exited non-zero"
echo "== $(date) done"
