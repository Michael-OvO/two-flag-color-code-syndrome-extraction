#!/bin/bash
#SBATCH --job-name=d5_cpp
#SBATCH --output=/hpc/group/brownlab/jw927/logs/d5_cpp_%A_%a.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/d5_cpp_%A_%a.err
#SBATCH --array=0-799
#SBATCH --mem=4G
#SBATCH --time=24:00:00
#SBATCH --cpus-per-task=1

# D5 Weight-8 Exhaustive Search (C++ Implementation)
# This script submits 800 parallel jobs to exhaustively search
# 28,788,480 configurations (714 flag pairs x 40,320 CNOT orderings)
#
# Each job processes ~35,986 configurations
# Expected time: ~4-8 hours per job (vs 48h for Python)
#
# Configuration space:
#   - 630 standard flag pairs (non-overlapping flags)
#   - 84 twisted pairs (overlapping flags with swapped order at intersection)
#   - 40,320 CNOT orderings (8!)

echo "================================================================"
echo "D5 EXHAUSTIVE SEARCH (C++) - Job $SLURM_ARRAY_JOB_ID, Task $SLURM_ARRAY_TASK_ID"
echo "================================================================"
echo "Node: $(hostname)"
echo "Start time: $(date)"
echo "Working directory: $(pwd)"
echo "================================================================"

# Navigate to project directory
cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main

# Ensure output directories exist
mkdir -p /hpc/group/brownlab/jw927/results_cpp
mkdir -p /hpc/group/brownlab/jw927/logs

# Path to compiled executable
EXECUTABLE="./build/d5_exhaustive_search"

# Check if executable exists
if [ ! -f "$EXECUTABLE" ]; then
    echo "ERROR: Executable not found at $EXECUTABLE"
    echo "Please run: cmake -S . -B build -G Ninja && cmake --build build --config RELEASE"
    exit 1
fi

# Run the C++ executable
$EXECUTABLE \
    --job-id $SLURM_ARRAY_TASK_ID \
    --total-jobs 800 \
    --output-dir /hpc/group/brownlab/jw927/results_cpp \
    --progress-interval 5000

EXIT_CODE=$?

echo "================================================================"
echo "Job $SLURM_ARRAY_TASK_ID finished with exit code: $EXIT_CODE"
echo "End time: $(date)"
echo "================================================================"

exit $EXIT_CODE
