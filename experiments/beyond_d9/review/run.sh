#!/bin/sh
# Independent review of the d <= 33 computation (code of a second author, see ../README.md).
# usage: ./run.sh [DP_MAX]   (default 21; the minimum is evaluated for d <= DP_MAX, 2^(d+3) bytes, all else for d <= 33)
# Builds and writes in review/work, which git ignores.
set -e
max=${1:-21}; here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../../.." && pwd); py=$root/.venv/bin/python
mkdir -p "$here/work"; cd "$here/work"
export PYTHONPATH="$here:$here/../scripts:$here/../r5:$root"
CXX="${CXX:-c++} -O3 -march=native -std=c++17 -pthread"
$CXX -o prof ../prof.cpp; $CXX -o t1 ../t1.cpp; $CXX -o ft1_repo ../../scripts/ft1.cpp
echo "== codes"; "$py" ../validate_code.py
echo "== octagon profiles, own program"
for d in 5 7 9 11 13 15 17 19 21 23 25 27 29 31 33; do "$py" ../run_prof.py $d > /dev/null; done
"$py" ../check_prof.py
echo "== audit of the plans given to ft1.cpp"
for d in 17 19 21 23 25 27 29 31 33; do
  "$py" ../../r5/frontier2.py plan $d hyp 4 sub plan_${d}_sub.txt > /dev/null
  "$py" ../../r5/frontier2.py plan $d hyp 4 ctrl plan_${d}_ctrl.txt > /dev/null
  "$py" ../audit_plan.py $d plan_${d}_sub.txt; "$py" ../audit_plan.py $d plan_${d}_ctrl.txt ctrl
  for m in sub ctrl; do                       # the plans are those of the recorded cluster runs
    h=$("$py" -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest()[:16])" plan_${d}_$m.txt)
    grep -q "d=$d $m $h" ../../r5/logs/hypdp-*.log && echo "plan d=$d $m: hash as in the cluster log"
  done
done
echo "== minimum of the reduction theorem: own program (d), ft1.cpp (d, d - 1)"
d=17; while [ $d -le "$max" ]; do
  ./t1 code_${d}_A.txt tab_${d}_A.txt 4 0 0; ./ft1_repo plan_${d}_sub.txt 4; ./ft1_repo plan_${d}_ctrl.txt 4; d=$((d + 2))
done
echo "== random tables and controls"
"$py" ../difftest.py 7 20; "$py" ../difftest.py 11 10; "$py" ../exh_controls.py 5; "$py" ../controls.py 13 4
