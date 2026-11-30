#!/bin/zsh
# Resumable driver for Method C: one schedule per mitm11 invocation; skips schedules already in OUT; stops starting new
# ones after DEADLINE seconds (each invocation has its own hard alarm).   usage: mitm_driver.sh LIST OUT THREADS DEADLINE [k n]
LIST=$1; OUT=$2; T=$3; DEADLINE=$4; K=${5:-0}; N=${6:-1}
START=$(date +%s); i=0
while read -r line; do
  i=$((i+1))
  [ $(( (i-1) % N )) -eq $K ] || continue
  key=${line[1,21]}
  grep -q "^$key" "$OUT" 2>/dev/null && continue
  [ $(( $(date +%s) - START )) -gt $DEADLINE ] && break
  echo "$line" > mitm_out/one_$$.txt
  perl -e 'alarm 1500; exec @ARGV' ./mitm11 --distance 11 --check-list mitm_out/one_$$.txt --threads $T >> "$OUT" 2>> "${OUT%.out}.err"
done < "$LIST"
rm -f mitm_out/one_$$.txt
