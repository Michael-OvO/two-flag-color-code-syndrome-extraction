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

**Also certified**, each with its own `certified` flag in the summary. Both
are about the *minimum bad-set weight* of a schedule at distance d: the size of
its smallest set of faults with zero syndrome, zero flags and a nontrivial
logical effect.

| schedules | number | minimum bad-set weight | summary entry |
|---|---:|---|---|
| valid at d = 7, not at d = 9 | 3,072 | exactly 8 at d = 9, for every one | `distances.9.gap_exact_weight` |
| valid at d = 5, not at d = 7 | 777,216 | at d = 7: 5 for 269,760 of them, 6 for the other 507,456 | `distances.7.difference_min_weight` |

The section "The two statements about minimum weights" below says what each of
them rests on.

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

The exact rule is `distance_record` in `run_certification.py`. For each d the
flag `certified` is true only if all of this holds:
- the stream stage ran certcheck at distance d with the block method, without
  deferring, and certcheck reported `ok` with exit status 0;
- coverage: 38,465,280 lines, 0 missing, 0 duplicated, 0 malformed;
- verified witnesses + valid claims = 38,465,280;
- the block method proved every valid claim;
- the shard files of the plain search are exactly the contiguous slices of the
  valid list, each one a run of the plain search at distance d with the bound
  d − 1 on as many lines as its slice has, and every line came back `VALID`;
- every stage file was written by the two C++ sources that are on disk now.

The summary as a whole is certified if this holds for d = 5, 7 and 9 and
`certcheck --self-test` passes.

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
per schedule. The values are compared exactly: as 64-bit words when every key
fits in 61 bits (d ≤ 9), and as 128-bit words at d = 11.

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
most W faults whenever one exists. The same lemmas, with full proofs, are in
`report/proof/06_computation.tex`.

**Coverage.** Each schedule is identified by certcheck's own (placement index,
Lehmer rank). An array of 38,465,280 counters must end with every entry equal
to 1.

**What has to be trusted (the trusted computing base):**
- `certcheck.cpp`, about 2,180 lines: about 520 comment lines, 475 lines of
  self-test and a FIPS 180-4 SHA-256. Its header lists what each kind of
  verdict rests on. No verdict of certcheck (`VALID`, `BAD`, a witness
  accepted or rejected, coverage) depends on a hash.
- The C++ compiler and the hardware.
- The bookkeeping in `run_certification.py`, including the SHA-256 equalities
  it relies on (next paragraph). The plain search runs on the valid list in
  shards with `certcheck --check-list` (one shard for D5 and D7, three for
  D9). The driver checks that the shards are exactly the contiguous slices of
  the valid list, that every line came back `VALID`, and that the counts of
  both methods equal the number of `V` claims. For the `gap` and `difference`
  stages it also forms the set difference of two valid lists, reads certcheck's
  verdict lines, and certifies the statement only under the rules given below.
  The driver is not hashed in the stage files; the summary records the SHA-256
  of the driver that wrote it (`tools.driver`).

**The role of SHA-256.** The hashes are not only a record. The driver's rule
for `certified` contains these equalities of SHA-256 values, all computed by
Python's `hashlib`:

| equality | what it establishes |
|---|---|
| the `sources` of every stage file = the hashes of `certcheck.cpp` and `twoflag.cpp` on disk | the stage was run with the present sources |
| `slice_sha256` of every shard file = the hash of that slice of the valid list on disk | the plain search ran on exactly the valid list that the stream stage wrote |
| `gap_sha256` / `difference_sha256` of a gap or difference stage file (recorded as `gap_sha256` / `list_sha256` in the summary) = the hash of the difference of the two valid lists on disk | the stage ran on exactly that list |
| `verdicts_sha256` of the block-method run = that of the plain-search run (difference stage, each bound) | the two methods gave the same verdict on every schedule |
| the valid-list hash that certcheck computed in the stream stage = `hashlib`'s hash of the valid-list file | the file on disk is the list certcheck wrote (this also compares certcheck's own SHA-256 with `hashlib`) |

So the certificate assumes that `hashlib`'s SHA-256 is computed correctly and
that no two different files compared here have the same hash. certcheck's own
SHA-256 is checked against the standard test vectors in the self-test and
against `hashlib` on every valid list. One hash is a record and nothing else:
`stream_sha256`, since the witness stream is not stored.

**How independent the two methods are.** Neither method shares code with the
generator. The plain search also shares no idea with it: it knows nothing about
gadgets, tables or symmetry. The block method does share its central idea with
the generator (per gadget, the cheapest fault sets that leave no flag; combined
through a table of the data-qubit code), although it derives it from the bit
positions of its own keys and tests the hypotheses on every schedule. A reader
who doubts that idea itself is answered by the plain search, which is why the
certificate requires both methods on every valid schedule and requires them to
agree. The same holds for the two statements about minimum weights.

The generator, the `twoflag` Python package, the decomposition theorem and the
relabeling lemma are **not** trusted. A bug in any of them could only make
certcheck reject the certificate. No κ-distinct-representative reduction was
used: every valid schedule was proved individually, by both methods.

**Tests.** `certcheck --self-test` compares both methods with a brute-force
enumeration on hand-made and random fault lists (bad sets spread over six
gadgets, a block subset of seven faults, a block of 14 faults, data sets
beyond the table). It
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
`certify/tests/test_run_certification.py` checks the driver's bookkeeping.
- Counts: a missing shard, a wrong slice hash, shards of two different
  splittings, a stage run with the wrong method, at another distance, with
  another bound or on other sources each prevent `certified`.
- Gap and difference statements: each is certified only with the stage files
  of both methods. One method alone, a stage file that does not hold (a
  schedule without the required verdict, other sources, another list, another
  method, distance or bound, a failed run), the block-method file copied under
  the name of the plain search, valid lists that are not both certified, and,
  for the difference statement, two methods that disagree on a schedule or on
  the histogram each prevent `certified`.
- Real runs of the `exhaustive`, `gap` and `difference` stages on short lists.
- The recorded `results/certificate_summary.json` equals what the rules give
  for the stage files in `results/`.

## The two statements about minimum weights

Both statements are about lists formed from two certified valid lists, and
both use `certcheck --check-list --max-weight W`, which answers for each
schedule whether a bad set of at most W faults exists. Nothing in them rests
on the generator's minimum weights or on Stim.

**Exact weight 8 on D7-valid minus D9-valid** (`gap --distance 9`,
`distances.9.gap_exact_weight`). The list is the 3,072 schedules that are in
the D7 valid list and not in the D9 valid list.
- Upper bound: none of them is in the D9 valid list, so the D9 stream holds,
  for each, a verified bad set of fewer than 9 faults.
- Lower bound: at distance 9 with `--max-weight 7`, certcheck answers `VALID`
  on all 3,072, by the block method (`results/d9_gap_lower_bound.json`) and by
  the plain search (`results/d9_gap_lower_bound_mitm.json`).

So each has minimum bad-set weight exactly 8 at d = 9.

**Weights 5 and 6 on D5-valid minus D7-valid** (`difference --distance 7`,
`distances.7.difference_min_weight`). The list is the 777,216 schedules that
are in the D5 valid list and not in the D7 valid list. The statement "exactly
d − 1" is false here, which is why the `gap` stage accepts d = 9 only.
- Upper bound: none of them is in the D7 valid list, so the D7 stream holds,
  for each, a verified bad set of fewer than 7 faults.
- At distance 7 with `--max-weight 4`, certcheck answers `VALID` on all
  777,216. So each has minimum weight at least 5. (That these schedules are
  valid at d = 5 does not give this: validity at d = 5 is a statement about
  the code D5, not about D7.)
- At distance 7 with `--max-weight 5`, certcheck answers `VALID` on 507,456,
  which therefore have minimum weight exactly 6, and `BAD` on 269,760, which
  therefore have minimum weight exactly 5. Each `BAD` line prints a bad set
  of exactly 5 faults, which certcheck XORed before printing it.

Both runs were made on every schedule of the list by the block method
(`results/d7_difference_min_weight_block.json`) and by the plain search
(`results/d7_difference_min_weight_mitm.json`), and the two methods gave the
same verdict on every schedule at both bounds.

**The rule for `certified`** (`gap_record` and `difference_record` in
`run_certification.py`) is the same for both statements. All of this must
hold:
- the counts of both distances involved are certified (the list is a
  difference of the two valid lists, and the upper bound comes from the
  stream stage);
- the stage file of the block method exists and holds;
- the stage file of the plain search exists and holds;
- for the difference statement: the verdict hashes of the two methods are
  equal at both bounds, and so are their histograms.

A stage file *holds* if it says that certcheck ran with that method, at that
distance, with the required bound, on the present sources, on exactly the
list formed from the valid lists on disk, gave a verdict for every line with
exit status 0, and answered `VALID` on every line (gap stage, and the run with
the smaller bound of the difference stage).

One method alone does not certify either statement, for the reason given
under "How independent the two methods are". In the summary, the plain-search
run of the gap stage is stored under the key `plain_search_cross_check`; the
name dates from the time when that run was optional.

## Scope: what is *not* certified

- **The physical model.** The certificate is about the fault-column model: one
  noisy round of X-check gadgets, a perfect later syndrome readout, the X
  sector, single-location Pauli faults counted once each, XOR flags, and a
  decoder that sees the full flag pattern. certcheck knows nothing about
  circuits. How the model relates to circuits is the subject of the written
  proof, not of this directory:
  - `report/proof/01_model.tex` (Proposition "column model = one-round
    X-sector distance") and `report/proof/05_multiround.tex` (the corollary
    D(S) = w*(S) and Theorem T6 for repeated rounds) prove the link; `RESEARCH_LOG.md`, claims C2 and C3, and C16 for the definition
    used;
  - the Z sector follows by self-duality (same claims);
  - the Stim circuits of `twoflag_stim/` corroborate the link and are not
    part of any proof: see `twoflag_stim/README.md` for what was run.
- **Conventions.** The codes' support order defines "local index", so the counts
  are relative to that labelling. Schedules that are fault-equivalent are
  counted as distinct circuits.
- **Minimum weights of the other invalid schedules.**
  `results/d{5,7}_minimum_witnesses.json` give, for every invalid schedule, a
  *minimum-weight* witness according to the generator. certcheck verifies each
  one, so the histograms in "Results and timings" are certified **upper
  bounds** on the minimum bad-set weight. The matching lower bounds rest on
  the generator's DP and are not certified, except on the two lists of the
  section above. For valid schedules, the lower bound d is certified. There is
  no such stage file for d = 9.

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

**Status of `results/`.** Every stage file in `results/` was written by
certcheck 2.0 (source SHA-256 `90119e8d…e220`, generator `850bc132…d877`) on
2026-11-30, and the summary says `certified` for the counts and for both
statements about minimum weights. The stream, exhaustive, gap and minimum
stage files were written on 10 threads and committed in 18a6cfb; the two
difference stage files were written later the same day on 6 threads, with the
same sources. The summary is rewritten by every `summarize`; it records the
git head and whether `certify/` or `twoflag/` had uncommitted source changes
at that moment. Those two entries are a note. What ties a stage file to the
sources is the pair of SHA-256 values in it.

**certcheck 2.1 and the regression check.** certcheck 2.1 adds d = 11 (see
"d = 11" below). Its source differs from the one recorded in `results/`, so
`summarize` would no longer accept the committed stage files as current, and
`tests/test_run_certification.py` marks the test that rebuilds the recorded
summary as an expected failure while the sources differ. The committed files
are left as they are. Instead, every d = 5, 7, 9 stage (stream, exhaustive with
the 3 D9 shards, gap and difference by both methods, summarize) was re-run
with certcheck 2.1 (source SHA-256 `ca206baa…1257`) into a scratch directory.
That ran on a Duke DCC compute node (Xeon Platinum 8562Y+, 16 threads, g++
11.5). Then

```
python -m certify.compare_regression certify/results_regression
```

compared 135 result fields with `results/`: counts, coverage, witness
histograms, stream bytes and SHA-256, valid-list SHA-256, the SHA-256 of each
shard slice, the verdict hashes of the difference stage by both methods, the
gap list hash and confirmed counts by both methods, and every `certified`
flag. All 135 were identical, and the re-run summary says `certified`.
Timings, thread counts, tool versions and source hashes are not compared.
`tests/test_regression.py` tests the comparison and, when
`certify/results_regression/certificate_summary.json` exists, repeats it. The
directory is ignored by git. To redo the check after a change to certcheck,
run the commands of "Reproduce" with `--results-dir certify/results_regression`
and then the command above.
`proof/checks/certificate_summary.py` re-checks the summary and the gap and
difference stage files.

Cost of the two methods in the recorded runs (Apple M5 Pro, machine shared
with other jobs): wall-clock time of each run on the stated number of threads.
Every figure is in `results/certificate_summary.json` and in the stage files.

| list | schedules | d | bound W | block method | plain search | threads |
|---|---:|---:|---:|---:|---:|---:|
| D5 valid list | 794,880 | 5 | 4 | 1.467 s | 1.102 s | 10 |
| D7 valid list | 17,664 | 7 | 6 | 0.111 s | 1.745 s | 10 |
| D9 valid list | 14,592 | 9 | 8 | 1.179 s | 419.032 s | 10 |
| D7-valid minus D9-valid (gap) | 3,072 | 9 | 7 | 0.106 s | 92.263 s | 10 |
| D5-valid minus D7-valid (difference) | 777,216 | 7 | 4 | 7.921 s | 6.824 s | 6 |
| the same | 777,216 | 7 | 5 | 8.715 s | 113.571 s | 6 |

For the valid lists the block-method time is the time certcheck spent on the
`V` claims inside the stream stage (`timings_s.block_method`), and the
plain-search time is the sum over the shards
(`timings_s.exhaustive_total_wall`; at D9 the three shards took 123.955,
147.439 and 147.638 s).

At D9 the plain search therefore cost 419.032 s × 10 threads / 14,592 = 0.29
core-seconds per valid schedule (0.30 on the gap list), and 21 to 25
core-minutes per shard. It holds one 8-byte entry per set of at most 4 keys,
which is 50,422,494 × 8 bytes = 0.4 GB per thread. This is why the D9 list
is cut into shards. At the bound W = 4 (the D5 valid list and the first run of
the difference stage) the plain search was the faster of the two. The plain
search still runs on every schedule, so the block method does not make the
certificate as a whole faster; the certificate needs both.

Minimum-witness histograms over the whole 954 × 8! space (certified upper
bounds on the minimum bad-set weight; see Scope). Every witness was verified;
"≥ d" is the certified valid count.

| d | 2 | 3 | 4 | 5 | 6 | ≥ d |
|---|---:|---:|---:|---:|---:|---:|
| 5 | 1,670,400 | 13,962,240 | 22,037,760 | | | 794,880 |
| 7 | | 924,216 | 9,490,528 | 22,297,824 | 5,735,048 | 17,664 |

## d = 11 (certcheck 2.1): V11 = V9 certified, audited (R3)

**Status.** V11 = V9 is certified by certcheck 2.1 (commit 05b5ed4,
`certify/results/d11/merged.json`, `v11_equals_v9_certified: true`).
- V9 ⊆ V11: block method and plain search on all 14,592 D9-valid schedules
  (16 + 912 shards), no bad set of at most 10 faults, verdicts identical.
- V11 ⊆ V9: witness stream from the untrusted generator kdp11, accepted. It
  verifies bad sets of 8–10 faults for all 38,450,688 other schedules, and its
  `V` list is byte-identical to the certified D9 list.

The Fable audit R3 (2026-12-06) found no soundness bug in certcheck 2.1 or
`d11_shards.py`; it asked for records, a negative control, merge hardening and
documentation. The per-shard records are committed as
`certify/results/d11/shard_records.tar.gz` (SHA-256 manifest
`shard_records.sha256`). Re-running `merge` on them reproduces `merged.json`.
`merge` now also requires d = 11, bound 10 and the certified D9 list hash
(`equality_preconditions`). Minimum weights of the invalid schedules at
d = 11 are upper bounds only. The research notes (`experiments/d11/`,
unrefereed) reached the same statement by other means.

**Negative control (R3 item, DCC job 63387249, 2026-12-06).** A fresh build
of certcheck 2.1 (source sha256 ca206baa…1257) was run at d = 11 on the 3,072
schedules of V7∖V9 (list sha256 62dc2391…acefb, same order as the certified
lists). Results are in `certify/results/d11/negctl/`:

| run | verdicts | time (16 threads) | output sha256 |
|---|---|---|---|
| block, bound 10 | 3,072 BAD, each with a verified set of 10 faults | 196 s | b670ca27…53c9 |
| block, bound 9 | 3,072 VALID | 27 s | 24bf502c…a181 |
| plain search, bound 10 | 3,072 BAD, each with a verified set of 10 faults | 215 s | b4dfc9b6…1ab7 |

So both methods do reject schedules at d = 11, and the bound is used: these
schedules have no bad set of at most 9 faults but do have one of 10. The tally line in
`hpc/certify_d11_negctl.sbatch` printed field 2 (the schedule) instead of field 3
(the verdict); it is fixed, and the counts above come from field 3.

Actual cost on DCC: block 6.3 core-hours, plain search 3,790 core-hours
(the projection below said 2,440).

**The code.** D11 is `twoflag.codes.SUPPORTS[11]` (generated by
`twoflag/family.py`, which reproduces D3–D9 exactly), and certcheck has its own
literal copy. `tests/twoflag/test_family.py` checks that the two copies agree,
through `certcheck --print-code 11`. It also checks n = 71, commuting checks,
k = 1, distance exactly 11 by a meet in the middle, and that octagons are
listed in the same geometric order as in D5–D9. The table is identical, row by
row, to the one the research code used (`experiments/d11/logs/d11_code.txt`),
so schedules mean the same thing in both.

**What certcheck 2.1 adds** (sections 1, 7, 8, 11, 12 of the source; the
CLAIM/WHY items are there):
- Keys of 128 bits. They are stored as 64-bit words when every key fits in
  61 bits (d ≤ 9), so the d ≤ 9 code path keeps its speed.
- The plain search with half size 5 (W = 10) and bounded memory. Sets are
  split into 2^t *passes* by a GF(2)-linear function of the key that ignores
  the parity bit. Two halves can meet only in the same pass, so each pass is
  searched alone. A pass's sets are enumerated as a prefix plus a pair of the
  two largest positions, and the run dies unless the number of sets visited
  equals C(N, ≤ L). WHY (1)–(5) in section 7.
- The block method at W = 10, with the data table as a hash table
  (`docs/block_method.md`, section 11, also for the choice of radius 5).
- `--check-list FILE --shard I/N`: lines [I·L/N, (I+1)·L/N) of the list. The
  summary records the list's SHA-256 and line count and the slice's SHA-256.
  Output is in list order whatever the thread count, so a shard run twice
  prints the same lines.
- `--print-code D` and d = 11 self-tests: both methods against brute force
  for every bound 1–10, including hand-made cases of minimum weight 10 and 9,
  meetings above 2^64, and pass enumeration. The tests in
  `tests/test_certcheck_d11.py` include witness mutants at n = 71 and false
  `V` claims refuted by both methods.

**d ≤ 9 is unchanged.** All 135 result fields of a full re-run equal the
recorded certificate ("certcheck 2.1 and the regression check" above). On the
same DCC node with the same g++, 400 D9-valid schedules at d = 9 on 16
threads gave byte-identical output from 2.0 and 2.1. The plain search took
26.977 s with 2.0 and 30.783 s with 2.1 (1.14× slower). The block method took
0.062 s and 0.118 s.

**Smoke test at d = 11** (DCC node, Xeon Platinum 8562Y+, g++ 11.5, a node
shared with other jobs). Each schedule ran alone on one thread, 16 at a time.
Times are certcheck's `time_s`:

| list | method | verdicts | time per schedule | max RSS |
|---|---|---|---|---:|
| 20 D9-valid | block | 20 VALID | 1.04–2.16 s (median 1.54; includes building the table) | 259 MB |
| 20 D9-valid | plain search | 20 VALID | 434–650 s (median 643, mean 602) | 436 MB |
| 20 of V7∖V9 | block | 20 BAD, each a set of 10 faults | 0.87–1.22 s | 259 MB |
| 20 of V7∖V9 | plain search | 20 BAD, each a set of 10 faults | 0.59–0.88 s | 220 MB |

The plain search took about 643 s while 16 copies ran and 434 s for the last
4, so memory bandwidth on the shared node matters. One D9-valid schedule took
202.3 s on one thread of an Apple laptop (clang). A list run of the block
method on 400 D9-valid schedules took 36.524 s on 16 threads, including the
table: 1.46 core-seconds per schedule. On the laptop, 20 schedules took 1.69 s
on 10 threads.

**Projected cost for the 14,592 D9-valid schedules**, both methods, at bound 10:

| method | per schedule | core-hours (DCC) | core-hours (laptop) |
|---|---|---:|---:|
| block | 1.46 core-s | 6 | 2.4 |
| plain search | 434–650 s (mean 602) | 1,760–2,640 (mean 2,440) | 820 |

The cluster plan is `hpc/certify_d11.sbatch` with `certify/d11_shards.py`
(hpc/README.md, "Certificate, d = 11"). `python -m certify.d11_shards merge`
checks every shard of both methods against the list and computes the verdict
hashes. It certifies "V9 ⊆ V11" only when both methods answer VALID on all
14,592 schedules.

**The other 38,450,688 schedules (V11 ⊆ V9).** Decision: these are covered the
same way as at d ≤ 9, by a witness stream. A generator writes one line per
schedule of the 954 × 8! space: `W <faults>` with a bad set of fewer than 11
faults, or `V`. The stream is piped into

```
certcheck --distance 11 --defer-exhaustive
```

which XORs the keys of every witness and requires fewer than 11 faults. It
also checks that every schedule occurs exactly once and writes the list of
`V` claims with its SHA-256. That list must equal the D9-valid list (SHA-256
`d9a6ef0a…3aef`), whose `V` claims the shard runs above prove by both methods.
With `--defer-exhaustive` the stream run proves no `V` claim itself, so it
stays a cheap witness check. The generator need not be trusted: a witness is
accepted only after its XOR is checked.

certcheck's side is done and tested. Stream mode at n = 71 is covered by
`tests/test_certcheck_d11.py` (witness accepted, eight corrupted witnesses
rejected, a genuine bad set of 11 faults rejected as ≥ d). It is also covered
by a run on DCC: the first 300,000 lines of the research generator's d = 11
stream (`experiments/d11/src/kdp11.cpp --sweep --stream`) went into certcheck
2.1, and all 300,000 witnesses were verified (sizes 8: 64,512 · 9: 198,796 ·
10: 36,692), with no malformed lines. The full stream was not built here.

The generator side (task R12, 2026-12-01):
1. **Generator.** `twoflag/cpp/kdp11.cpp` is the research program of
   `experiments/d11/src/kdp11.cpp`, copied unchanged under a header. Its
   `--sweep --stream` mode writes the d = 11 witness stream. It is untrusted:
   every `W` line is verified by certcheck.
2. **Stage.** `python -m certify.d11_shards stream --work-dir DIR` pipes
   `kdp11 --distance 11 --sweep --stream` into `certcheck --distance 11
   --defer-exhaustive --valid-out` and writes `DIR/d11/stream.json`. The stream
   is accepted only if all of these hold:
   - both programs exit 0, certcheck reports `ok`, and the exhaustive step was
     deferred at d = 11;
   - coverage: 38,465,280 lines, none missing, duplicated or malformed;
   - verified witnesses + `V` claims = 38,465,280;
   - the `V` list is byte for byte the prepared D9-valid list (`run_info.json`).

   `merge` then reports `v11_equals_v9_certified`. It is true only when the valid
   side is certified by both methods and an accepted stream from the same
   certcheck source is present. `--distance 5|7|9` runs the same stage against
   the certified list of that distance, which cross-checks the generator.
3. **Job.** `hpc/certify_d11_stream.sbatch` (16 threads, 3 h on scavenger).

It lives in `d11_shards.py`, not in `run_certification.py`, because the d = 11
records sit in the DCC work directory next to the shard runs. Folding d = 11
into `certificate_summary.json` is part of the re-certification with 2.1 that
comes before this branch merges.

## Reproduce

```
cert() { .venv/bin/python -m certify.run_certification "$@"; }
cert build                                  # compiles both programs; certcheck self-test
cert stream --distance 5                    # also 7 and 9: witnesses, coverage, block method
cert exhaustive --distance 5                # also 7: plain search on the valid list
for i in 0 1 2; do cert exhaustive --distance 9 --shard $i --nshards 3; done
cert gap --distance 9                       # exact weight 8 on D7-valid minus D9-valid, block method
cert gap --distance 9 --method mitm         # the same by the plain search; both are needed
cert difference --distance 7                # weights 5 and 6 on D5-valid minus D7-valid, block method
cert difference --distance 7 --method mitm  # the same by the plain search; both are needed
cert minimum --distance 5                   # optional
cert minimum --distance 7                   # optional
cert summarize                              # writes results/certificate_summary.json
.venv/bin/python -m pytest certify/tests -q
```

Every stage runs as its own command; the driver kills its child processes on
timeout or Ctrl-C. In the recorded runs the long commands were the three D9
shards of the plain search (124 to 148 s each on 10 threads), the plain search
of the gap stage (92 s on 10 threads) and the plain search of the difference
stage (120 s on 6 threads); every other stage took under 30 s. The exact
figures are in the table above.

`summarize` needs the stream stage of all three distances; without one it
names the stage to run and writes nothing. Otherwise it writes the summary
and prints one line:
- `certified`: the counts. The exit status is 0 exactly when this is true.
  When it is false, `not_certified_because` says what is missing for each
  distance and the stage to run.
- `further_statements`: the `certified` flag of the gap statement and of the
  difference statement. When one is false,
  `further_statements_not_certified_because` names the stage to run. A run
  that skips the `gap` or `difference` stages still certifies the counts, and
  the summary then says that the two statements are not certified.

Every stage records the SHA-256 of both C++ sources, and `summarize` certifies
only stages that ran on the current sources.

Options of the driver: `--threads N` (default: the environment variable
`TWOFLAG_THREADS`, else all cores) and `--results-dir DIR` (default
`certify/results`), which lets a run be tried without touching the recorded
certificate. `build` takes neither. The compiled programs do not read
`TWOFLAG_THREADS`: run by hand they use all cores unless `--threads N` is
given.

You can also run `certcheck` by hand:

```
clang++ -std=c++20 -O3 -o certcheck certify/certcheck.cpp
clang++ -std=c++20 -O3 -o twoflag_witness twoflag/cpp/twoflag.cpp
./certcheck --self-test
./twoflag_witness --distance 7 --witness-stream --threads 4 | ./certcheck --distance 7 --threads 4
./certcheck --distance 9 --threads 4 --check-list my_schedules.txt                 # lines "<placement> <pi>"
./certcheck --distance 9 --threads 4 --check-list my_schedules.txt --method mitm   # the plain search instead
./certcheck --distance 9 --threads 4 --check-list my_schedules.txt --max-weight 7  # no bad set of at most 7 faults?
```

## Files

- `certcheck.cpp`: the independent checker. The header comment defines the
  model, the fault names, the two modes and what each verdict rests on.
- `run_certification.py`: the driver. It never imports `twoflag`.
- `results/certificate_summary.json`: the certificate, with:
  - counts;
  - per-d coverage, witness histograms, stream and valid-list SHA-256;
  - the number of valid claims proved by each method;
  - the gap statement (`distances.9.gap_exact_weight`) and the difference
    statement (`distances.7.difference_min_weight`), each with what both
    methods found and its own `certified` flag;
  - timings;
  - source hashes of the two programs and of the driver, compiler version and
    git HEAD.
- The raw stage outputs:
  - `results/d{5,7,9}_stream.json` (stream stage);
  - `results/shards/d{d}_shard*of*.json` (exhaustive stage, plain search);
  - `results/d9_gap_lower_bound.json` and `results/d9_gap_lower_bound_mitm.json`
    (gap stage, block method and plain search);
  - `results/d7_difference_min_weight_block.json` and
    `results/d7_difference_min_weight_mitm.json` (difference stage);
  - `results/d{5,7}_minimum_witnesses.json` (minimum stage).
- `results/d{d}_valid.txt.gz`: the certified valid lists.
- `d11_shards.py`: prepare / run one shard / merge for the d = 11 runs on the
  D9-valid list (section "d = 11"); `compare_regression.py`: the regression
  check against `results/`.
- `tests/test_certcheck.py`, `tests/test_run_certification.py`,
  `tests/test_certcheck_d11.py`, `tests/test_d11_shards.py`,
  `tests/test_regression.py`: the tests.
