#!/bin/bash
#SBATCH --job-name=d5_allrows_p0003
#SBATCH --mem=6G
#SBATCH --time=12:00:00
#SBATCH --cpus-per-task=1
#SBATCH --array=0-399

# Run full d5_distance5_configs.csv Monte Carlo at p=0.0003 by sharding a
# pre-generated manifest across 400 SLURM array jobs.
#
# Required exports:
#   MANIFEST=/abs/path/to/manifest.csv
# Optional exports:
#   PROJECT_DIR=/abs/path/to/repo
#   EXECUTABLE=/abs/path/to/build/d5_simulate
#   TIME_DECODER=twotail2.sfa.delta_flags.exit_early
#   THREADS=1
#   SEED=-1
#   TOTAL_ARRAY_JOBS=400
#
# Example:
#   sbatch \
#     --export=MANIFEST=/hpc/group/brownlab/jw927/proj/concatenated_steane-main/tmp/d5_all_rows_p0003/manifest.csv,PROJECT_DIR=/hpc/group/brownlab/jw927/proj/concatenated_steane-main \
#     --array=0-399 \
#     scripts/slurm_d5_allrows_400.sh

set -u
set -o pipefail

MANIFEST=${MANIFEST:?"MANIFEST is required"}
PROJECT_DIR=${PROJECT_DIR:-"/hpc/group/brownlab/jw927/proj/concatenated_steane-main"}
EXECUTABLE=${EXECUTABLE:-"${PROJECT_DIR}/build/d5_simulate"}
TIME_DECODER=${TIME_DECODER:-"twotail2.sfa.delta_flags.exit_early"}
THREADS=${THREADS:-1}
SEED=${SEED:--1}
TOTAL_ARRAY_JOBS=${TOTAL_ARRAY_JOBS:-400}

echo "========================================"
echo "D5 Full-Run Shard - Task ${SLURM_ARRAY_TASK_ID}"
echo "========================================"
echo "Manifest: ${MANIFEST}"
echo "Project:  ${PROJECT_DIR}"
echo "Exec:     ${EXECUTABLE}"
echo "Decoder:  ${TIME_DECODER}"
echo "Threads:  ${THREADS}"
echo "Seed:     ${SEED}"
echo "Start:    $(date)"
echo ""

if [ ! -f "$EXECUTABLE" ]; then
    echo "ERROR: executable not found: $EXECUTABLE"
    exit 1
fi
if [ ! -f "$MANIFEST" ]; then
    echo "ERROR: manifest not found: $MANIFEST"
    exit 1
fi

TOTAL_TASKS=$(( $(wc -l < "$MANIFEST") - 1 ))
if [ "$TOTAL_TASKS" -le 0 ]; then
    echo "ERROR: empty manifest: $MANIFEST"
    exit 1
fi

JOB_INDEX=${SLURM_ARRAY_TASK_ID}
CHUNK_SIZE=$(( (TOTAL_TASKS + TOTAL_ARRAY_JOBS - 1) / TOTAL_ARRAY_JOBS ))
START_TASK=$(( JOB_INDEX * CHUNK_SIZE ))
END_TASK=$(( START_TASK + CHUNK_SIZE - 1 ))
MAX_TASK_INDEX=$(( TOTAL_TASKS - 1 ))

if [ "$START_TASK" -gt "$MAX_TASK_INDEX" ]; then
    echo "No work for shard ${JOB_INDEX} (start=${START_TASK} > max=${MAX_TASK_INDEX})"
    exit 0
fi
if [ "$END_TASK" -gt "$MAX_TASK_INDEX" ]; then
    END_TASK=$MAX_TASK_INDEX
fi

LINE_START=$(( START_TASK + 2 ))  # +1 for header, +1 for 1-indexed sed/awk lines
LINE_END=$(( END_TASK + 2 ))

echo "Total tasks: ${TOTAL_TASKS}"
echo "Chunk size:  ${CHUNK_SIZE}"
echo "Task range:  [${START_TASK}, ${END_TASK}]"
echo "CSV lines:   [${LINE_START}, ${LINE_END}]"
echo ""

TMP_SHARD="${TMPDIR:-/tmp}/d5_manifest_shard_${SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID}.csv"
awk -v s="$LINE_START" -v e="$LINE_END" 'NR>=s && NR<=e' "$MANIFEST" > "$TMP_SHARD"

if [ ! -s "$TMP_SHARD" ]; then
    echo "No shard lines extracted. Exiting."
    exit 0
fi

RUN_OK=0
RUN_FAIL=0
RUN_SKIP=0
RUN_TOTAL=0

while IFS=',' read -r TASK_ID BATCH_FILE CONFIG_IDX P NSHOTS MAX_ERRORS RESULT_PATH; do
    RUN_TOTAL=$((RUN_TOTAL + 1))
    TASK_ID=${TASK_ID//$'\r'/}
    BATCH_FILE=${BATCH_FILE//$'\r'/}
    CONFIG_IDX=${CONFIG_IDX//$'\r'/}
    P=${P//$'\r'/}
    NSHOTS=${NSHOTS//$'\r'/}
    MAX_ERRORS=${MAX_ERRORS//$'\r'/}
    RESULT_PATH=${RESULT_PATH//$'\r'/}

    # d5_simulate writes <result_path><thread_id>.csv for each thread.
    OUT_CSV="${RESULT_PATH}0.csv"
    if [ -f "$OUT_CSV" ]; then
        RUN_SKIP=$((RUN_SKIP + 1))
        continue
    fi

    "$EXECUTABLE" \
        -i "$BATCH_FILE" \
        --config-idx "$CONFIG_IDX" \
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
        echo "FAILED task_id=${TASK_ID} cfg_idx=${CONFIG_IDX} p=${P} result=${RESULT_PATH}"
    fi
done < "$TMP_SHARD"

rm -f "$TMP_SHARD"

echo ""
echo "----------------------------------------"
echo "Shard summary:"
echo "  total shard rows: ${RUN_TOTAL}"
echo "  completed:        ${RUN_OK}"
echo "  skipped-existing: ${RUN_SKIP}"
echo "  failed:           ${RUN_FAIL}"
echo "End: $(date)"
echo "----------------------------------------"

if [ "$RUN_FAIL" -gt 0 ]; then
    exit 1
fi

exit 0
