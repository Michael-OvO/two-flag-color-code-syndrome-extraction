#!/bin/bash
# Prepare directories and print the exact sbatch command for a 400-way D5 run.
#
# Usage:
#   bash scripts/slurm_prepare_d5_allrows_400.sh /hpc/group/.../concatenated_steane-main

set -euo pipefail

PROJECT_DIR=${1:-"$(pwd)"}
RUN_DIR=${RUN_DIR:-"${PROJECT_DIR}/tmp/d5_all_rows_p0003"}
INPUT_CSV=${INPUT_CSV:-"${PROJECT_DIR}/d5_distance5_configs.csv"}
PYTHON_BIN=${PYTHON_BIN:-"python"}
P_VALUE=${P_VALUE:-0.0003}
NSHOTS=${NSHOTS:-100000}
MAX_ERRORS=${MAX_ERRORS:-100}
TOTAL_ARRAY_JOBS=${TOTAL_ARRAY_JOBS:-400}
VENV_ACTIVATE=${VENV_ACTIVATE:-"$HOME/.virtualenvs/flag_qubits/bin/activate"}

mkdir -p "${RUN_DIR}/results" "${RUN_DIR}/shards" "${RUN_DIR}/logs"

TOTAL_ROWS=$(( $(wc -l < "${INPUT_CSV}") - 1 ))
if [ "${TOTAL_ROWS}" -le 0 ]; then
  echo "ERROR: empty input CSV: ${INPUT_CSV}"
  exit 1
fi
CHUNK_SIZE=$(( (TOTAL_ROWS + TOTAL_ARRAY_JOBS - 1) / TOTAL_ARRAY_JOBS ))

echo "Prepared run directory: ${RUN_DIR}"
echo "Input CSV rows: ${TOTAL_ROWS}"
echo "Array jobs: ${TOTAL_ARRAY_JOBS}"
echo "Approx rows/job: ${CHUNK_SIZE}"
echo "p=${P_VALUE}, nshots=${NSHOTS}, max_errors=${MAX_ERRORS}"
echo ""

echo "Submit with:"
echo "sbatch \\"
echo "  --output=${RUN_DIR}/logs/d5all_%A_%a.out \\"
echo "  --error=${RUN_DIR}/logs/d5all_%A_%a.err \\"
echo "  --export=PROJECT_DIR=${PROJECT_DIR},INPUT_CSV=${INPUT_CSV},OUTPUT_DIR=${RUN_DIR},P_VALUE=${P_VALUE},NSHOTS=${NSHOTS},MAX_ERRORS=${MAX_ERRORS},TOTAL_ARRAY_JOBS=${TOTAL_ARRAY_JOBS},VENV_ACTIVATE=${VENV_ACTIVATE} \\"
echo "  --array=0-$((TOTAL_ARRAY_JOBS - 1)) \\"
echo "  ${PROJECT_DIR}/scripts/slurm_d5_allrows_400.sh"
echo ""
echo "After jobs complete, run:"
echo "${PYTHON_BIN} -m stim_analysis.monte_carlo collect --results-dir ${RUN_DIR}/results -o ${RUN_DIR}/summary_raw.csv"
echo "${PYTHON_BIN} ${PROJECT_DIR}/scripts/plot_d5_sorted_schedules.py --summary-csv ${RUN_DIR}/summary_raw.csv --config-csv ${INPUT_CSV} --output-csv ${RUN_DIR}/summary_sorted_with_schedules.csv --output-png ${RUN_DIR}/d5_p0003_all_sorted.png --x-axis rank --title 'D5 all configs at p=${P_VALUE} (sorted by logical error rate)'"
