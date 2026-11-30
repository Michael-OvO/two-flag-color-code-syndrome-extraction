#!/bin/bash
# S8 ranking (TASKS.md): for each sampled valid D9 schedule, build the t = 4
# table and estimate its one-round 5-fault failure fraction with
# `lut488 --sample5`. Schemas and list.txt come from
#   experiments/488_vs_steane/rank_schedules.py make --n 200 --seed 2026
# copied to /work/jw927/s8/schemas. About 55 s and 1.5 GB per schedule.
#
# Submit from ~/proj/tf:  sbatch hpc/s8_rank.sbatch
#SBATCH --job-name=s8-rank
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --cpus-per-task=6
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=/work/jw927/s8-rank-%j.log

set -uo pipefail
SAMPLES=${SAMPLES:-10000000}
BIN="$HOME/proj/tf/baseline/build/lut488"
cd /work/jw927/s8/schemas
echo "== $(date) on $(hostname), $SLURM_CPUS_PER_TASK parallel, $SAMPLES samples each"
export BIN SAMPLES
xargs -P "$SLURM_CPUS_PER_TASK" -I{} sh -c \
  '"$BIN" --in {}.json --no-write --sample5 "$SAMPLES" --seed 1 2>&1 | grep -E "SAMPLE5|NOT distinguishable" || echo "FAILED {}"' \
  < list.txt
echo "== $(date) done"
