#!/bin/bash
# Job Name
#SBATCH --job-name=flag
# Output and error files
#SBATCH --output=/hpc/group/brownlab/jw927/logs/flag_%A_%a.out
#SBATCH --error=/hpc/group/brownlab/jw927/logs/flag_%A_%a.err
# Array job
#SBATCH --array=0-399
# Memory limit
#SBATCH --mem=1G

source ~/.virtualenvs/flag_qubits/bin/activate
cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main
echo "Starting job $SLURM_ARRAY_JOB_ID, task $SLURM_ARRAY_TASK_ID"
python slurm_jobs.py 