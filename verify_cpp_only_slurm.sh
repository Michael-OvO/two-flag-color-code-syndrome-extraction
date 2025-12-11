#!/bin/bash
#SBATCH --job-name=verify_cpp
#SBATCH --output=/hpc/group/brownlab/jw927/logs/verify_cpp_%j.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/verify_cpp_%j.err
#SBATCH --mem=64G
#SBATCH --time=2:00:00
#SBATCH --cpus-per-task=96
#SBATCH --partition=common

# Verify C++-only configs with Python
# Uses 96 parallel workers to verify all 29,048 configs
# Expected time: ~30-45 minutes with 96 workers
# Memory: ~64GB to handle 96 parallel Stim processes

echo "================================================================"
echo "VERIFY C++-ONLY CONFIGS WITH PYTHON"
echo "================================================================"
echo "Node: $(hostname)"
echo "Start time: $(date)"
echo "CPUs: $SLURM_CPUS_PER_TASK"
echo "================================================================"

cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main

# Activate conda/virtualenv if needed
# source ~/.bashrc
# conda activate stim

# Run verification with 96 workers
python verify_cpp_only_configs.py \
    --workers 96 \
    --base-path /hpc/group/brownlab/jw927/proj/concatenated_steane-main \
    --output cpp_only_verification.csv

echo "================================================================"
echo "Job finished at: $(date)"
echo "================================================================"
