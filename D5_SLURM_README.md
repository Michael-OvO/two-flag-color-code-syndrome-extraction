# D5 Weight-8 Exhaustive Search - SLURM Execution Guide

This guide provides complete instructions for running the D5 exhaustive search on a SLURM cluster.

## Overview

- **Total configurations**: 28,788,480 (714 flag pairs × 40,320 CNOT orderings)
- **Distribution**: 400 parallel SLURM array jobs
- **Per job**: ~71,971 configurations
- **Estimated time**: 1-2 days (depends on cluster performance)

## Files

- `stim_analysis/analysis/d5_slurm_worker.py` - Worker script executed by each job
- `d5_slurm_submit.sh` - SLURM batch submission script
- `collect_d5_results.py` - Post-processing script to merge results

## Workflow

### Step 1: Local Preparation

```bash
# Commit and push all changes
git add .
git commit -m "Add D5 SLURM exhaustive search system"
git push
```

### Step 2: Remote Setup

SSH into the HPC cluster and set up the environment:

```bash
# SSH to cluster
ssh <your-netid>@<cluster-hostname>

# Navigate to project directory
cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main

# Pull latest changes
git pull

# Create necessary directories
mkdir -p /hpc/group/brownlab/jw927/results
mkdir -p /hpc/group/brownlab/jw927/logs

# Verify virtual environment exists
ls ~/.virtualenvs/flag_qubits/bin/activate

# Test worker script (optional - run one config to verify setup)
source ~/.virtualenvs/flag_qubits/bin/activate
python stim_analysis/analysis/d5_slurm_worker.py --job-id 0 \
    --output-dir /tmp/test_results \
    --error-rate 0.001
```

### Step 3: Submit Jobs

```bash
# Submit the array job (400 jobs)
sbatch d5_slurm_submit.sh

# Note the job ID returned (e.g., "Submitted batch job 12345")
```

### Step 4: Monitor Progress

```bash
# Check job status
squeue -u $USER

# View running jobs
squeue -u $USER -t RUNNING

# Check specific job output (replace 12345_0 with your job ID)
tail -f /hpc/group/brownlab/jw927/logs/d5_12345_0.out

# Count completed jobs
ls /hpc/group/brownlab/jw927/results/d5_job_*.csv | wc -l

# Check for errors
grep -i error /hpc/group/brownlab/jw927/logs/d5_*.err
```

### Step 5: Collect Results

Once all (or most) jobs complete:

```bash
# Activate virtual environment
source ~/.virtualenvs/flag_qubits/bin/activate

# Navigate to project directory
cd /hpc/group/brownlab/jw927/proj/concatenated_steane-main

# Collect and merge results
python collect_d5_results.py \
    --results-dir /hpc/group/brownlab/jw927/results \
    --output d5_exhaustive_results.csv \
    --summary d5_summary_report.txt \
    --json d5_statistics.json

# View summary
cat d5_summary_report.txt
```

### Step 6: Download Results

From your local machine:

```bash
# Download merged results
scp <netid>@<cluster>:/hpc/group/brownlab/jw927/proj/concatenated_steane-main/d5_exhaustive_results.csv .

# Download summary
scp <netid>@<cluster>:/hpc/group/brownlab/jw927/proj/concatenated_steane-main/d5_summary_report.txt .

# Download JSON statistics
scp <netid>@<cluster>:/hpc/group/brownlab/jw927/proj/concatenated_steane-main/d5_statistics.json .
```

## Troubleshooting

### If jobs fail

```bash
# Check error logs
less /hpc/group/brownlab/jw927/logs/d5_<job_id>_<task_id>.err

# Re-run specific failed job
sbatch --array=42 d5_slurm_submit.sh  # Replace 42 with failed job ID

# Re-run multiple failed jobs
sbatch --array=10,15,20,42 d5_slurm_submit.sh
```

### If a job hangs

```bash
# Cancel specific job
scancel <job_id>_<task_id>

# Cancel all array tasks
scancel <job_id>

# Re-submit after cancellation
sbatch d5_slurm_submit.sh
```

### Resume interrupted jobs

The worker script supports resuming:

```bash
# Add --resume flag to continue from where it left off
python stim_analysis/analysis/d5_slurm_worker.py \
    --job-id 42 \
    --output-dir /hpc/group/brownlab/jw927/results \
    --resume
```

## Resource Requirements

### Per Job
- **Memory**: 4GB
- **Time**: 48 hours max
- **CPUs**: 1

### Total Cluster Resources
- **Memory**: 1.6 TB total (400 jobs × 4GB)
- **CPU hours**: 19,200 hours max (400 jobs × 48 hours)

## Output Files

### Individual Job Outputs
- Location: `/hpc/group/brownlab/jw927/results/`
- Format: `d5_job_000.csv`, `d5_job_001.csv`, ..., `d5_job_399.csv`
- Columns: `job_id, config_index, flag1_gaps, flag2_gaps, cnot_order, distance, execution_time_ms, error_message`

### Merged Results
- `d5_exhaustive_results.csv` - All configurations in one file
- `d5_summary_report.txt` - Human-readable summary
- `d5_statistics.json` - Machine-readable statistics

### Log Files
- Location: `/hpc/group/brownlab/jw927/logs/`
- Format: `d5_<job_id>_<task_id>.out` (stdout)
- Format: `d5_<job_id>_<task_id>.err` (stderr)

## Expected Performance

Based on typical circuit distance calculations:

- **Per configuration**: ~100-500ms
- **Per job**: ~2-10 hours
- **Total runtime**: 1-2 days (with 400 parallel jobs)

## Configuration Details

### Flag Pairs
- Standard pairs: C(36,2) = 630 unordered pairs of 2-endpoint flags
- Intersecting pairs: C(9,3) = 84 overlapping flag configurations
- Total: 714 flag pair configurations

### CNOT Orderings
- All permutations: 8! = 40,320

### Total Search Space
- 714 × 40,320 = 28,788,480 configurations

## Contact

For issues or questions, contact the research team or refer to the main project README.
