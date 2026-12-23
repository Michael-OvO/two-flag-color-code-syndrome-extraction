# Independent review of the d ≤ 33 computation (2026-12-23)

One agent that had not worked on the computation wrote its own programs from the definitions: code generator (`mycode.py`), octagon profiles (`prof.cpp`), and an evaluator of the minimum in the reduction theorem (`t1.cpp`; `t1n.cpp` is a NEON version used for d = 25, 27). It also read `ft1.cpp`, `frontier2.py`, `export_plan.py`, `frontier_t1.py`, `decode.py` and `profiles_check.py` line by line.

Result: V_d = V_9 for every odd 11 ≤ d ≤ 33 is confirmed, given the reduction theorem (T1).

| part | reproduced with the new programs |
|---|---|
| codes: n, rank = (n−1)/2, even overlaps, distance d | every odd d ≤ 33 |
| octagon profiles, all 256 patterns, all octagons | every odd d ≤ 33, 0 differences |
| minimum of T1 with the least allowed tolls is d | every odd d ≤ 27 |
| input plans of `ft1.cpp`: codes, options, tolls; hashes as in the cluster logs | every odd d = 17..33 |
| valid sets from the single-octagon conditions equal the certified lists | d = 5, 7, 9, 11 |

For d = 29, 31, 33 the minimum rests on the cluster runs of `ft1.cpp` (2^32 to 2^36 states).

`./run.sh` repeats the review up to d = 21 in under two minutes (output of 2026-12-24: `logs/run_all.log`); `./run.sh 25` goes further. `logs/run1.log` to `run3.log` and `ft1_25.log` are the logs of the review itself.

Weaknesses of `ft1.cpp` that the review found; none of them affected a recorded run:

- It does not check that the plan file opened, was complete, or uses only open positions. The audit of the plans covers this.
- "Result d" is one-sided: a plan with a missing block would also give d, and the control only shows that the run is not vacuous. The audit of the plans covers this too.
- Peak memory is about four times the number of states in bytes.

`ft1.cpp` is left unchanged because the cluster logs record its hash.
