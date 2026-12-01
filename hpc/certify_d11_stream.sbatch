#!/bin/bash
# d = 11, the other inclusion (V11 contained in V9): the untrusted generator
# twoflag/cpp/kdp11.cpp writes one line per schedule of the 954 x 8! space and
# certcheck --defer-exhaustive verifies every witness, coverage and the V list
# (python -m certify.d11_shards stream; see its docstring).
#
# DISTANCES "5 7 9" cross-checks the generator against the certified lists of those
# distances (OUT can be any scratch directory); "11" needs OUT to be the work dir that
# `d11_shards prepare` set up (it reads run_info.json there), and `d11_shards merge`
# then reports v11_equals_v9_certified.
#     sbatch --export=ALL,DISTANCES="5 7 9",OUT=/work/$USER/twoflag-r12/xcheck hpc/certify_d11_stream.sbatch
#     sbatch --export=ALL,DISTANCES=11,OUT=/work/$USER/twoflag-d11/run      hpc/certify_d11_stream.sbatch
#
# Cost (research run of kdp11, C32): about 350 s of DFS on 3 threads plus the stream itself
# (about 2.3 GB at d = 11, piped, never stored).  Not resumable: a requeued job starts over.
#
#SBATCH --job-name=certify-d11-stream
#SBATCH --account=brownlab
#SBATCH --partition=scavenger
#SBATCH --requeue
#SBATCH --time=03:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=16G
#SBATCH --output=%x-%j.out
#SBATCH --error=%x-%j.err
set -euo pipefail

WORK=${WORK:-/work/$USER/twoflag}
OUT=${OUT:?set OUT}
PYTHON=${PYTHON:-python3}
DISTANCES=${DISTANCES:-11}
THREADS=${SLURM_CPUS_PER_TASK:-1}

cd "$WORK"
echo "host=$(hostname) distances=$DISTANCES threads=$THREADS restart=${SLURM_RESTART_COUNT:-0}"
rc=0
for d in $DISTANCES; do
    "$PYTHON" -m certify.d11_shards stream --work-dir "$OUT" --distance "$d" --threads "$THREADS" || rc=1
done
exit $rc
