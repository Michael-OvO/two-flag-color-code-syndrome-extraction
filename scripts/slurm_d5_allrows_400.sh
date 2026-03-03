#!/bin/bash
#SBATCH --job-name=d5_allrows_p0003
#SBATCH --mem=6G
#SBATCH --time=72:00:00
#SBATCH --cpus-per-task=1
#SBATCH --array=0-399

# Run full d5_distance5_configs.csv Monte Carlo at p=0.0003 by sharding source
# CSV rows directly across 400 SLURM array jobs (no global manifest build).
#
# Required exports:
#   PROJECT_DIR=/abs/path/to/repo
# Optional exports:
#   INPUT_CSV=/abs/path/to/d5_distance5_configs.csv
#   OUTPUT_DIR=/abs/path/to/run_dir
#   P_VALUE=0.0003
#   PROJECT_DIR=/abs/path/to/repo
#   EXECUTABLE=/abs/path/to/build/d5_simulate
#   PYTHON_BIN=python
#   VENV_ACTIVATE=/path/to/venv/bin/activate
#   TIME_DECODER=twotail2.sfa.delta_flags.exit_early
#   THREADS=1
#   SEED=-1
#   NSHOTS=10000000
#   MAX_ERRORS=1000
#   TOTAL_ARRAY_JOBS=400
#   PARTITION_MODE=strided|contiguous
#   RESULT_LAYOUT=sharded|flat
#   PROGRESS_EVERY=100
#   KEEP_SHARD_FILES=0
#
# Example:
#   sbatch \
#     --export=PROJECT_DIR=/hpc/group/brownlab/jw927/proj/concatenated_steane-main,INPUT_CSV=/hpc/group/brownlab/jw927/proj/concatenated_steane-main/d5_distance5_configs.csv,OUTPUT_DIR=/hpc/group/brownlab/jw927/proj/concatenated_steane-main/tmp/d5_all_rows_p0003,TOTAL_ARRAY_JOBS=400 \
#     --array=0-399 \
#     scripts/slurm_d5_allrows_400.sh

set -euo pipefail

PROJECT_DIR=${PROJECT_DIR:-"/hpc/group/brownlab/jw927/proj/concatenated_steane-main"}
INPUT_CSV=${INPUT_CSV:-"${PROJECT_DIR}/d5_distance5_configs.csv"}
OUTPUT_DIR=${OUTPUT_DIR:-"${PROJECT_DIR}/tmp/d5_all_rows_p0003"}
RESULTS_DIR=${OUTPUT_DIR}/results
SHARDS_DIR=${OUTPUT_DIR}/shards
SHARD_SUMMARIES_DIR=${OUTPUT_DIR}/shard_summaries
P_VALUE=${P_VALUE:-0.0003}
EXECUTABLE=${EXECUTABLE:-"${PROJECT_DIR}/build/d5_simulate"}
PYTHON_BIN=${PYTHON_BIN:-python}
VENV_ACTIVATE=${VENV_ACTIVATE:-}
TIME_DECODER=${TIME_DECODER:-"twotail2.sfa.delta_flags.exit_early"}
THREADS=${THREADS:-1}
SEED=${SEED:--1}
NSHOTS=${NSHOTS:-10000000}
MAX_ERRORS=${MAX_ERRORS:-1000}
TOTAL_ARRAY_JOBS=${TOTAL_ARRAY_JOBS:-400}
PARTITION_MODE=${PARTITION_MODE:-strided}
RESULT_LAYOUT=${RESULT_LAYOUT:-sharded}
PROGRESS_EVERY=${PROGRESS_EVERY:-100}
KEEP_SHARD_FILES=${KEEP_SHARD_FILES:-0}

echo "========================================"
echo "D5 Full-Run Shard - Task ${SLURM_ARRAY_TASK_ID}"
echo "========================================"
echo "Project:  ${PROJECT_DIR}"
echo "Input CSV:${INPUT_CSV}"
echo "Output:   ${OUTPUT_DIR}"
echo "p:        ${P_VALUE}"
echo "Exec:     ${EXECUTABLE}"
echo "Python:   ${PYTHON_BIN}"
echo "Decoder:  ${TIME_DECODER}"
echo "Threads:  ${THREADS}"
echo "Seed:     ${SEED}"
echo "Shots:    ${NSHOTS}"
echo "MaxErr:   ${MAX_ERRORS}"
echo "Partition:${PARTITION_MODE}"
echo "Results:  ${RESULT_LAYOUT}"
echo "Start:    $(date)"
echo ""

if [ ! -f "$EXECUTABLE" ]; then
    echo "ERROR: executable not found: $EXECUTABLE"
    exit 1
fi
if [ ! -f "$INPUT_CSV" ]; then
    echo "ERROR: input CSV not found: $INPUT_CSV"
    exit 1
fi

if [ -n "$VENV_ACTIVATE" ] && [ -f "$VENV_ACTIVATE" ]; then
    # shellcheck disable=SC1090
    source "$VENV_ACTIVATE"
fi

mkdir -p "$RESULTS_DIR" "$SHARDS_DIR" "$SHARD_SUMMARIES_DIR"

TOTAL_ROWS=$(( $(wc -l < "$INPUT_CSV") - 1 ))
if [ "$TOTAL_ROWS" -le 0 ]; then
    echo "ERROR: empty input CSV: $INPUT_CSV"
    exit 1
fi

JOB_INDEX=${SLURM_ARRAY_TASK_ID}
SHARD_BASE="${SHARDS_DIR}/shard_${SLURM_ARRAY_TASK_ID}"
LOCAL_TMP_DIR="${TMPDIR:-/tmp}/d5_shard_${SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID}"
mkdir -p "$LOCAL_TMP_DIR"
BATCH_JSON="${LOCAL_TMP_DIR}/batch.json"
TASKS_CSV="${LOCAL_TMP_DIR}/tasks.csv"
SHARD_SUMMARY_CSV="${SHARD_SUMMARIES_DIR}/shard_${SLURM_ARRAY_TASK_ID}.summary.csv"

if [ "$RESULT_LAYOUT" = "sharded" ]; then
    TASK_RESULTS_DIR="${RESULTS_DIR}/shard_${SLURM_ARRAY_TASK_ID}"
else
    TASK_RESULTS_DIR="${RESULTS_DIR}"
fi
mkdir -p "$TASK_RESULTS_DIR"

echo "Total CSV rows: ${TOTAL_ROWS}"
echo "Array jobs:     ${TOTAL_ARRAY_JOBS}"
echo "Task result dir:${TASK_RESULTS_DIR}"
if [ "$PARTITION_MODE" = "strided" ]; then
    BASE_ROWS=$(( TOTAL_ROWS / TOTAL_ARRAY_JOBS ))
    REM_ROWS=$(( TOTAL_ROWS % TOTAL_ARRAY_JOBS ))
    ROWS_THIS_JOB=$BASE_ROWS
    if [ "$JOB_INDEX" -lt "$REM_ROWS" ]; then
        ROWS_THIS_JOB=$((ROWS_THIS_JOB + 1))
    fi
    if [ "$ROWS_THIS_JOB" -le 0 ]; then
        echo "No work for shard ${JOB_INDEX} in strided mode."
        exit 0
    fi
    echo "Partition info: strided job=${JOB_INDEX}/${TOTAL_ARRAY_JOBS} rows~${ROWS_THIS_JOB}"
    "$PYTHON_BIN" "${PROJECT_DIR}/scripts/build_d5_shard_batch.py" \
        --input-csv "$INPUT_CSV" \
        --job-index "$JOB_INDEX" \
        --total-jobs "$TOTAL_ARRAY_JOBS" \
        --p "$P_VALUE" \
        --output-json "$BATCH_JSON" \
        --output-tasks "$TASKS_CSV" \
        --results-dir "$TASK_RESULTS_DIR"
elif [ "$PARTITION_MODE" = "contiguous" ]; then
    CHUNK_SIZE=$(( (TOTAL_ROWS + TOTAL_ARRAY_JOBS - 1) / TOTAL_ARRAY_JOBS ))
    START_ROW=$(( JOB_INDEX * CHUNK_SIZE ))
    END_ROW=$(( START_ROW + CHUNK_SIZE - 1 ))
    MAX_ROW=$(( TOTAL_ROWS - 1 ))

    if [ "$START_ROW" -gt "$MAX_ROW" ]; then
        echo "No work for shard ${JOB_INDEX} (start=${START_ROW} > max=${MAX_ROW})"
        exit 0
    fi
    if [ "$END_ROW" -gt "$MAX_ROW" ]; then
        END_ROW=$MAX_ROW
    fi
    COUNT_ROWS=$(( END_ROW - START_ROW + 1 ))
    echo "Partition info: contiguous rows=[${START_ROW}, ${END_ROW}] count=${COUNT_ROWS}"
    "$PYTHON_BIN" "${PROJECT_DIR}/scripts/build_d5_shard_batch.py" \
        --input-csv "$INPUT_CSV" \
        --start "$START_ROW" \
        --count "$COUNT_ROWS" \
        --p "$P_VALUE" \
        --output-json "$BATCH_JSON" \
        --output-tasks "$TASKS_CSV" \
        --results-dir "$TASK_RESULTS_DIR"
else
    echo "ERROR: unsupported PARTITION_MODE=${PARTITION_MODE} (expected strided or contiguous)"
    exit 1
fi

echo ""

RUN_OK=0
RUN_FAIL=0
RUN_SKIP=0
RUN_TOTAL=0

while IFS=',' read -r LOCAL_IDX CONFIG_INDEX P RESULT_PATH; do
    if [ "$LOCAL_IDX" = "local_idx" ]; then
        continue
    fi

    RUN_TOTAL=$((RUN_TOTAL + 1))
    LOCAL_IDX=${LOCAL_IDX//$'\r'/}
    CONFIG_INDEX=${CONFIG_INDEX//$'\r'/}
    P=${P//$'\r'/}
    RESULT_PATH=${RESULT_PATH//$'\r'/}

    # d5_simulate writes <result_path><thread_id>.csv for each thread.
    OUT_CSV="${RESULT_PATH}0.csv"
    if [ -f "$OUT_CSV" ]; then
        RUN_SKIP=$((RUN_SKIP + 1))
        continue
    fi

    "$EXECUTABLE" \
        -i "$BATCH_JSON" \
        --config-idx "$LOCAL_IDX" \
        -o "$RESULT_PATH" \
        -p "$P" \
        -n "$NSHOTS" \
        -s "$MAX_ERRORS" \
        -a "$TIME_DECODER" \
        -j "$THREADS" \
        -y "$SEED" >/dev/null 2>&1

    if [ $? -eq 0 ]; then
        RUN_OK=$((RUN_OK + 1))
    else
        RUN_FAIL=$((RUN_FAIL + 1))
        echo "FAILED local_idx=${LOCAL_IDX} config_index=${CONFIG_INDEX} p=${P} result=${RESULT_PATH}"
    fi

    if [ "$PROGRESS_EVERY" -gt 0 ] && [ $((RUN_TOTAL % PROGRESS_EVERY)) -eq 0 ]; then
        echo "Progress: processed=${RUN_TOTAL} ok=${RUN_OK} skip=${RUN_SKIP} fail=${RUN_FAIL}"
    fi
done < "$TASKS_CSV"

# Build a compact shard summary for fast end-of-run aggregation.
set +e
"$PYTHON_BIN" "${PROJECT_DIR}/scripts/build_d5_shard_summary.py" \
    --tasks-csv "$TASKS_CSV" \
    --output-summary "$SHARD_SUMMARY_CSV"
SUMMARY_RC=$?
set -e

if [ "$KEEP_SHARD_FILES" = "1" ]; then
    cp -f "$BATCH_JSON" "${SHARD_BASE}.json"
    cp -f "$TASKS_CSV" "${SHARD_BASE}_tasks.csv"
else
    rm -rf "$LOCAL_TMP_DIR"
fi

echo ""
echo "----------------------------------------"
echo "Shard summary:"
echo "  total shard rows: ${RUN_TOTAL}"
echo "  completed:        ${RUN_OK}"
echo "  skipped-existing: ${RUN_SKIP}"
echo "  failed:           ${RUN_FAIL}"
echo "  summary_csv:      ${SHARD_SUMMARY_CSV}"
echo "  summary_status:   ${SUMMARY_RC}"
echo "End: $(date)"
echo "----------------------------------------"

if [ "$RUN_FAIL" -gt 0 ] || [ "$SUMMARY_RC" -ne 0 ]; then
    exit 1
fi

exit 0
