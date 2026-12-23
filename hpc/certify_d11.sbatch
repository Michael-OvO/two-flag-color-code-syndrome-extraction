#!/bin/bash
# d = 11: certcheck on the D9-valid list (14,592 schedules), one shard per array
# task, by one method per submission (both are needed).  See hpc/README.md,
# "Certificate, d = 11", for the plan and the measured costs.
#
# Once, on a login node, from the checkout in the work directory:
#     cd /work/$USER/twoflag
#     python3 -m certify.d11_shards prepare --work-dir /work/$USER/twoflag
# Then (array size = NSHARDS; %25 keeps 25 tasks x 8 CPUs = 200 CPUs, the brownlab cap).
# mitm: 912 shards of 16 schedules; measured on a DCC node (Xeon 8562Y+) one schedule
# takes 434-650 s on one thread, so a shard is 2 rounds on 8 threads, about 15-22 minutes.
# block: 16 shards of 912 schedules, a few minutes each.
#     sbatch --array=0-911%25 --export=ALL,METHOD=mitm  hpc/certify_d11.sbatch
#     sbatch --array=0-15     --export=ALL,METHOD=block -t 00:30:00 hpc/certify_d11.sbatch
# When scavenger is crowded, use common for the remaining shards (finished shards are
# skipped, so resubmitting the whole array is safe):
#     sbatch -p common --array=0-911%25 --export=ALL,METHOD=mitm hpc/certify_d11.sbatch
# After both arrays have finished:
#     python3 -m certify.d11_shards merge --work-dir /work/$USER/twoflag
#
# Environment:
#     METHOD    mitm or block (required)
#     WORK      repository checkout (default: /work/$USER/twoflag)
#     OUT       directory for the shard files, given to --work-dir (default: $WORK)
#     PYTHON    interpreter (default: python3; the d = 11 scripts need only the standard library)
#     NSHARDS   number of shards (default: SLURM_ARRAY_TASK_COUNT); every task of one
#               method must use the same NSHARDS, and the array must start at 0
#     TWOFLAG_THREADS   certcheck threads (default: SLURM_CPUS_PER_TASK)
#
# Preemption: scavenger jobs can be cancelled at any time; --requeue puts the task
# back in the queue.  A shard is finished only when its .json exists (written by an
# atomic rename after the verdicts), so a requeued task redoes its shard from the start
# and a finished one is skipped.
#
# Memory: the plain search at d = 11 holds about 450 MB per thread (measured max RSS of a
# one-thread run: 436 MB on DCC, 454 MB on a laptop); 8 threads get 6G.  The block method
# holds one 256 MiB data table per process (max RSS 259 MB) plus little per thread.
#
#SBATCH --job-name=certify-d11
#SBATCH --account=brownlab
#SBATCH --partition=scavenger
#SBATCH --requeue
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=6G
#SBATCH --output=%x-%A_%a.out
#SBATCH --error=%x-%A_%a.err
set -euo pipefail

WORK=${WORK:-/work/$USER/twoflag}
OUT=${OUT:-$WORK}
PYTHON=${PYTHON:-python3}
METHOD=${METHOD:?set METHOD=mitm or METHOD=block (sbatch --export=ALL,METHOD=...)}
NSHARDS=${NSHARDS:-${SLURM_ARRAY_TASK_COUNT:?submit as an array job or set NSHARDS}}
SHARD=${SLURM_ARRAY_TASK_ID:?submit as an array job (sbatch --array=0-N)}
export TWOFLAG_THREADS=${TWOFLAG_THREADS:-${SLURM_CPUS_PER_TASK:-1}}

cd "$WORK"
echo "host=$(hostname) method=$METHOD shard=$SHARD/$NSHARDS threads=$TWOFLAG_THREADS restart=${SLURM_RESTART_COUNT:-0}"
"$PYTHON" -m certify.d11_shards run --work-dir "$OUT" \
    --method "$METHOD" --shard "$SHARD" --nshards "$NSHARDS" --threads "$TWOFLAG_THREADS"
