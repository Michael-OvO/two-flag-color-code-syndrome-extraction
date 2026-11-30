# The block method

This note explains, in plain language, the fast exact method that
`certify/certcheck.cpp` uses to prove a schedule valid (`--method block`, the
default since certcheck 2.0). The argument is written out in two places:
in section 8 of `certify/certcheck.cpp`, where the hypotheses H0–H2 and the
lemmas B1–B5 are stated and proved next to the code they are about, and with
full proofs in `report/proof/06_computation.tex`, subsection "The two exact
methods for a valid claim" (Definition of the block layout, Lemmas B1–B5,
Proposition "the block method is exact"; the same subsection proves the
plain search, Lemma "plain search"). This note follows the same order and
adds nothing to the argument. Terms are defined in
[GLOSSARY.md](GLOSSARY.md).

## 1. The question

Fix a distance d ∈ {5, 7, 9, 11}, a schedule (placement, π) and a bound W
(W = d − 1 when the question is "does the schedule preserve d"; any W from 1
to 10 with `--max-weight`; certcheck 2.0 allowed d ≤ 9 and W ≤ 8, see
section 11 for d = 11).

Every fault of the one-round model has a **key**, one 128-bit word (64 bits
up to certcheck 2.0; d = 11 needs 81: 1 + 35 + 45): bit 0 is
the data parity of the fault's effect, the next bits are its syndrome (one bit
per check), and the remaining bits are flag outcomes (one bit per weight-4
check, two per weight-8 check). A set of distinct faults is **bad** if the XOR
of its keys is exactly 1: odd parity, zero syndrome, zero flags.

> Is there a bad set of at most W faults?

"No" is the claim that needs a proof. "Yes" never needs one: both methods of
certcheck hand back the set, and certcheck reports it only after XORing its
keys (`is_bad_set`, section 6 of the source).

## 2. The structure the method uses

certcheck lists the faults of a schedule in a fixed order (`all_columns`):

- first the **data faults** `q0 … q(n−1)`, one per data qubit;
- then, for each check, the faults of its gadget: its flag-measurement faults
  `f<row>.<k>` and its ancilla faults `g<row>.<p>`. This group is one
  **block**. A weight-4 gadget has 1 + 6 = 7 faults, a weight-8 gadget
  2 + 12 = 14.

Write G for the mask of the *global* bits (parity and syndrome) and P_b for
the *private* bits of block b (the flag bits of that check). The method needs
three facts about the keys, and it tests them on the keys of **every**
schedule before it gives a verdict (`block_structure_violation`):

- **H0.** G is the mask the data table was built for, and G, P_0, P_1, … are
  pairwise disjoint.
- **H1.** The data faults are, key by key, the ones the data table was built
  from; in particular every data key lies inside G.
- **H2.** Every key of block b lies inside G | P_b.

In words: a flag bit is touched only by faults of its own gadget. If one of
the three fails, the method gives no verdict and the program stops with the
name of the failed clause.

The hypotheses are worded here as in `certcheck.cpp`, where H1 includes the
key-by-key equality of the data faults with those of the table.
`report/proof/06_computation.tex` states H1 only as "every data key lies in
G" and lists the key-by-key equality, the shape of G and the fault count as
separate run-time tests ("What is tested at run time"). The tests that run
are the same in both accounts: on every schedule, H0, H2 and the key-by-key
equality; once per run, when the table is built, H1 for the table's keys and
the shape of G. Nothing else about the circuit is used. If the
grouping into blocks were wrong while H0–H2 still held, the method would
still be exact.

## 3. The algorithm

**Once per run: the data table.** For every value v inside G the table stores
the smallest number of data faults whose keys XOR to v, if that number is at
most 5 (the *radius*), and "beyond radius" otherwise. It is filled by
enumerating every set of at most 5 data faults (2,138,410 sets for the 49
data qubits of D9; one byte per value, 2^25 bytes at D9).

**Per schedule, per block: the options.** The program walks through all
subsets of the block's faults (2^14 for a weight-8 gadget, 2^7 for a
weight-4 gadget; 6 · 2^14 + 18 · 2^7 = 100,608 subsets per D9 schedule) and
keeps a subset only if

1. its XOR has no private bit (it is *flag-neutral*),
2. its XOR is not 0,
3. it has at most W faults, and
4. the data table does not offer the same XOR with as few, or fewer, data
   faults (the *domination filter*).

Among the kept subsets with the same XOR value it keeps a smallest one. The
result is the block's list of **options**: (value, cost, subset).

**Per schedule: the search.** A depth-first search tries every choice of at
most one option from each block whose costs add up to at most W. For each
choice, with u the XOR of the chosen values and c their total cost, it asks
whether at most W − c data faults XOR to u ⊕ 1. The data table answers this
directly when W − c ≤ 5; otherwise the program enumerates every set of at
most W − c − 5 data faults and asks the table whether at most 5 more complete
it. The first success is a bad set; if no choice succeeds, the verdict is
VALID.

## 4. Why a VALID verdict is correct

The five lemmas, with the place of each proof in `certify/certcheck.cpp`
(each is also proved in `report/proof/06_computation.tex`, under the same
name):

| lemma | statement | proof at |
|---|---|---|
| **B1** data table | The table entry of v is the smallest number of data faults with XOR v if that number is at most the radius, and "beyond radius" otherwise. | `fill_data_table` |
| **B2** data sets | `find_data_set` succeeds exactly when some set of at most `budget` data faults has XOR `target`. | `extend_enumerated_part` |
| **B3** decoupling | Split a set X of faults into its data part and its parts X_b in the blocks. X is bad exactly when every xor(X_b) is flag-neutral and the XOR of all the parts is 1. | header of section 8 |
| **B4** options | Every option of block b is a smallest subset of the block with its value, of size at most W. Every flag-neutral nonzero value that the block reaches with at most W faults has an option, unless the data table reaches it at least as cheaply. | `block_options` |
| **B5** reduction | A bad set of at most W faults exists exactly when some options of distinct blocks and some set S of data faults have total size at most W and XOR 1. The search tries every such choice of options. | header of section 8, `OptionSearch::completes` |

The ideas behind them:

- **B3** is where H0–H2 are used. The private bits of block b appear only in
  keys of block b, so the private part of xor(X) is the private part of
  xor(X_b). The total can be 1 only if each block's part is flag-neutral, and
  then only the global bits remain to be compared.
- **B5, "only if".** Take a bad set of at most W faults and split it as in
  B3. A block whose part XORs to 0 is dropped. A block whose value has an
  option is replaced by that option, which is no larger (B4). A block whose
  value has no option is, by B4, dominated: the same value is reached by at
  most as many data faults (B1), and those are moved into the data part by
  symmetric difference. Sizes never grow and the XOR stays 1.
- **B5, "if".** Options of distinct blocks and a data set are disjoint sets
  of faults, so their union is a set of distinct faults; it is bad by B3.
- **The search is complete** because a choice of options is an increasing
  list of blocks, each prefix of a choice within budget is within budget, and
  options over budget are skipped one by one, with no assumption on their
  order.

Guards enforced by the program: W ≤ 10 (certcheck 2.0: W ≤ 8), at most 20
faults per block, at most 56 global bits (certcheck 2.0: 26; the data table is
now a hash table, section 11), the global bits are the lowest bits and start
with the parity bit.

## 5. What it costs in trust

The plain search rests on one lemma (a smallest bad set has distinct nonzero
keys and splits into two halves). The block method rests on H0–H2, which are
tested, and on B1–B5, which are proved in the source and in `report/proof`. That is a longer
argument inside the trusted program.

The block method shares **no code** with the untrusted generator
(`twoflag/cpp/twoflag.cpp`), but it does share its **central idea**: per
gadget, the cheapest fault sets that leave no flag; combined through a table
of the data-qubit code. In the generator this is the toll table κ and the
fixed-part table M (Theorem T1 of `report/proof`). The differences are the
route and what is assumed:

| | generator (`twoflag`) | block method (`certcheck`) |
|---|---|---|
| derived from | the circuit, by the proof's reduction theorem | the bit positions of the checker's own keys, tested on every schedule |
| per-gadget table over | the 2^8 data patterns of a weight-8 check | XOR values of fault subsets; weight-4 gadgets are blocks too |
| relabelling by π, S_8 orbits, memoised tables | used | not used; every schedule is done from its own keys |
| output for a valid schedule | the claim `V` | a proof of the claim |

A reader who distrusts the generator's code or its circuit-level derivation
is answered by the block method. A reader who distrusts the decoupling idea
itself is not; that reader is answered by the plain search, which knows
nothing about gadgets or tables. This is why the certificate runs **both**
methods on every valid schedule and certifies a count only if they agree
(`methods_agree_on_every_valid_schedule` in
`certify/results/certificate_summary.json`), and why each of the two
statements about minimum weights (section 9) is certified only when the stage
files of both methods are present and hold.

## 6. Evidence beyond the proof

All of the following are in the repository.

- **Agreement on every valid schedule** (certificate of 2026-11-30,
  `certify/results/certificate_summary.json`): 794,880 / 17,664 / 14,592
  valid claims at d = 5 / 7 / 9 proved by the block method
  (`valid_proved_by_block_method`) and confirmed by the plain search
  (`valid_exhaustively_verified`).
- **Agreement on the gap stage**
  (`certify/results/d9_gap_lower_bound.json`, `…_mitm.json`): for each of the
  3,072 schedules valid at d = 7 but not at d = 9, both methods find no bad
  set of at most 7 faults.
- **Agreement on the difference stage**
  (`certify/results/d7_difference_min_weight_block.json`, `…_mitm.json`): on
  the 777,216 schedules valid at d = 5 but not at d = 7, at d = 7 with bounds
  4 and 5, the two methods give the same verdict on every schedule (equal
  verdict hashes at both bounds).
- **Self-test** (`certcheck --self-test`, section 12): both methods against
  brute-force enumeration for every bound 1 to 8 and several table radii, on
  hand-made and random fault lists (bad sets spread over six gadgets, a
  block subset of seven faults, a block of 14 faults, data sets beyond the
  radius); each clause of
  H0–H2 violated alone must be reported under its own name.
- **Tests** (`certify/tests/test_certcheck.py`): the two methods give the
  same verdict on random schedules for every bound; a false `V` claim is
  refuted with an explicit bad set by either method.
- **Mutation test** recorded in the message of commit `c4b7ef2`: of 95
  one-line mutants of both searches, the structure test and `is_bad_set`, 93
  fail the self-test. The other two each delete one of the two `die()` lines
  of `no_bad_set`. Both lines end the program, so a test that runs inside the
  same process cannot exercise them.

## 7. Speed

Recorded runs (`certify/results/certificate_summary.json` and the stage
files; Apple arm64, 18 cores, machine shared with other jobs). Wall-clock
time of each run on the stated number of threads:

| list | schedules | d | bound W | block method | plain search | threads |
|---|---:|---:|---:|---:|---:|---:|
| D5 valid list | 794,880 | 5 | 4 | 1.467 s | 1.102 s | 10 |
| D7 valid list | 17,664 | 7 | 6 | 0.111 s | 1.745 s | 10 |
| D9 valid list | 14,592 | 9 | 8 | 1.179 s | 419.032 s (3 shards: 123.955, 147.439, 147.638 s) | 10 |
| V7 minus V9 (gap) | 3,072 | 9 | 7 | 0.106 s | 92.263 s | 10 |
| V5 minus V7 (difference) | 777,216 | 7 | 4 | 7.921 s | 6.824 s | 6 |
| the same | 777,216 | 7 | 5 | 8.715 s | 113.571 s | 6 |

For the valid lists the block-method time is the time certcheck spent on the
`V` claims inside the stream stage, so the two columns are not measured in
quite the same setting. With that caveat, the block method was faster by a
factor of about 350 on the D9 valid list, about 870 on the gap list, about
16 on the D7 valid list and about 13 on the difference list at bound 5. At
bound W = 4 (the D5 valid list and the first run of the difference stage)
the plain search was the faster of the two, because its lists are tiny there
while the block method still walks every subset of every gadget. At D9 the
plain search cost 0.29 core-seconds per valid schedule
(419.032 s × 10 / 14,592).

The certificate as a whole is **not** faster than before at D9: it still runs
the plain search on all 14,592 schedules as the second proof, and that is
where the seven minutes go. What the block method adds is a second proof of
every valid claim by different code, and exact answers for odd bounds (the
gap stage) in a fraction of a second.

## 8. Limits

- **No worst-case bound on the search is proved.** The depth-first search is
  exponential in principle. It is fast on every schedule it has been run on
  (all valid schedules at d = 5, 7, 9, the 3,072 gap schedules, and the
  777,216 schedules of section 9 below), but nothing in the proof bounds its
  running time over all 38,465,280 schedules. Correctness does not depend on
  speed: a slow search is still exact.
- **It is not independent of the generator in idea** (section 5).
- **It is slower than the plain search for small problems** (section 7).
- The bound is limited to W ≤ 10, which is what d ≤ 11 needs (certcheck
  2.0: W ≤ 8). Nothing in B1–B5 depends on W; the guard is there because the
  self-test checks the method against brute force only up to 10.

## 9. The two statements about minimum weights

Because odd and small bounds are cheap, the checker can give exact minimum
weights where the counts give only upper bounds. Two such statements are
certified, each by both methods (rules in `certify/README.md`, "The two
statements about minimum weights"):

- **d = 9, the 3,072 schedules valid at d = 7 but not at d = 9** (claim C27,
  `gap --distance 9`). At d = 9 with `--max-weight 7`, certcheck answers
  `VALID` on all 3,072 by the block method and by the plain search; the
  upper bound is the verified bad set of fewer than 9 faults in the D9
  stream. Minimum bad-set weight exactly 8.
- **d = 7, the 777,216 schedules valid at d = 5 but not at d = 7** (claim
  C30, `difference --distance 7`). At d = 7 with `--max-weight 4`, certcheck
  answers `VALID` on all of them, so each has minimum weight at least 5. With
  `--max-weight 5` it answers `VALID` on 507,456 (minimum exactly 6, the
  upper bound being the verified bad set of fewer than 7 faults in the D7
  stream) and `BAD` on 269,760, each with a bad set of exactly 5 faults
  (minimum exactly 5). Both runs were made on every schedule by the block
  method and by the plain search, with the same verdict on every schedule.
  (That these schedules are valid at d = 5 does not give the lower bound 5:
  validity at d = 5 is a statement about the code D5, not about D7.)

The analogue of the d = 9 statement ("all have minimum weight d − 1") is
therefore false at d = 7, which is why the `gap` stage accepts
`--distance 9` only and the d = 7 list has a stage of its own.

To repeat both statements (stage files and summary entries
`distances.9.gap_exact_weight`, `distances.7.difference_min_weight`):

```bash
cert() { python -m certify.run_certification "$@"; }
cert gap --distance 9 && cert gap --distance 9 --method mitm                  # about 1.5 min on 10 threads
cert difference --distance 7 && cert difference --distance 7 --method mitm    # about 2.5 min on 6 threads
cert summarize                                                                # prints further_statements
```

These need the stream stages of d = 5, 7 and 9 and the exhaustive stages,
because a statement is certified only if both valid lists it uses are. Add
`--results-dir DIR` to each command to leave `certify/results/` untouched.

To ask certcheck directly about the d = 7 list:

```bash
python - <<'EOF'
import gzip
read = lambda d: set(gzip.open(f"certify/results/d{d}_valid.txt.gz", "rt").read().split("\n")) - {""}
open("/tmp/v5_minus_v7.txt", "w").write("\n".join(sorted(read(5) - read(7))) + "\n")
EOF
for w in 4 5; do
  certify/build/certcheck --distance 7 --threads 4 --check-list /tmp/v5_minus_v7.txt --max-weight $w \
      | awk '{print $3}' | sort | uniq -c
done
```

(`certify/build/certcheck` exists after `python -m certify.run_certification
build`. The compiled programs do not read `TWOFLAG_THREADS`; without
`--threads N` they use all cores.)

## 10. Where the method came from

The method was chosen on 2026-11-29 from three independent designs, each
attacked by its own referee; `RESEARCH_LOG.md`, Iteration 7, has the record,
including the alternatives that were examined and rejected (information-set
search, LP dual certificates, SAT proofs, code symmetry). The design notes
and prototypes lived in scratch space and are not in the repository; this
note and the source of `certcheck.cpp` are the durable description.

## 11. d = 11 (certcheck 2.1)

certcheck 2.1 runs the block method at d = 11 on the [[71, 1, 11]] patch
(35 checks, 10 of weight 8; keys of 1 + 35 + 45 = 81 bits) with W up to 10.
The argument of sections 2 to 4 is unchanged. B1–B5 never use the value of d,
of W or of the radius. Three things in the program changed. Each is stated
in section 8 of `certify/certcheck.cpp`.

- **Keys of 128 bits.** A key is an `unsigned __int128`. The global mask G
  now has 36 bits.
- **The data table is a hash table.** certcheck 2.0 indexed a byte array by
  the value, which needs 2^|G| bytes. That is 2^26 at d = 9 (the old guard),
  but it would be 2^36 bytes (64 GiB) at d = 11. Version 2.1 stores each value
  reached within the radius, with its smallest size, in an open-addressed
  table. A slot holds `value << 8 | size`, so values need at most 56 bits
  (`MAX_GLOBAL_BITS`). The table has at least twice as many slots as there are
  sets of at most `radius` data faults, so it is at most half full and every
  probe ends at an empty slot. A value outside G is answered "beyond radius"
  without a lookup. Below 2^64 this changes nothing, because stored values
  are below 2^56 and are compared whole. For keys of 64 bits or more it
  matters, because the 64-bit slot index would otherwise cut the value.
  B1 is proved for this table at `fill_data_table` and `DataTable::slot_of`.
  Self-test `test_data_table` reads it value by value, including values
  outside G above 2^64.
- **Guards.** W ≤ 10, |G| ≤ 56.

**The radius (the "CAP" of the research code).** The research block method
`experiments/d11/src/blk11.cpp` calls the radius CAP = 5. certcheck keeps
`DATA_TABLE_RADIUS = 5` at d = 11. The radius changes only the running time:

- B1 makes the table exact up to the radius, whatever the radius is.
- B2 enumerates the part of a data set beyond the radius, up to
  W − c − radius data faults for a choice of options of total cost c.
- Nothing requires W ≤ 2 · radius. That is a restriction of the research
  generator `kdp11` ("--max-weight above 2 cap needs a logical
  representative"), and certcheck does not inherit it. W = 10 = 2 · 5
  happens to meet it anyway.

The table size settles the choice. With n = 71 data faults:

| radius | sets of ≤ radius data faults | slots (≥ 2×, power of 2) | memory |
|---:|---:|---:|---:|
| 5 | 14,051,256 | 2^25 | 256 MiB |
| 6 | 157,270,255 | 2^29 | 4 GiB |

The table is built once per process and shared by its threads. A radius of 6
would cost 4 GiB per process, more than the 3.75 GB per CPU of the cluster
plan. Its saving is also small. With radius 5, the empty choice (c = 0) asks
whether at most 10 data faults XOR to 1, and B2 answers that with at most 5
enumerated data faults per lookup. That work is the same on every schedule,
and with radius 6 it would be at most 4.

**Speed at d = 11.** See the section "d = 11" of `certify/README.md` for the
measured smoke test. In short, the block method costs well under a
core-second per valid schedule, and the plain search costs minutes.
