#!/bin/bash
# Prepare full-run manifest for d5_distance5_configs.csv at p=0.0003 and print
# the exact sbatch command for 400-way sharding.
#
# Usage:
#   bash scripts/slurm_prepare_d5_allrows_400.sh /hpc/group/.../concatenated_steane-main

set -euo pipefail

PROJECT_DIR=${1:-"$(pwd)"}
RUN_DIR=${RUN_DIR:-"${PROJECT_DIR}/tmp/d5_all_rows_p0003"}
INPUT_CSV=${INPUT_CSV:-"${PROJECT_DIR}/d5_distance5_configs.csv"}
PYTHON_BIN=${PYTHON_BIN:-"python"}

mkdir -p "${RUN_DIR}/results"

"${PYTHON_BIN}" -m stim_analysis.monte_carlo batch \
  -i "${INPUT_CSV}" \
  --error-rates 0.0003 \
  --output-dir "${RUN_DIR}" \
  --batch-size 500 \
  -n 100000 \
  -s 100

echo ""
echo "Manifest ready at: ${RUN_DIR}/manifest.csv"
echo "Submit with:"
echo "sbatch --export=MANIFEST=${RUN_DIR}/manifest.csv,PROJECT_DIR=${PROJECT_DIR},TOTAL_ARRAY_JOBS=400 --array=0-399 ${PROJECT_DIR}/scripts/slurm_d5_allrows_400.sh"
echo ""
echo "After jobs complete, run:"
echo "${PYTHON_BIN} -m stim_analysis.monte_carlo collect --results-dir ${RUN_DIR}/results -o ${RUN_DIR}/summary_raw.csv"
echo "${PYTHON_BIN} ${PROJECT_DIR}/scripts/plot_d5_sorted_schedules.py --summary-csv ${RUN_DIR}/summary_raw.csv --config-csv ${INPUT_CSV} --output-csv ${RUN_DIR}/summary_sorted_with_schedules.csv --output-png ${RUN_DIR}/d5_p0003_all_sorted.png --x-axis rank --title 'D5 all configs at p=0.0003 (sorted by logical error rate)'"
