## 6. Results at d = 11

All statements of this section are VERIFIED BY COMPUTATION (exact searches, no sampling unless the word "sample" is
used). Commands are run in `work/`; `$PY` is the repo's `.venv` python with `PYTHONPATH=../tree`.

### 6.1 The 14,592 D9-valid schedules are valid at d = 11

**Result R1.** For every schedule of $V_9$ (`certify/results/d9_valid.txt.gz`, SHA-256 d9a6ef0a...) there is no bad set
of at most 10 faults at $D_{11}$.

| method | scope | command | output |
|---|---|---|---|
| A (toll tables + oracle) | all 14,592 (10,048 distinct tables) | `./kdp11 --distance 11 --list v9.txt --threads 5 --witness --out a_v9_d11.out` | `"n_valid": 14592, "min_weight_histogram": {">=11": 14592}, "dfs_nodes": 25056924897, "dfs_nodes_max": 12336287, "time_check_s": 196.73` |
| B (block decoupling on columns) | all 14,592, one by one | `./blk11 --distance 11 --check-list v9.txt --threads 5 > b_v9_d11.out` | `"max_weight": 10, "n_valid": 14592, "n_bad": 0, "options_max": 130, "nodes_total": 45028867968, "nodes_max": 17436489, "time_s": 1369.08` |
| Stim (physical circuit, exact DEM search, Exp. A, X sector) | STIM_SCOPE | `$PY stim_shard.py v9.txt stim_out/v9_A_$k.jsonl $k 5 10 A` ($k=0..4$, repeated) | STIM_OUTPUT |
| C (plain meet in the middle) | MITM_SCOPE | `./mitm11 --distance 11 --check-list mitm_s$i.txt --threads 1` | MITM_OUTPUT |

`cut -c1-21 b_v9_d11.out | sort | cmp - cert_d9.txt` is silent: the list proved VALID by B is the certified D9 list.

### 6.2 The 3,072 schedules of $V_7\setminus V_9$ have minimum bad weight exactly 10 at d = 11

**Result R2.** For each of the 3,072 schedules that are D7-valid but not D9-valid, $w^*_{D_{11}}=10$: there is no bad
set of at most 9 faults, and there is one of exactly 10 faults, which lies in a single weight-8 gadget plus data
faults (in the witnesses produced by Method A: seven data faults and three faults of the gadget of row 4 = oct(0,1),
namely 3 ancilla faults in 2,160 cases, 2 ancilla + 1 flag-measurement fault in 768, 1 + 2 in 144).

```
$ ./kdp11 --distance 11 --list v7not9.txt --threads 5 --witness --out a_v7not9_d11.out
{"n_schedules": 3072, "distinct_tables": 2288, "n_valid": 0, "min_weight_histogram": {"10": 3072},
 "single_block_min_histogram": {"10": 3072}, "witness_blocks_histogram": {"1": 3072}, "exact_minimum": true}
$ ./blk11 --distance 11 --check-list v7not9.txt --threads 5 --max-weight 9  > b_v7not9_d11_w9.out
{"max_weight": 9, "n": 3072, "n_valid": 3072, "n_bad": 0, "nodes_total": 1154665472}
$ ./blk11 --distance 11 --check-list v7not9.txt --threads 5 --max-weight 10 > b_v7not9_d11_w10.out
{"max_weight": 10, "n": 3072, "n_valid": 0, "n_bad": 3072}
$ $PY pyverify11.py d11_code.txt a_v7not9_d11.out 10 --expect-size 10
pyverify11 a_v7not9_d11.out W=10: VALID=0 BAD=3072; all 3072 witnesses are genuine bad sets of size <= W; sizes {10: 3072};
   number of weight-8 gadgets touched {1: 3072}
$ $PY pyverify11.py d11_code.txt b_v7not9_d11_w10.out 10 --expect-size 10        (same statement for B's witnesses)
```
Example (first line of `a_v7not9_d11.out`): `1D2DDD1DDD2D 20673415 BAD 10 q6 q10 q15 q34 q44 q54 q65 g4.2 g4.5 g4.9`.
STIM_GAP

So within $V_7$ the picture at $d=11$ is the picture at $d=9$ shifted by two: 14,592 schedules reach the full
distance, 3,072 lose exactly one unit.

### 6.3 The full 954 x 8! space: $V_{11}=V_9$, $|V_{11}|=14{,}592$

**Result R3.** Among all 38,465,280 schedules exactly 14,592 are valid at $d=11$, and they are exactly the D9-valid
schedules. Every other schedule has an explicit bad set of 8, 9 or 10 faults inside one weight-8 gadget plus data
faults:

| single-block minimum at $D_{11}$ | 8 | 9 | 10 | $\ge11$ |
|---|---|---|---|---|
| schedules | 4,677,120 | 23,633,152 | 10,140,416 | 14,592 |

This is the D9 histogram $\{6: 4{,}677{,}120,\ 7: 23{,}633{,}152,\ 8: 10{,}140{,}416,\ 9: 14{,}592\}$ shifted by two
(explained in Section 7).

```
$ ./kdp11 --distance 11 --sweep --threads 5 --out sweepA_d11.txt
{"mode": "sweep", "distance": 11, "n_schedules": 38465280,
 "single_block_min_histogram": {"8": 4677120, "9": 23633152, "10": 10140416, "11": 14592},
 "single_block_survivors": 14592, "survivor_distinct_tables": 10048, "survivor_min_weight_histogram": {"11": 14592},
 "n_valid": 14592, "dfs_nodes": 25056924897, "dfs_nodes_max": 12336287, "time_single_block_s": 1.88, "time_dfs_s": 180.69}
$ sort sweepA_d11.txt | cmp - cert_d9.txt        (silent: identical to the certified D9 list)
```

*Certificate-style run (generator A, checker B).* One line per schedule, `V` or `W` + explicit faults; the checker
verifies each witness by direct XOR on its own columns and counts coverage:
```
$ ./kdp11 --distance 11 --sweep --stream --threads 3 | tee >(shasum -a 256 > stream_d11.sha256) \
    | ./blk11 --distance 11 --verify-stream --defer-valid --threads 3 > bstream_valid_d11.txt
{"mode": "witness-stream", "internal_errors": 0, "witness_size_histogram": {"8": 4677120, "9": 23633152, "10": 10140416}}
{"mode": "verify-stream", "distance": 11, "max_weight": 10, "lines": 38465280, "witnesses_verified": 38450688,
 "valid_claims": 14592, "malformed_or_bad_lines": 0, "duplicates": 0, "missing": 0, "exhaustive_deferred": true,
 "witness_size_histogram": {"8": 4677120, "9": 23633152, "10": 10140416}, "certified": true}
stream SHA-256 20fb88b377b8ed1ae3a5fe19b91b3c03faa906c399e8d9d4bf5b745f2cb8bd7c
valid-claim list (sorted) SHA-256 d9a6ef0a3221dd72217eb639e76be7b3dc563ba9f2e4d62df92c5c9955323aef  (= certified D9 list)
```
The 14,592 `V` claims are the lines proved VALID by B in Section 6.1 (`--defer-valid` only avoids repeating that
23-minute run inside the pipe). Together: every one of the 38,465,280 schedules is either an explicit bad set of at
most 10 faults verified by XOR (38,450,688), or proved valid by Method B (14,592) and, independently, by Method A.

Third implementation of the single-block filter (Python: the repo's Python toll tables + the PyOracle profiles):
```
$ $PY structure11.py
D11 single-block minimum histogram over 954 x 8! (Python): {8: 4677120, 9: 23633152, 10: 10140416, 11: 14592}
D11 single-block-passing schedules: 14592; equal to the certified D9-valid list: True
```

Negative controls for the checker (26 corrupted inputs at $d=11$: a fault dropped, a data qubit changed, an ancilla
fault moved, a repeated fault, a witness transplanted to another schedule, a duplicate line, a malformed $\pi$, a
non-canonical placement, a false `V` claim, an incomplete stream): all rejected (`neg/`, output in Section 9).

### 6.4 Minimum bad weights of the failing schedules: what is exact and what is not

* $V_7\setminus V_9$ (3,072): exactly 10 (R2; two exact methods, lower and upper bound).
* The other 38,447,616 invalid schedules: the table of R3 gives verified **upper bounds** (8, 9, 10). They are not the
  minimum bad weights: bad sets that use several gadgets are often much smaller. On a uniform random **sample** of 2,000
  schedules (seed 20261130) the exact minimum (Method A, full search) is

  | exact $w^*_{D_{11}}$ | 4 | 5 | 6 | 7 | 8 | 9 | 10 | $\ge 11$ |
  |---|---|---|---|---|---|---|---|---|
  | random sample (2,000) | 15 | 103 | 367 | 810 | 421 | 274 | 8 | 2 |
  | single-block minimum, same sample | | | | | 240 | 1,196 | 562 | 2 |
  | number of gadgets in the minimum witness | 1: 50 | 2: 630 | 3: 756 | 4: 558 | 5: 4 | | | |

  (the two valid ones are members of $V_9$). On 1,000 "near-valid" schedules (a D9-valid schedule with one
  transposition in $\pi$ or a neighbouring placement; none of them valid): exact minimum $\{6: 4,\ 7: 201,\ 8: 63,\ 9: 512,\ 10: 220\}$,
  single-block minimum $\{9: 200,\ 10: 800\}$.
  The exact minimum-weight histogram over the whole space was **not** computed (the full search on every invalid table
  is far more expensive than on valid ones; the repo's own $d=9$ minimum stage already exceeded its time cap).
* So, as at $d=7$ and $d=9$, multi-block bad sets lower $w^*$ of many invalid schedules, but they never decide
  validity: the schedules passing all single-block conditions are exactly the valid ones (Fact 7.3).

### 6.5 Cross-validation of A against B on invalid schedules at d = 11

For the 3,000 sample schedules above, Method A's exact minimum $m$ was checked by Method B from both sides
(`xval/`): B says BAD at $W=m$ with a witness of exactly $m$ faults, and VALID at $W=m-1$.

| $m$ | 4 | 5 | 6 | 7 | 8 | 9 | 10 | $\ge11$ |
|---|---|---|---|---|---|---|---|---|
| schedules | 15 | 103 | 371 | 1,011 | 484 | 786 | 228 | 2 |
| B at $W=m$: BAD | 15 | 103 | 371 | 1,011 | 484 | 786 | 228 | (VALID at 10: 2) |
| B at $W=m-1$: VALID | 15 | 103 | 371 | 1,011 | 484 | 786 | 228 | |

5,998 verdicts, no disagreement. All 2,998 witnesses of A and all 2,998 witnesses of B pass `pyverify11.py`
(independent Python propagation of every named fault).
