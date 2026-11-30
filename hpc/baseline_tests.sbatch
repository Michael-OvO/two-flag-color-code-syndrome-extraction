#!/bin/bash
# Build Balint's baseline (baseline/) and run its C++ test suite on DCC.
# Needs the four Zenodo config files in baseline/conf and baseline/test_data
# (gitignored, copied by hand), and cmake/ninja in ~/proj/tf-venv.
#
# Submit from ~/proj/tf:  sbatch hpc/baseline_tests.sbatch
#SBATCH --job-name=baseline-tests
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/work/jw927/baseline-tests-%j.log

set -euo pipefail
export PATH="$HOME/proj/tf-venv/bin:$PATH"
cd "$HOME/proj/tf/baseline"

echo "== $(date) on $(hostname), commit $(git rev-parse --short HEAD)"
cmake -S . -B build -G Ninja -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build --target steane_test -j "${SLURM_CPUS_PER_TASK:-8}"

echo "== $(date) build done, running tests"
cd build
export STEANE_CONF="../conf"
# Per-test timings, unbuffered, so a slow test shows up in the log as it runs.
stdbuf -oL -eL ./steane_test --gtest_print_time=1 2>&1 \
  | grep --line-buffered -E '^\[ *(RUN|OK|FAILED|PASSED|=+|-+) *\]|Failure|error|Expected|Which is' \
  || echo "== steane_test exited non-zero (see failures above)"
echo "== $(date) done"
