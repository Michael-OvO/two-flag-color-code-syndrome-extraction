# certify: a computer-assisted proof of the two-flag schedule counts

This directory holds a small, independent checker, `certcheck`, which turns the
exhaustive sweep of `twoflag/` into a certificate that can be audited without
trusting any of the `twoflag` code or mathematics: the toll-table
decomposition, the `M` table, the S_8 relabeling lemma, and the orbit
bookkeeping.

## The statement

Consider the 4.8.8 color codes D5, D7 and D9. Each weight-8 check is measured
by a two-flag gadget with schedule (P, pi), and the weight-4 checks use the fixed
single-flag gadget `d0 F d1 d2 F d3`. The model has one noisy round and a
perfect later syndrome readout, in the X sector.

Here:
- P is one of the 954 canonical placements of the two flags' CNOTs among the 8
  data CNOTs.
- pi is a permutation of the 8 data CNOTs. Data CNOT number g (in time order)
  touches support qubit `pi[g]`.
- The same schedule (P, pi) runs on every weight-8 check.

A schedule **preserves distance d** if no set of fewer than d single faults
has all three of these properties:
- zero syndrome
- zero flags
- a nontrivial logical effect

**Certified:** for each d in {5, 7, 9}, every one of the 954 × 8! =
38,465,280 schedules was decided individually:

| d | preserve d (valid) | do not preserve d (each with a verified bad set) |
|---|---:|---:|
| 5 | **794,880** | 37,670,400 |
| 7 | **17,664** | 38,447,616 |
| 9 | **14,592** | 38,450,688 |

The valid sets are `results/d{5,7,9}_valid.txt.gz`. Each file holds sorted lines
`<placement> <pi>`, and the SHA-256 of the uncompressed text is:

| d | SHA-256 of the sorted valid list |
|---|---|
| 5 | `418f3cd9fcf53c9399ff5251e2b8134e9e8aa23f29bcd776b13c366637254f1b` |
| 7 | `f28b3a49af42391ed734f110870bd8e2b6c030699c17e67391dadffc7ac6cd44` |
| 9 | `d9a6ef0a3221dd72217eb639e76be7b3dc563ba9f2e4d62df92c5c9955323aef` |

These lists are identical to the `twoflag` sweep results in
`twoflag/results/d*_valid.csv.gz`. That match is recorded as
`matches_twoflag_results`. It is a consistency check only, not part of the proof.

## How it works

```
twoflag/cpp/twoflag.cpp --witness-stream   (UNTRUSTED generator)
      |  one line per schedule:  "<P> <pi> V"   or   "<P> <pi> W <faults...>"
      v
certify/certcheck.cpp                      (TRUSTED checker, independent code)
```

The generator uses the `twoflag` decomposition to decide each schedule:
- For an invalid schedule it emits an explicit bad set. The decomposition gives
  a pattern-level violation. The generator then makes it concrete with the
  argmin fault subsets of the κ table and a shortest-path tree of `M`, and adds
  the flag-measurement faults the residual flags need.
- For a valid schedule it emits `V`.

Fault names in the stream (the header of `certcheck.cpp` is their definition):

| token | fault |
|---|---|
| `q<i>` | X error on data qubit i |
| `f<row>.<k>` | flipped measurement of flag k of check `row`. k = 0 for a weight-4 check; k = 0 or 1 for the flag labelled `1` or `2` in the canonical placement string of a weight-8 check |
| `g<row>.<p>` | X error on the syndrome ancilla of check `row`, just before its event p (the 0-based position in the gadget's CNOT sequence) |

`certcheck` rebuilds everything it needs from the problem statement, in its own
code:
- the check supports;
- a validation that the supports define a self-dual CSS code with k = 1, n odd
  and even-weight checks;
- the 954 placements, by filtering all 3^12 strings;
- the Lehmer rank of pi;
- the fault effects, by propagating each X fault CNOT by CNOT.

`certcheck` then does three things:
1. **Witnesses.** For every `W` line it XORs the effects of the listed faults.
   It accepts the line only if all of these hold:
   - the result is exactly "zero syndrome, zero flags, odd parity";
   - the faults are distinct;
   - there are fewer than d of them;
   - every fault exists for that schedule.
2. **Valid claims.** For every `V` line it proves the claim itself: it must
   find no bad set of fewer than d faults. It has two exact methods for this,
   the *block method* and the *plain search*, described below. A certificate
   needs both on every valid schedule.
3. **Coverage.** It checks that each of the 38,465,280 schedules (placement,
   pi) appears exactly once, and that every line parses.

The certificate holds only if all three pass with zero exceptions. A count of
"valid" is certified only when it equals the number of `V` lines proved by the
block method, the number confirmed by the plain search, and 38,465,280 minus
the number of verified witnesses.

## Why this is a proof

**Soundness of "invalid".** A verified witness is a set of fewer than d faults
whose combined effect is a nontrivial undetected logical. Checking this takes
one XOR per fault over effects computed directly from the circuit definition.
Nothing produced by the generator is trusted beyond the fault list itself.

The logical criterion is "odd parity". `certcheck` verifies at startup that:
- all checks commute (even overlaps);
- n is odd;
- every check has even weight;
- n − 2·rank = 1.

Then ker H = rowspace ⊕ {0, 1^n}. A zero-syndrome X error is therefore a
nontrivial logical if and only if it has odd weight, which is when it
anticommutes with Z^n.

**Completeness of "valid".** Each fault has a *key*: its parity bit, syndrome
bits and flag bits packed into one word. A set of faults is bad exactly when
its keys XOR to 1 (odd parity, nothing else). For a bound W (W = d − 1 for a
`V` claim) both methods decide, for one schedule, whether some set of at most
W faults is bad. When either one answers "yes" it also produces the set, and
`certcheck` reports it only after XORing its keys. So a `BAD` verdict rests on
neither method.

*The plain search* (`--method mitm`, section 7 of `certcheck.cpp`) is a
meet-in-the-middle enumeration. Its argument is one lemma:

1. A smallest bad set never contains a fault with key 0 or two faults with
   equal keys, because removing them keeps the XOR. So it is enough to look at
   sets of distinct nonzero keys.
2. Such a set of at most W keys splits into parts A and B with at most
   L = ⌈W/2⌉ and R = ⌊W/2⌋ keys, and xor(A) ⊕ xor(B) = 1. Conversely, parts
   A and B with these sizes and this XOR give the bad set A △ B of at most W
   keys.
3. So a bad set of at most W faults exists exactly when some value is reached,
   up to the parity bit, by the XOR of a set of at most L keys and by the XOR
   of a set of at most R keys, with opposite parities. `certcheck` enumerates
   every set of at most L keys, files it under its XOR without the parity bit,
   and looks for such a meeting.

At D9 that is 187 distinct nonzero keys and 50,422,494 sets of at most 4 keys
per schedule. The values are compared exactly, as 64-bit words.

*The block method* (`--method block`, the default; section 8) uses the
structure of the keys: the flag bits of a check are touched only by the faults
of that check's gadget. It works on the fault list cut into the data faults and
one *block* per gadget, and it tests on the keys of every schedule that this
structure holds (hypotheses H0–H2 in the source). If one of them fails, the
method gives no verdict and the program stops.

1. Once per run it tabulates, for every syndrome-and-parity value, the smallest
   number of data faults with that XOR, up to 5 faults (2,138,410 sets at D9).
2. Per schedule and per block it enumerates **all** subsets of the block's
   faults (2^14 for a weight-8 gadget, 2^7 for a weight-4 gadget; 100,608
   subsets per D9 schedule). It keeps, for each XOR value without flag bits,
   the smallest subset, unless as few data faults give the same value.
3. It then tries every choice of at most one kept subset per block with total
   size at most W and asks the table whether data faults complete the choice
   to a bad set within the bound.

The source proves in five short lemmas (B1–B5) that this finds a bad set of at
most W faults whenever one exists.

**Coverage.** Each schedule is identified by certcheck's own (placement index,
Lehmer rank). An array of 38,465,280 counters must end with every entry equal
to 1.

**What has to be trusted (the trusted computing base):**
- `certcheck.cpp`, about 2,180 lines: about 520 comment lines, 475 lines of
  self-test and a FIPS 180-4 SHA-256. Its header lists what each kind of
  verdict rests on. The SHA-256 is checked against the standard test vectors
  and against Python's `hashlib` on every valid list; no verdict depends on it.
- The C++ compiler and the hardware.
- The bookkeeping in `run_certification.py`. The plain search runs on the valid
  list in shards with `certcheck --check-list` (one shard for D5 and D7, three
  for D9). The driver checks that the shards are exactly the contiguous slices
  of the valid list, by recomputed slice hashes, that every line came back
  `VALID`, and that the counts of both methods equal the number of `V` claims.
  For the `gap` stage it also forms the set difference of two valid lists, and
  it certifies the gap statement only if both of these lists are certified.

**How independent the two methods are.** Neither method shares code with the
generator. The plain search also shares no idea with it: it knows nothing about
gadgets, tables or symmetry. The block method does share its central idea with
the generator (per gadget, the cheapest fault sets that leave no flag; combined
through a table of the data-qubit code), although it derives it from the bit
positions of its own keys and tests the hypotheses on every schedule. A reader
who doubts that idea itself is answered by the plain search, which is why the
certificate requires both methods on every valid schedule and requires them to
agree.

The generator, the `twoflag` Python package, the decomposition theorem and the
relabeling lemma are **not** trusted. A bug in any of them could only make
certcheck reject the certificate. No κ-distinct-representative reduction was
used: every valid schedule was proved individually, by both methods.

**Tests.** `certcheck --self-test` compares both methods with a brute-force
enumeration on hand-made and random fault lists (bad sets spread over six
gadgets, block subsets of 7 and 14 faults, data sets beyond the table). It
also tests two things directly:
- The plain search examines every bucket of its sort. One meeting is planted
  among 40,000 keys that otherwise have none, in each of the 16 buckets in
  turn, once at the bucket's first entry and once at its last, and each must
  be found.
- The block method refuses a verdict when its hypotheses fail. Each clause of
  H0–H2 is violated alone, on a fault list where every other clause holds, and
  must be reported under its own name.

`certify/tests/test_certcheck.py` checks that certcheck rejects each of the
following:
- truncated witnesses;
- repeated faults;
- out-of-range qubits, positions and flags;
- non-canonical placements;
- non-permutations;
- false `V` claims, which it refutes with an explicit bad set, by either method;
- duplicated and missing schedules.

It also checks that the two methods give the same verdicts on random schedules
for every bound, and runs the complete D5 stream.
`certify/tests/test_run_certification.py` checks the driver's bookkeeping: a
missing shard, a wrong slice hash, shards of two different splittings, a stage
run with the wrong method or on other sources, and valid lists that are not
nested each prevent `certified`; the gap statement is certified only if both
valid lists it is built from are.

## Scope: what is *not* certified

- **The physical model.** The certificate is about the fault-column model: one
  noisy round of X-check gadgets, a perfect later syndrome readout, the X
  sector, single-location Pauli faults counted once each, XOR flags, and a
  decoder that sees the full flag pattern. How this model relates to circuits
  is argued separately:
  - the realisability and scope assumptions are in the `twoflag/verify.py`
    docstring;
  - the Stim circuits in `twoflag_stim` agree with the model on 1,689 cases,
    plus the D9 rows tested in `tests/twoflag/test_cross_stim.py`;
  - the Z sector follows by self-duality (`RESEARCH_LOG.md`, claims C2 and C3,
    and C16 for the definition used).
- **Conventions.** The codes' support order defines "local index", so the counts
  are relative to that labelling. Schedules that are fault-equivalent are
  counted as distinct circuits.
- **Supplementary minimum weights.** `results/d{5,7}_minimum_witnesses.json`
  give, for every invalid schedule, a *minimum-weight* witness according to the
  generator. certcheck verifies each one, so the histograms below are certified
  **upper bounds** on the minimum bad-set weight. The matching lower bounds rest
  on the generator's DP and are not certified. For valid schedules, the lower
  bound d is certified.
- **Exact weight 8 on D7-valid minus D9-valid.** The `gap --distance 9` stage
  does certify one family of lower bounds: for each of the 3,072 schedules
  that are valid at d = 7 but not at d = 9, `certcheck --max-weight 7` must
  find no bad set of at most 7 faults. The D9 stream holds a verified bad set
  of fewer than 9 faults for each of them, so the minimum bad-set weight of
  each is exactly 8. The same statement is false one step down (schedules
  valid at d = 5 but not at d = 7 have minimum weight 5 or 6), so
  `gap --distance 7` fails.

## Results and timings

`results/certificate_summary.json` is the record: counts, coverage, witness
histograms, the SHA-256 of each stream and valid list, the source hashes and
the timings of the run that produced it.

Two names in it need a warning. In the summary, `valid_proved_by_block_method`
is the number of valid claims proved by the block method and
`valid_exhaustively_verified` is the number confirmed by the plain search; the
second name is kept from certcheck 1 because the report cites it. In the raw
stream stage file `d{d}_stream.json`, the key `valid_exhaustively_verified` of
certcheck's own output is the number of `V` claims certcheck proved inline, by
whichever method it was run with, which in the stream stage is the block
method.

The stream is deterministic, so these values do not depend on the machine or
on the number of threads:

| d | stream bytes | witness sizes (count) |
|---|---:|---|
| 5 | 1,577,558,424 | 2: 740,328 · 3: 5,423,640 · 4: 31,506,432 |
| 7 | 2,007,237,699 | 4: 196,312 · 5: 2,297,672 · 6: 35,953,632 |
| 9 | 2,417,934,975 | 6: 196,312 · 7: 2,297,672 · 8: 35,956,704 |

**Status of `results/`.** The stage files in `results/` were written by
certcheck 1.0, which had the plain search only. `summarize` certifies only
stages that ran on the present sources and with both methods, so all stages
have to be run again (see Reproduce) before the summary says `certified` for
certcheck 2.0. Until then `proof/checks/certificate_summary.py` reports the
missing block-method proofs and the source hash mismatch.

Cost of the two methods, measured with one thread on sample lists (Apple M5
Pro, machine shared with other jobs):

| sample | bound W | block method | plain search |
|---|---:|---:|---:|
| 64 D9-valid schedules | 8 | 0.06 s | 11.0 s |
| 64 schedules valid at d = 7 but not at d = 9 | 7 | 0.02 s | 11.0 s |
| the same, all with a bad set of 8 faults | 8 | 0.03 s | 7.5 s |
| 256 D7-valid schedules | 6 | 0.013 s | 0.19 s |

The block method proves all 14,592 D9-valid claims inside the stream stage in
a few seconds. The plain search needs about 0.2 core-seconds and 0.4 GB of
memory per thread for one D9 schedule, which is why the D9 list is cut into
shards; for small bounds (D5, or W ≤ 4) it is the faster of the two.

Supplementary exact-minimum histograms over the whole 954 × 8! space. Every
witness was verified; "≥ d" is the certified valid count.

| d | 2 | 3 | 4 | 5 | 6 | ≥ d |
|---|---:|---:|---:|---:|---:|---:|
| 5 | 1,670,400 | 13,962,240 | 22,037,760 | | | 794,880 |
| 7 | | 924,216 | 9,490,528 | 22,297,824 | 5,735,048 | 17,664 |

## Reproduce

```
PY=.venv/bin/python
$PY -m certify.run_certification build                    # compiles both programs; certcheck self-test
$PY -m certify.run_certification stream --distance 5      # also 7 and 9: witnesses, coverage, block method
$PY -m certify.run_certification exhaustive --distance 5  # also 7: plain search on the valid list
for i in 0 1 2; do $PY -m certify.run_certification exhaustive --distance 9 --shard $i --nshards 3; done
$PY -m certify.run_certification gap --distance 9         # exact weight 8 on D7-valid minus D9-valid
$PY -m certify.run_certification gap --distance 9 --method mitm   # optional: the same by the plain search
$PY -m certify.run_certification minimum --distance 5     # optional
$PY -m certify.run_certification minimum --distance 7     # optional
$PY -m certify.run_certification summarize                # writes results/certificate_summary.json
$PY -m pytest certify/tests -q
```

Every stage runs as its own command; the driver kills its child processes on
timeout or Ctrl-C. The three D9 shards of the plain search are the long part:
about 15 core-minutes each at the 0.2 core-seconds per schedule measured
above. Every stage records the SHA-256 of both C++ sources, and `summarize`
certifies only if all stages ran on the current sources. When it does not
certify, `summarize` prints what is missing for each distance and the stage to
run (`not_certified_because`).

Options of the driver: `--threads N` (default: the environment variable
`TWOFLAG_THREADS`, else all cores) and `--results-dir DIR` (default
`certify/results`), which lets a run be tried without touching the recorded
certificate.

You can also run `certcheck` by hand:

```
clang++ -std=c++20 -O3 -o certcheck certify/certcheck.cpp
clang++ -std=c++20 -O3 -o twoflag_witness twoflag/cpp/twoflag.cpp
./certcheck --self-test
./twoflag_witness --distance 7 --witness-stream | ./certcheck --distance 7
./certcheck --distance 9 --check-list my_schedules.txt                 # lines "<placement> <pi>"
./certcheck --distance 9 --check-list my_schedules.txt --method mitm   # the plain search instead
./certcheck --distance 9 --check-list my_schedules.txt --max-weight 7  # no bad set of at most 7 faults?
```

## Files

- `certcheck.cpp`: the independent checker. The header comment defines the
  model, the fault names, the two modes and what each verdict rests on.
- `run_certification.py`: the driver. It never imports `twoflag`.
- `results/certificate_summary.json`: the certificate, with:
  - counts;
  - per-d coverage, witness histograms, stream and valid-list SHA-256;
  - the number of valid claims proved by each method;
  - timings;
  - tool source hashes, compiler version and git HEAD.
- `results/d{d}_stream.json`, `results/shards/d{d}_shard*of*.json`,
  `results/d{d}_gap_lower_bound*.json`, `results/d{d}_minimum_witnesses.json`:
  the raw stage outputs.
- `results/d{d}_valid.txt.gz`: the certified valid lists.
- `tests/test_certcheck.py`, `tests/test_run_certification.py`: the tests.
