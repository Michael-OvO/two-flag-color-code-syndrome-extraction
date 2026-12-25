#!/bin/bash
# Check with tropidist (experiments/tropidist/README.md).  Run 2026-12-25, jobs 64899070 to 64899075.
#   sbatch --cpus-per-task=16 --mem=24G  --time=2:00:00  hpc/tropidist.sbatch worst 29
#   sbatch --cpus-per-task=32 --mem=80G  --time=4:00:00  hpc/tropidist.sbatch worst 31
#   sbatch --cpus-per-task=48 --mem=290G --time=12:00:00 hpc/tropidist.sbatch worst 33      (table of 2^38 bytes)
#   sbatch --cpus-per-task=32 --mem=48G  --time=4:00:00  hpc/tropidist.sbatch sweep 9       (all of S; also 5, 7)
#SBATCH --job-name=tropidist
#SBATCH --account=brownlab
#SBATCH --partition=common
#SBATCH --output=/work/jw927/tropidist/%x-%j.log
set -eu
# a private copy: the kernels are compiled for the node (-march=native)
export TROPIDIST=$(mktemp -d)/tropidist
cp -r "$HOME/tropidist" "$TROPIDIST"
trap 'rm -rf "$(dirname "$TROPIDIST")"' EXIT
cd "$HOME/twoflag-tropidist/experiments/tropidist"
PY="$HOME/twoflag-tropidist/.venv/bin/python -u"
hostname
git -C "$TROPIDIST" rev-parse HEAD
case $1 in
  worst) OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK $PY worst.py run "$2" ;;
  sweep) OMP_NUM_THREADS=1 $PY sweep.py "$2" "$SLURM_CPUS_PER_TASK" "/work/jw927/tropidist/sweep_d$2.jsonl" ;;
esac
