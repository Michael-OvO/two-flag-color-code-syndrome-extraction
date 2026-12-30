#!/bin/bash
# Submit the decoder tests (experiments/decoders/README.md).  Run on the cluster in ~/twoflag-decoders.
# Every lane uses 48 cores and runs its jobs one after the other; three lanes, so at most 144 cores.
#   bash hpc/decoders_all.sh sector|heavy|sample|full|relay2|wider|longbeam|threshold|explain|last|uniform
# AFTER1, AFTER2, AFTER3: job ids that the first job of a lane waits for.
set -eu
OUT=/work/jw927/decoders/out; mkdir -p $OUT
LAST=("" "${AFTER1:-}" "${AFTER2:-}" "${AFTER3:-}")
submit() {  # lane tasks hours name script args...      tasks x (48/tasks) cores
  local lane=$1 tasks=$2 hours=$3 name=$4; shift 4
  local cores=$((48 / tasks)) dep="" array="" file="$OUT/$name.jsonl"
  [ -n "${LAST[$lane]}" ] && dep="--dependency=afterany:${LAST[$lane]}"
  [ "$tasks" -gt 1 ] && array="--array=0-$((tasks - 1))" && file="$OUT/${name}_@SHARD.jsonl"
  LAST[$lane]=$(sbatch --parsable $dep $array --cpus-per-task="$cores" --mem="$((cores * 3))G" --time="$hours:00:00" \
      hpc/decoders.sbatch "$@" --procs "$cores" --out "$file")
  echo "${LAST[$lane]}  lane $lane  $tasks x $cores cores  $name"
}
E=enumerate_sets.py
case $1 in
  sector)   # one sector: d = 5, 50 schedules; d = 7, 17 schedules; with and without idle errors
    submit 1 8 3 enum_d5_own    $E --d 5 --variant own  --skip "Relay-BP"
    submit 1 8 3 enum_d5_XZ     $E --d 5 --variant XZ   --skip "Relay-BP"
    submit 1 4 2 enum_d5_XZ_X   $E --d 5 --variant XZ_X --skip "Relay-BP" --schedules 7
    submit 2 1 2 enum_d7_own_eq1 $E --d 7 --variant own --skip "Relay-BP" --schedules eq1
    submit 2 1 2 enum_d7_XZ_eq1  $E --d 7 --variant XZ  --skip "Relay-BP" --schedules eq1
    MOST="BP+OSD;Tesseract;Guided Frontier, package default;Guided Frontier"
    submit 2 4 6 enum_d7_own    $E --d 7 --variant own  --only "$MOST" --priors uniform
    submit 2 4 6 enum_d7_XZ     $E --d 7 --variant XZ   --only "$MOST" --priors uniform ;;
  heavy)    # Relay-BP with many solutions per syndrome
    submit 3 1 2 relay_d5_own_eq1 $E --d 5 --variant own --only "Relay-BP" --schedules eq1
    submit 3 1 2 relay_d5_XZ_eq1  $E --d 5 --variant XZ  --only "Relay-BP" --schedules eq1
    submit 3 1 2 relay_d5_XZ_X_eq1 $E --d 5 --variant XZ_X --only "Relay-BP" --schedules eq1
    submit 3 4 4 relay_d5_own     $E --d 5 --variant own --only "Relay-BP" --priors 1e-5
    submit 3 4 4 relay_d5_XZ      $E --d 5 --variant XZ  --only "Relay-BP" --priors 1e-5
    submit 3 1 4 relay_d7_own_eq1 $E --d 7 --variant own --only "Relay-BP" --priors 1e-5 --schedules eq1
    submit 3 1 4 relay_d7_XZ_eq1  $E --d 7 --variant XZ  --only "Relay-BP" --priors 1e-5 --schedules eq1 ;;
  sample)   # logical error rates, Eq. (1); XZall also runs the one-sector decoders on the same shots
    for variant in own XZall; do for d in 5 7; do for noise in standard noidle; do
      submit 1 1 3 sample_d${d}_${variant}_$noise sample.py --d $d --variant $variant --noise $noise
    done; done; done ;;
  full)     # flags on both types of gadget, all detectors
    SOME="BP+OSD;Tesseract;Guided Frontier;Guided Frontier, two sectors"
    submit 1 1 4 enum_d5_XZall $E --d 5 --variant XZall --priors 1e-5 --schedules eq1
    submit 1 1 4 enum_d7_XZall $E --d 7 --variant XZall --priors 1e-5 --schedules eq1
    submit 1 1 4 enum_d5_XZall $E --d 5 --variant XZall --priors 1e-5 --schedules 2 --only "$SOME"
    submit 1 1 4 enum_d7_XZall $E --d 7 --variant XZall --priors 1e-5 --schedules 1 --only "$SOME"
    ;;
  relay2)   # Relay-BP at d = 7, all schedules, one and two faults only
    R="Relay-BP;Relay-BP, package default"
    submit 3 4 3 relay_d7_own_w2 $E --d 7 --variant own --priors 1e-5 --only "$R" --max-weight 2
    submit 3 4 3 relay_d7_XZ_w2 $E --d 7 --variant XZ --priors 1e-5 --only "$R" --max-weight 2
    submit 3 1 1 relay_d7_XZall_w2 $E --d 7 --variant XZall --priors 1e-5 --schedules eq1 --only "$R" --max-weight 2 ;;
  wider)    # Frontier with a wider window
    submit 3 4 3 enum_d5_own_wider $E --d 5 --variant own --only "Frontier, wider window"
    submit 3 4 3 enum_d5_XZ_wider  $E --d 5 --variant XZ  --only "Frontier, wider window"
    W="Guided Frontier, wider window;Frontier, wider window"
    submit 3 1 3 enum_d7_own_wider $E --d 7 --variant own --only "$W" --schedules eq1
    submit 3 1 3 enum_d7_XZ_wider  $E --d 7 --variant XZ  --only "$W" --schedules eq1 ;;
  longbeam) # Tesseract with a wider beam
    for variant in own XZ; do for d in 7 5; do
      submit 2 4 4 enum_d${d}_${variant}_longbeam $E --d $d --variant $variant --only "Tesseract, long beam"
    done; done ;;
  threshold) submit 3 1 2 prior_threshold prior_threshold.py --schedules all ;;
  explain)  # why the remaining failures happen: decode the failing syndromes again (explain.py)
    X="explain.py --prior 1e-5"
    submit 3 1 1 explain_a $X --d 5 --variant own --noise standard --decoder "Relay-BP" --label V9-1,V9-3,V7minusV9-16,V5minusV7-45
    submit 3 1 1 explain_b $X --d 5 --variant own --noise noidle   --decoder "Relay-BP" --label V9-1,V9-3,V7minusV9-16
    submit 3 1 1 explain_c $X --d 5 --variant XZ  --noise standard --decoder "Relay-BP" --label V9-1,V5minusV7-47
    submit 3 1 1 explain_d $X --d 7 --variant own --noise standard --decoder "Guided Frontier, wider window" --label Eq1
    submit 3 1 1 explain_e $X --d 7 --variant XZ  --noise standard --decoder "Guided Frontier, wider window" --label Eq1
    submit 3 1 1 explain_f $X --d 7 --variant own --noise standard --decoder "Guided Frontier" --label Eq1
    submit 3 1 1 explain_g $X --d 7 --variant own --noise standard --decoder "Tesseract" --label Eq1
    submit 3 1 2 explain_h $X --d 7 --variant own --noise standard --decoder "Relay-BP" --label Eq1 ;;
  last)     # long beam: why it fails at the prior 1e-5 at d = 7; all detectors with the same prior for every fault
    X="explain.py --prior 1e-5"; V=V9-0,V9-3,V9-4,V7minusV9-13,V7minusV9-15
    submit 1 1 1 explain_i $X --d 7 --variant own --noise standard --decoder "Tesseract, long beam" --label $V
    submit 1 1 1 explain_j $X --d 7 --variant XZ  --noise standard --decoder "Tesseract, long beam" --label $V,V9-5,V9-6
    BEST="Tesseract, long beam;Guided Frontier"
    submit 2 1 2 enum_d7_XZall_uniform $E --d 7 --variant XZall --priors uniform --schedules eq1 --only "$BEST"
    submit 2 1 2 enum_d5_XZall_uniform $E --d 5 --variant XZall --priors uniform --schedules eq1 --only "$BEST" ;;
  uniform)  # logical error rates with the same prior for every fault
    for d in 5 7; do for noise in standard noidle; do
      submit 1 1 1 sample_d${d}_own_${noise}_uniform sample.py --d $d --variant own --noise $noise --uniform --only "Tesseract, long beam;Guided Frontier"
    done; done ;;
  *) echo "unknown stage $1"; exit 1 ;;
esac
