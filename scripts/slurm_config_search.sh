#!/bin/bash
#SBATCH --job-name=config_search
#SBATCH --array=0-399
#SBATCH --mem=8G
#SBATCH --time=48:00:00
#SBATCH --output=/hpc/group/brownlab/jw927/logs/search_%A_%a.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/search_%A_%a.err

# Configuration Search SLURM Script
# Usage:
#   sbatch --export=DISTANCE=5,OUTPUT_DIR=/path/to/results scripts/slurm_config_search.sh
#   sbatch --export=DISTANCE=7,OUTPUT_DIR=/path/to/results scripts/slurm_config_search.sh
#   sbatch --export=DISTANCE=9,OUTPUT_DIR=/path/to/results scripts/slurm_config_search.sh
#
# Or edit defaults below and run:
#   sbatch scripts/slurm_config_search.sh

# Configuration (can be overridden via --export)
DISTANCE=${DISTANCE:-7}
OUTPUT_DIR=${OUTPUT_DIR:-./results_d${DISTANCE}}
TOTAL_JOBS=${TOTAL_JOBS:-400}
PROGRESS_INTERVAL=${PROGRESS_INTERVAL:-5000}

# Paths - hardcoded for SLURM (script gets copied to /var/spool/slurmd/)
PROJECT_DIR="/hpc/group/brownlab/jw927/proj/concatenated_steane-main"
EXECUTABLE="${PROJECT_DIR}/build/config_search"

echo "========================================"
echo "Config Search - Job ${SLURM_ARRAY_TASK_ID}/${TOTAL_JOBS}"
echo "========================================"
echo "Distance: ${DISTANCE}"
echo "Output dir: ${OUTPUT_DIR}"
echo "Executable: ${EXECUTABLE}"
echo "Start time: $(date)"
echo ""

# Check executable exists
if [ ! -f "$EXECUTABLE" ]; then
    echo "ERROR: Executable not found at ${EXECUTABLE}"
    echo "Run 'cmake --build build' first"
    exit 1
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Run the search
"$EXECUTABLE" \
    --distance "$DISTANCE" \
    --job-id "$SLURM_ARRAY_TASK_ID" \
    --total-jobs "$TOTAL_JOBS" \
    --output-dir "$OUTPUT_DIR" \
    --progress-interval "$PROGRESS_INTERVAL"

EXIT_CODE=$?

echo ""
echo "========================================"
echo "End time: $(date)"
echo "Exit code: ${EXIT_CODE}"
echo "========================================"

exit $EXIT_CODE
