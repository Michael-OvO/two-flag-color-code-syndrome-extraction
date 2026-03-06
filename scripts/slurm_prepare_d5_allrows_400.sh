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
NSHOTS=${NSHOTS:-10000000}
MAX_ERRORS=${MAX_ERRORS:-1000}
TOTAL_ARRAY_JOBS=${TOTAL_ARRAY_JOBS:-400}
MAX_PARALLEL=${MAX_PARALLEL:-$TOTAL_ARRAY_JOBS}
PARTITION_MODE=${PARTITION_MODE:-strided}
RESULT_LAYOUT=${RESULT_LAYOUT:-sharded}
ACCOUNT=${ACCOUNT:-}
PARTITION=${PARTITION:-}
QOS=${QOS:-}
MEM_PER_TASK=${MEM_PER_TASK:-}
VENV_ACTIVATE=${VENV_ACTIVATE:-"$HOME/.virtualenvs/flag_qubits/bin/activate"}

mkdir -p "${RUN_DIR}/results" "${RUN_DIR}/shards" "${RUN_DIR}/shard_summaries" "${RUN_DIR}/logs"

TOTAL_ROWS=$(( $(wc -l < "${INPUT_CSV}") - 1 ))
if [ "${TOTAL_ROWS}" -le 0 ]; then
  echo "ERROR: empty input CSV: ${INPUT_CSV}"
  exit 1
fi
CHUNK_SIZE=$(( (TOTAL_ROWS + TOTAL_ARRAY_JOBS - 1) / TOTAL_ARRAY_JOBS ))

echo "Prepared run directory: ${RUN_DIR}"
echo "Input CSV rows: ${TOTAL_ROWS}"
echo "Array jobs: ${TOTAL_ARRAY_JOBS}"
echo "Max parallel jobs: ${MAX_PARALLEL}"
echo "Approx rows/job: ${CHUNK_SIZE}"
echo "Partition mode: ${PARTITION_MODE}"
echo "Result layout: ${RESULT_LAYOUT}"
if [ -n "${ACCOUNT}" ]; then
  echo "Account: ${ACCOUNT}"
fi
if [ -n "${PARTITION}" ]; then
  echo "Partition: ${PARTITION}"
fi
if [ -n "${QOS}" ]; then
  echo "QOS: ${QOS}"
fi
if [ -n "${MEM_PER_TASK}" ]; then
  echo "Mem/task: ${MEM_PER_TASK}"
fi
echo "p=${P_VALUE}, nshots=${NSHOTS}, max_errors=${MAX_ERRORS}"
echo ""

echo "Submit with:"
echo "sbatch \\"
if [ -n "${ACCOUNT}" ]; then
  echo "  --account=${ACCOUNT} \\"
fi
if [ -n "${PARTITION}" ]; then
  echo "  --partition=${PARTITION} \\"
fi
if [ -n "${QOS}" ]; then
  echo "  --qos=${QOS} \\"
fi
if [ -n "${MEM_PER_TASK}" ]; then
  echo "  --mem=${MEM_PER_TASK} \\"
fi
echo "  --output=${RUN_DIR}/logs/d5all_%A_%a.out \\"
echo "  --error=${RUN_DIR}/logs/d5all_%A_%a.err \\"
echo "  --export=PROJECT_DIR=${PROJECT_DIR},INPUT_CSV=${INPUT_CSV},OUTPUT_DIR=${RUN_DIR},P_VALUE=${P_VALUE},NSHOTS=${NSHOTS},MAX_ERRORS=${MAX_ERRORS},TOTAL_ARRAY_JOBS=${TOTAL_ARRAY_JOBS},PARTITION_MODE=${PARTITION_MODE},RESULT_LAYOUT=${RESULT_LAYOUT},VENV_ACTIVATE=${VENV_ACTIVATE},PYTHON_BIN=${PYTHON_BIN} \\"
echo "  --array=0-$((TOTAL_ARRAY_JOBS - 1))%${MAX_PARALLEL} \\"
echo "  ${PROJECT_DIR}/scripts/slurm_d5_allrows_400.sh"
echo ""
echo "After jobs complete (fast path), run:"
echo "${PYTHON_BIN} ${PROJECT_DIR}/scripts/aggregate_d5_shard_summaries.py --summaries-dir ${RUN_DIR}/shard_summaries -o ${RUN_DIR}/summary_raw_fast.csv"
echo "${PYTHON_BIN} ${PROJECT_DIR}/scripts/plot_d5_sorted_schedules.py --summary-csv ${RUN_DIR}/summary_raw_fast.csv --config-csv ${INPUT_CSV} --output-csv ${RUN_DIR}/summary_sorted_with_schedules.csv --output-png ${RUN_DIR}/d5_p0003_all_sorted.png --x-axis rank --title 'D5 all configs at p=${P_VALUE} (sorted by logical error rate)'"
echo ""
echo "Fallback (slower):"
echo "${PYTHON_BIN} -m stim_analysis.monte_carlo collect --results-dir ${RUN_DIR}/results -o ${RUN_DIR}/summary_raw.csv"
echo "# NOTE: collect only scans a single directory. If RESULT_LAYOUT=sharded, use fast path above."
