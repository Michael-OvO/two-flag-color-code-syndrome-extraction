#!/bin/bash
#SBATCH --job-name=verify_cpp
#SBATCH --output=/hpc/group/brownlab/jw927/logs/verify_cpp_%j.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/verify_cpp_%j.err
#SBATCH --mem=32G
#SBATCH --time=4:00:00
#SBATCH --cpus-per-task=16
#SBATCH --partition=common

# Verify C++-only configs with Python
# Uses 16 parallel workers to verify all 29,048 configs
# Expected time: ~2-3 hours with 16 workers
# Memory: ~32GB for 16 parallel Stim processes (~2GB each)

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

# Run verification with 16 workers
python verify_cpp_only_configs.py \
    --workers 16 \
    --base-path /hpc/group/brownlab/jw927/proj/concatenated_steane-main \
    --output cpp_only_verification.csv

echo "================================================================"
echo "Job finished at: $(date)"
echo "================================================================"
