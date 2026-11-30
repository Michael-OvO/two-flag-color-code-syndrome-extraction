## 12. Files and reproduction

Everything is under `/private/tmp/claude-501/-Users-michael--claude-spares-spare-lFDNxC/77eb55f4-ba99-49a6-bd34-777660ee8e1b/scratchpad/research_d11/`
(`tree/` = private copy of commit 7b9b4ef; `work/` = sources, inputs and outputs of this study). The repository was
not modified.

| file (in `work/`) | role |
|---|---|
| `gen488.py` | generator of the family (Definition 1.1); `d11_code.txt`, `d13_code.txt` = its output |
| `validate_code.py`, `dist11.cpp` | code validation and exact distance (Prop. 1.4) |
| `kdp11.cpp` | Method A (list mode, sweep, witness stream, profiles) |
| `blk11.cpp` | Method B (list mode, stream verifier) |
| `mitm11.cpp` | Method C (plain meet in the middle) |
| `pyoracle.py`, `structure11.py`, `checks11.py`, `d13.py` | Python oracle, profiles, block types, single-block sweep, small checks |
| `pyverify11.py` | independent witness verifier (pure Python propagation of each fault) |
| `stim_d11.py`, `stim_shard.py` | drivers for the repo's `twoflag_stim` at $d=11$ |
| `v9.txt`, `v7.txt`, `v7not9.txt`, `cert_d{5,7,9}.txt` | the certified lists (from `tree/certify/results/*.txt.gz`) |
| `a_*.out/.err`, `b_*.out/.err`, `sweepA_d*.txt`, `stream_d*.err`, `bstream_*`, `cc_d*.json`, `xval/`, `neg/`, `stim_out/`, `mitm_*.out/.err`, `structure11.log/.json` | outputs quoted in this report |

Build: `clang++ -std=c++20 -O3 -o kdp11 kdp11.cpp` (same for `blk11`, `mitm11`, `dist11`); Apple clang 21.0.0, arm64.
Every long run was started under `perl -e 'alarm N; exec @ARGV'` (hard limit), with at most 5 worker threads plus one
auxiliary process.

Commands, in order (run in `work/`, `PY=.../.venv/bin/python`, `export PYTHONPATH=../tree`):

```
$PY gen488.py ../tree                                   # Fact 1.3
$PY validate_code.py 60,61,62,63,64,65,66,67,68,69,70   # Prop. 1.4, method 1
./dist11 d11_code.txt 5                                 # Prop. 1.4, method 2 (about 2 min on 5 threads)
for d in 5 7 9; do ./kdp11 --distance $d --sweep --threads 5 --out sweepA_d$d.txt; done      # validation of A
./kdp11 --distance 11 --list v9.txt --threads 5 --witness --out a_v9_d11.out                 # R1 (A), 3.3 min
./kdp11 --distance 11 --list v7not9.txt --threads 5 --witness --out a_v7not9_d11.out         # R2 (A), 8 s
./kdp11 --distance 11 --sweep --threads 5 --out sweepA_d11.txt                               # R3 (A), 3 min
./blk11 --distance 9 --check-list v9.txt --threads 5 ; ... (Section 4)                       # validation of B
./blk11 --distance 11 --check-list v9.txt --threads 5 > b_v9_d11.out                         # R1 (B), 23 min
./blk11 --distance 11 --check-list v7not9.txt --threads 5 --max-weight 9  > b_v7not9_d11_w9.out    # R2 (B), 21 s
./blk11 --distance 11 --check-list v7not9.txt --threads 5 --max-weight 10 > b_v7not9_d11_w10.out   # R2 (B), 2 min
for d in 5 7 9; do ./kdp11 --distance $d --sweep --stream --threads 3 | tee >(./certcheck_repo --distance $d --threads 1 \
     [--defer-exhaustive] > cc_d$d.json) | ./blk11 --distance $d --verify-stream --threads 2 > bstream_valid_d$d.txt; done
./kdp11 --distance 11 --sweep --stream --threads 3 | tee >(shasum -a 256 > stream_d11.sha256) \
     | ./blk11 --distance 11 --verify-stream --defer-valid --threads 3 > bstream_valid_d11.txt     # R3 stream, 9 min
$PY structure11.py ; $PY checks11.py                    # Section 7
$PY pyverify11.py d11_code.txt <out> 10                 # witness verification of any output file
./kdp11 --distance 11 --list rand2000.txt --threads 5 --witness --out a_rand2000_d11.out ; (same for near1000)   # 6.4
for m in 4..10: ./blk11 --distance 11 --check-list xval/m$m.txt --max-weight $m ; ... --max-weight $((m-1))     # 6.5
$PY stim_shard.py v9.txt stim_out/v9_A_$k.jsonl $k 5 10 A        # k = 0..4, repeated until complete (Stim)
./mitm11 --distance 11 --check-list mitm_s$i.txt --threads 1     # Method C sample
```
