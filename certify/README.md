# certify: a computer-assisted proof of the two-flag schedule counts

This directory holds a small, independent checker, `certcheck`, which turns the
exhaustive sweep of `twoflag/` into a certificate that can be audited without
trusting any of the `twoflag` mathematics: the toll-table decomposition, the
`M` table, the S_8 relabeling lemma, and the orbit bookkeeping.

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

Fault names in the stream:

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
2. **Valid claims.** For every `V` line it runs its own exhaustive search,
   described below, and must find no bad set of fewer than d faults.
3. **Coverage.** It checks that each of the 38,465,280 schedules (placement,
   pi) appears exactly once, and that every line parses.

The certificate holds only if all three pass with zero exceptions. A count of
"valid" is certified only when it equals both the number of exhaustively
re-proved `V` lines and 38,465,280 minus the number of verified witnesses.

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

**Completeness of "valid".** Let h = (d−1)/2. The search works on the
schedule's fault columns as follows.

1. It deduplicates the columns by their packed (syndrome, flags, parity) key
   and drops zero keys.
2. A *minimal* bad set never contains a zero column or two faults with equal
   keys, because removing them keeps the XOR equal to the logical. So a minimal
   bad set of size w ≤ d−1 = 2h consists of distinct keys. It splits into
   halves A and B of size at most h with xor(A) ⊕ xor(B) = (0 syndrome, 0 flags,
   parity 1).
3. Let S = { xor(A) : A a set of at most h distinct keys }. The halves above
   put two members of S that differ only in the parity bit.
4. Conversely, any two members x, x⊕1 of S give the bad set A △ B, of size at
   most 2h < d.
5. So "no bad set of fewer than d faults" holds exactly when S contains no pair
   {x, x⊕1}. `certcheck` enumerates S completely.

At D9 that is 187 distinct nonzero columns and 50,422,494 subsets of size at
most 4 per schedule.

The pair search is exact. It runs in two stages:
- **Stage 1** puts every member of S in a bucket keyed by a hash of x ≫ 1, so x
  and x⊕1 always share a bucket. It stores a 32-bit fingerprint
  (hash ≪ 1 | parity). A bucket is *alarmed* if it holds two fingerprints that
  differ only in the last bit. If no bucket is alarmed, S has no pair. This is
  a proof, with no probability involved.
- **Stage 2** handles alarmed buckets. It re-enumerates S, collects the exact
  64-bit members that fall in alarmed buckets, sorts them, and scans them.
  Fingerprint collisions can therefore cost time but never change a verdict.

**Coverage.** Each schedule is identified by certcheck's own (placement index,
Lehmer rank). An array of 38,465,280 counters must end with every entry equal
to 1.

**What has to be trusted (the trusted computing base):**
- `certcheck.cpp`, about 840 lines including a FIPS 180-4 SHA-256. Its SHA-256
  is checked against the standard test vectors and against Python's `hashlib`
  on every valid list.
- The C++ compiler and the hardware.
- For D9 only, the bookkeeping in `run_certification.py`. The 14,592 valid
  claims are re-proved in three shards with `certcheck --check-list`. The
  driver checks that the shards are exactly the contiguous slices of the valid
  list, by recomputed slice hashes, and that every line came back `VALID`.

The generator, the `twoflag` Python package, the decomposition theorem and the
relabeling lemma are **not** trusted. A bug in any of them could only make
certcheck reject the certificate. No κ-distinct-representative reduction was
used: every valid schedule was re-proved individually.

**Tests** (`certify/tests/test_certcheck.py`) check that certcheck rejects each
of the following:
- truncated witnesses;
- repeated faults;
- out-of-range qubits, positions and flags;
- non-canonical placements;
- non-permutations;
- false `V` claims, which it refutes with an explicit bad set;
- duplicated and missing schedules.

They also run the complete D5 certificate.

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

## Results and timings

Machine: Apple M5 Pro (6 performance + 12 efficiency cores, 48 GB), 18 threads.
The machine was shared with other heavy jobs during the run (load average
40–90), so wall times are pessimistic.

| d | stream bytes | generator | certcheck (stream) | exhaustive re-proof of valid | witness sizes (count) |
|---|---:|---:|---:|---:|---|
| 5 | 1,577,558,424 | 12.9 s | 13.1 s (inline) | 794,880 in 1.2 s | 2: 740,328 · 3: 5,423,640 · 4: 31,506,432 |
| 7 | 2,007,237,699 | 15.7 s | 16.1 s (inline) | 17,664 in 3.6 s | 4: 196,312 · 5: 2,297,672 · 6: 35,953,632 |
| 9 | 2,417,934,975 | 22.7 s | 22.7 s | 14,592 in 3 shards: 282.0 + 356.8 + 301.2 s (940 s wall) | 6: 196,312 · 7: 2,297,672 · 8: 35,956,704 |

At D9 the exhaustive search costs about 0.42 core-seconds per schedule. The
stream SHA-256 values are in `results/certificate_summary.json`. The stream is
deterministic: two runs gave identical hashes.

Supplementary exact-minimum histograms over the whole 954 × 8! space. Every
witness was verified; "≥ d" is the certified valid count.

| d | 2 | 3 | 4 | 5 | 6 | ≥ d |
|---|---:|---:|---:|---:|---:|---:|
| 5 | 1,670,400 | 13,962,240 | 22,037,760 | | | 794,880 |
| 7 | | 924,216 | 9,490,528 | 22,297,824 | 5,735,048 | 17,664 |

## Reproduce

```
PY=.venv/bin/python
$PY -m certify.run_certification build                 # compiles both programs; certcheck self-test
$PY -m certify.run_certification stream --distance 5   # about 15 s
$PY -m certify.run_certification stream --distance 7   # about 20 s
$PY -m certify.run_certification stream --distance 9   # about 25 s; valid claims deferred
for i in 0 1 2; do $PY -m certify.run_certification exhaustive --distance 9 --shard $i --nshards 3; done
$PY -m certify.run_certification minimum --distance 5  # optional
$PY -m certify.run_certification minimum --distance 7  # optional, about 2 min
$PY -m certify.run_certification summarize             # writes results/certificate_summary.json
$PY -m pytest certify/tests -q
```

Each D9 shard takes 3–6 minutes on 18 threads. Every stage runs as its own
command; the driver kills its child processes on timeout. Every stage records
the SHA-256 of both C++ sources, and `summarize` certifies only if all stages
ran on the current sources.

You can also run `certcheck` by hand:

```
clang++ -std=c++20 -O3 -o certcheck certify/certcheck.cpp
clang++ -std=c++20 -O3 -o twoflag_witness twoflag/cpp/twoflag.cpp
./twoflag_witness --distance 7 --witness-stream | ./certcheck --distance 7
./certcheck --distance 9 --check-list my_schedules.txt       # lines "<placement> <pi>"
```

## Files

- `certcheck.cpp`: the independent checker, documented at the top of the file.
- `run_certification.py`: the driver. It never imports `twoflag`.
- `results/certificate_summary.json`: the certificate, with:
  - counts;
  - per-d coverage, witness histograms, stream and valid-list SHA-256;
  - timings;
  - tool source hashes, compiler version and git HEAD.
- `results/d{d}_stream.json`, `results/shards/d9_shard*of3.json`,
  `results/d{d}_minimum_witnesses.json`: the raw stage outputs.
- `results/d{d}_valid.txt.gz`: the certified valid lists.
- `tests/test_certcheck.py`: the tests.
