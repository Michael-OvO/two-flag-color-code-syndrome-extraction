#!/bin/bash
#SBATCH --job-name=d5_twist
#SBATCH --output=/hpc/group/brownlab/jw927/logs/d5_twist_%A_%a.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/d5_twist_%A_%a.err
#SBATCH --array=0-399
#SBATCH --mem=4G
#SBATCH --time=48:00:00
#SBATCH --cpus-per-task=1

# D5 Weight-8 Exhaustive Search - WITH TWIST IMPLEMENTATION
# This script submits 400 parallel jobs to exhaustively search
# 28,788,480 configurations (714 flag pairs × 40,320 CNOT orderings)
#
# Flag pairs breakdown:
#   - 630 standard pairs (non-overlapping flags)
#   - 84 twisted pairs (overlapping flags with swapped order at intersection)
#
# The twist implementation eliminates 84 duplicate configurations from the
# previous run by applying flags in reversed order at intersection gaps.

echo "================================================================"
echo "D5 EXHAUSTIVE SEARCH - Job $SLURM_ARRAY_JOB_ID, Task $SLURM_ARRAY_TASK_ID"
echo "================================================================"
echo "Node: $(hostname)"
echo "Start time: $(date)"
echo "Working directory: $(pwd)"
echo "================================================================"

# Activate virtual environment
source ~/.virtualenvs/flag_qubits/bin/activate

# Navigate to project directory
cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main

# Ensure output directories exist
mkdir -p /hpc/group/brownlab/jw927/results_twist
mkdir -p /hpc/group/brownlab/jw927/logs

# Set PYTHONPATH to include the analysis directory for imports
export PYTHONPATH=/hpc/group/brownlab/jw927/proj/concatenated_steane-main/stim_analysis/analysis:$PYTHONPATH

# Disable Python output buffering for real-time logging
export PYTHONUNBUFFERED=1

# Run worker script
python -u /hpc/group/brownlab/jw927/proj/concatenated_steane-main/stim_analysis/analysis/d5_slurm_worker.py \
    --job-id $SLURM_ARRAY_TASK_ID \
    --output-dir /hpc/group/brownlab/jw927/results_twist \
    --error-rate 0.001

EXIT_CODE=$?

echo "================================================================"
echo "Job $SLURM_ARRAY_TASK_ID finished with exit code: $EXIT_CODE"
echo "End time: $(date)"
echo "================================================================"

exit $EXIT_CODE
