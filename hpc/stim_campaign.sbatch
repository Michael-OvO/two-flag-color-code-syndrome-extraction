#!/bin/bash
# One Stim physical-circuit confirmation campaign (python -m twoflag_stim.campaign).
#
# Edit the #SBATCH placeholders below for your cluster (or override them on the
# sbatch command line). Choose the run through environment variables:
#     sbatch --export=ALL,SET=d7valid@9,EXPS=A:AX:B2 hpc/stim_campaign.sbatch
# Note: --export splits on commas, so pass several experiments with ':' instead
# (EXPS=A:AX:B2); the script turns ':' back into ','.
#
# Environment:
#     SET       schedule set (required): d7valid@7, d7valid@9, d9valid@9,
#               d5valid@5, d5rand@5, d7rand@7 (see twoflag_stim/schedule_sets.py)
#     EXPS      experiments, ':'- or ','-separated (default: A):
#               A, AX, B2, B3, B2X, Adep, Both
#     LIMIT     number of schedules: a seeded random subset of the valid sets
#               (default: all), or the sample size for d5valid/d5rand/d7rand
#               (defaults 20000 / 20000 / 2000)
#     SEED      sampling seed for the random sets (default: campaign default)
#     DEADLINE  wall-clock limit in seconds (default: job time limit - 5 min)
#     TIMEOUT   per-search limit in seconds (default: campaign default)
#     TAG       suffix for the output file names (default: none)
#     RESULTS_DIR  output directory (default: twoflag_stim/results)
#     TWOFLAG_THREADS  worker processes; the Python drivers read it as the
#               default of --threads, the compiled programs do not
#               (default: SLURM_CPUS_PER_TASK)
#     REPO      repository root (default: the directory sbatch was run from)
#     PYTHON    interpreter (default: $REPO/.venv/bin/python)
#
# Results go to <RESULTS_DIR>/<set>__<exps>[__tag].{json,csv.gz}.
#
#SBATCH --job-name=stim-campaign
#SBATCH --account=ACCOUNT
#SBATCH --partition=PARTITION
#SBATCH --time=04:00:00
#SBATCH --cpus-per-task=16
#SBATCH --mem=16G
#SBATCH --output=%x-%j.out
#SBATCH --error=%x-%j.err
set -euo pipefail

REPO=${REPO:-${SLURM_SUBMIT_DIR:-$PWD}}
PYTHON=${PYTHON:-$REPO/.venv/bin/python}
SET=${SET:?set SET, e.g. --export=ALL,SET=d7valid@9}
EXPS=${EXPS:-A}
EXPS=${EXPS//:/,}
export TWOFLAG_THREADS=${TWOFLAG_THREADS:-${SLURM_CPUS_PER_TASK:-1}}

if [[ -z "${DEADLINE:-}" ]]; then
    # Leave 5 minutes of the job's time limit for writing the outputs.
    limit_min=$(squeue -h -j "${SLURM_JOB_ID:-0}" -o %l 2>/dev/null | awk -F'[-:]' '
        NF==4 {print $1*1440+$2*60+$3; exit}
        NF==3 {print $1*60+$2; exit}
        NF==2 {print $1; exit}' || true)
    DEADLINE=$(( ${limit_min:-60} > 10 ? (${limit_min:-60} - 5) * 60 : 300 ))
fi

# --threads defaults to $TWOFLAG_THREADS.
args=("$SET" --exps "$EXPS" --deadline "$DEADLINE")
[[ -n "${LIMIT:-}" ]] && args+=(--limit "$LIMIT")
[[ -n "${SEED:-}" ]] && args+=(--seed "$SEED")
[[ -n "${TIMEOUT:-}" ]] && args+=(--timeout "$TIMEOUT")
[[ -n "${TAG:-}" ]] && args+=(--tag "$TAG")
[[ -n "${RESULTS_DIR:-}" ]] && args+=(--results-dir "$RESULTS_DIR")

cd "$REPO"
echo "host=$(hostname) ${args[*]}"
"$PYTHON" -m twoflag_stim.campaign "${args[@]}"
