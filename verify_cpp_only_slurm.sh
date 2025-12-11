#!/bin/bash
#SBATCH --job-name=verify_cpp
#SBATCH --output=/hpc/group/brownlab/jw927/logs/verify_cpp_%j.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/verify_cpp_%j.err
#SBATCH --mem=16G
#SBATCH --time=8:00:00
#SBATCH --cpus-per-task=32

# Verify C++-only configs with Python
# Uses 32 parallel workers to verify all 29,048 configs
# Expected time: ~2-3 hours with 32 workers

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

# Run verification
python verify_cpp_only_configs.py \
    --workers 32 \
    --base-path /hpc/group/brownlab/jw927/proj/concatenated_steane-main \
    --output cpp_only_verification.csv

echo "================================================================"
echo "Job finished at: $(date)"
echo "================================================================"
