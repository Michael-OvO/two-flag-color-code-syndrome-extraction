#!/bin/bash
# Build the default D5 shortlist and print the tuned SLURM submit command.

set -euo pipefail

PROJECT_DIR=${1:-"$(pwd)"}
PYTHON_BIN=${PYTHON_BIN:-"python"}
SUMMARY_CSV=${SUMMARY_CSV:-"${PROJECT_DIR}/tmp/d5_all_rows_p0003/summary_raw_fast.csv"}
CONFIG_CSV=${CONFIG_CSV:-"${PROJECT_DIR}/d5_distance5_configs.csv"}
SHORTLIST_CONFIG_CSV=${SHORTLIST_CONFIG_CSV:-"${PROJECT_DIR}/tmp/d5_shortlist_7600_configs.csv"}
SHORTLIST_REPORT_CSV=${SHORTLIST_REPORT_CSV:-"${PROJECT_DIR}/tmp/d5_shortlist_7600_report.csv"}
RUN_DIR=${RUN_DIR:-"${PROJECT_DIR}/tmp/d5_shortlist_7600_p0003_10M_1000"}

TARGET_COUNT=${TARGET_COUNT:-7600}
FULL_KEEP_THRESHOLD=${FULL_KEEP_THRESHOLD:-500}
BASE_MIN_PER_CLASS=${BASE_MIN_PER_CLASS:-50}
WEIGHTING=${WEIGHTING:-sqrt}
SEED=${SEED:-20260305}

ACCOUNT=${ACCOUNT:-brownlab}
PARTITION=${PARTITION:-common}
QOS=${QOS:-normal}
MEM_PER_TASK=${MEM_PER_TASK:-2G}
TOTAL_ARRAY_JOBS=${TOTAL_ARRAY_JOBS:-200}
MAX_PARALLEL=${MAX_PARALLEL:-200}
PARTITION_MODE=${PARTITION_MODE:-strided}
RESULT_LAYOUT=${RESULT_LAYOUT:-sharded}
P_VALUE=${P_VALUE:-0.0003}
NSHOTS=${NSHOTS:-10000000}
MAX_ERRORS=${MAX_ERRORS:-1000}
VENV_ACTIVATE=${VENV_ACTIVATE:-"$HOME/.virtualenvs/flag_qubits/bin/activate"}

"${PYTHON_BIN}" "${PROJECT_DIR}/scripts/build_d5_class_shortlist.py" \
  --summary-csv "${SUMMARY_CSV}" \
  --config-csv "${CONFIG_CSV}" \
  --output-config-csv "${SHORTLIST_CONFIG_CSV}" \
  --output-report-csv "${SHORTLIST_REPORT_CSV}" \
  --target-count "${TARGET_COUNT}" \
  --full-keep-threshold "${FULL_KEEP_THRESHOLD}" \
  --base-min-per-class "${BASE_MIN_PER_CLASS}" \
  --weighting "${WEIGHTING}" \
  --seed "${SEED}" \
  --strict-default-targets

echo ""
echo "Shortlist ready:"
echo "  config_csv: ${SHORTLIST_CONFIG_CSV}"
echo "  report_csv: ${SHORTLIST_REPORT_CSV}"
echo ""

ACCOUNT="${ACCOUNT}" \
PARTITION="${PARTITION}" \
QOS="${QOS}" \
MEM_PER_TASK="${MEM_PER_TASK}" \
RUN_DIR="${RUN_DIR}" \
INPUT_CSV="${SHORTLIST_CONFIG_CSV}" \
PYTHON_BIN="${PYTHON_BIN}" \
P_VALUE="${P_VALUE}" \
NSHOTS="${NSHOTS}" \
MAX_ERRORS="${MAX_ERRORS}" \
TOTAL_ARRAY_JOBS="${TOTAL_ARRAY_JOBS}" \
MAX_PARALLEL="${MAX_PARALLEL}" \
PARTITION_MODE="${PARTITION_MODE}" \
RESULT_LAYOUT="${RESULT_LAYOUT}" \
VENV_ACTIVATE="${VENV_ACTIVATE}" \
  bash "${PROJECT_DIR}/scripts/slurm_prepare_d5_allrows_400.sh" "${PROJECT_DIR}"
