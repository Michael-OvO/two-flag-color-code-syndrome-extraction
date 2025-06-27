#!/bin/bash
#SBATCH --job-name=d7_d9_comprehensive
#SBATCH --output=/hpc/group/brownlab/jw927/logs/d7_d9_comprehensive_%j.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/d7_d9_comprehensive_%j.err
#SBATCH --mem=5G
#SBATCH --cpus-per-task=1
#SBATCH --partition=common,scavenger

# Set working directory
cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main

# Set PYTHONPATH
export PYTHONPATH=/hpc/group/brownlab/jw927/proj/concatenated_steane-main:$PYTHONPATH

# Activate virtual environment
source ~/.virtualenvs/flag_qubits/bin/activate

# Ensure logs directory exists
mkdir -p /hpc/group/brownlab/jw927/logs

# Print job information
echo "Job started at: $(date)"
echo "Job ID: $SLURM_JOB_ID"
echo "Node: $SLURM_NODELIST"
echo "Working directory: $(pwd)"
echo "Python path: $PYTHONPATH"
echo "Virtual environment: $VIRTUAL_ENV"
echo "Python version: $(python --version)"
echo "Available memory: $SLURM_MEM_PER_NODE MB"
echo "CPUs allocated: $SLURM_CPUS_PER_TASK"
echo "========================================="

# Change to stim_analysis directory and run the test
cd stim_analysis
python test_d7_d9_comprehensive.py --test_d9

# Print completion information
echo "========================================="
echo "Job completed at: $(date)"
echo "Exit code: $?" 