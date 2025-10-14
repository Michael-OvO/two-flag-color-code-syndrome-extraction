#!/bin/bash
#SBATCH --job-name=d5_exhaustive
#SBATCH --output=/hpc/group/brownlab/jw927/logs/d5_%A_%a.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/d5_%A_%a.err
#SBATCH --array=0-399
#SBATCH --mem=4G
#SBATCH --time=48:00:00
#SBATCH --cpus-per-task=1

# D5 Weight-8 Exhaustive Search - SLURM Array Job Submission
# This script submits 400 parallel jobs to exhaustively search
# 28,788,480 configurations (714 flag pairs × 40,320 CNOT orderings)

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
mkdir -p /hpc/group/brownlab/jw927/results
mkdir -p /hpc/group/brownlab/jw927/logs

# Set PYTHONPATH to include the analysis directory for imports
export PYTHONPATH=/hpc/group/brownlab/jw927/proj/concatenated_steane-main/stim_analysis/analysis:$PYTHONPATH

# Run worker script
python /hpc/group/brownlab/jw927/proj/concatenated_steane-main/stim_analysis/analysis/d5_slurm_worker.py \
    --job-id $SLURM_ARRAY_TASK_ID \
    --output-dir /hpc/group/brownlab/jw927/results \
    --error-rate 0.001

EXIT_CODE=$?

echo "================================================================"
echo "Job $SLURM_ARRAY_TASK_ID finished with exit code: $EXIT_CODE"
echo "End time: $(date)"
echo "================================================================"

exit $EXIT_CODE
