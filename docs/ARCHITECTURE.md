# Architecture

What the packages are, which of them a reader has to trust, which pieces of
code are written more than once on purpose, how the certificate is produced,
and which command writes each result file. Terms are in
[GLOSSARY.md](GLOSSARY.md).

## 1. The four stacks

The repository answers one question (which two-flag schedules preserve
distance d?) four times, with code that is kept apart on purpose.

| stack | directory | role | language | trusted? |
|---|---|---|---|---|
| **generator** | `twoflag/` | Decides every schedule quickly through the toll-table reduction (Theorem T1 of the proof), and writes the stream of claims and witnesses. Also the analysis layer and the command line. | Python + one C++ file | **no** |
| **checker** | `certify/` | Verifies every witness, proves every valid claim by two methods, counts coverage. Produces the certificate. | one C++ file + a Python driver | **yes** |
| **Stim cross-check** | `twoflag_stim/` | Builds physical Stim circuits and computes their exact circuit-level distance with its own search. | Python + one C++ file | no: corroboration only |
| **proof and its machine checks** | `report/proof/`, `proof/` | The written proof, and one script per statement that checks it on the computer. | LaTeX, Python | the proof is read, not trusted; the scripts are checks of it |

Other directories: `report/` (the report), `figures/`, `tests/`, `hpc/`
(SLURM templates), `docs/`, `paper/` and `experiments/`. The original release of
Pato, Tansuwannont and Brown is not in the tree (tag `archive/with-baseline`);
none of the four stacks uses it.

### Who imports whom

- `certify/` imports nothing from the repository. `certcheck.cpp` has no
  dependency beyond the C++ standard library; `run_certification.py` does not
  import `twoflag`. The driver *runs* the generator as a separate program and
  reads its output through a pipe.
- `twoflag/` imports nothing from the other stacks.
- `twoflag_stim/` does not import `twoflag` for any circuit or distance.
  `schedule_sets.py` reads the valid lists in `twoflag/results/` and asks the
  generator for the predicted weight of random schedules: `twoflag` is the
  thing being checked.
- `proof/checks/` does not import `twoflag`, except for two sub-checks whose
  purpose is the comparison (`code_properties.py`: same supports;
  `placement_census.py`: same placement list). `proof/checks/lib/results.py`
  reads the valid lists of `twoflag/results/` as data.

### Fast sweeps and research proofs

`twoflag.cppcore.sweep` builds `cpp/fast_sweep.cpp` by default. The
`frontier` engine obtains a joint lower bound on the actual patch.
`chain` uses the [all-distance argument](../experiments/sweep/chain.pdf),
with a finite local check independent of the patch size. Both classify
the 954 placements and their data orders using the same local thresholds.
`compact` builds `cpp/compact_sweep.cpp` and uses [21 selections](../experiments/sweep/MINIMAL.md)
per placement to generate a 56-bit set of allowed triples. It needs the
full price tables only for historical orbit metadata. Its normal count
and list runs read no stored verdicts. The [Lean check](../experiments/sweep/formal/README.md)
independently computes all three counts by packing the permutations and
proves equivalence to single-round Pauli-frame propagation, for the definitions
in its own files. [`experiments/formal_spec`](../experiments/formal_spec/README.md)
states the definitions separately and proves all theorems of the article from them.

`linear_witness.py` generates a one-block failure and `sparse_check.py`
replays it. Finding the smallest possible failure across multiple blocks
is a separate problem. For that problem a missed shortcut always sends the
schedule to the unrestricted solver.

The original native generator remains available as `--engine reference`.
`twoflag.reproduce` and the historical paper timing script select it
explicitly. Neither the new sweeps nor the drafts in
[`experiments/sweep`](../experiments/sweep/README.md) enter the
`certcheck` trust boundary.

## 2. What has to be trusted

For the **certified counts** (claim C11) and the two **statements about
minimum weights** (the gap statement, C19 and C27; the difference statement,
C30):

1. `certify/certcheck.cpp`. Its header lists what each kind of verdict rests
   on. The problem statement (check supports, gadgets, fault names) is
   written out in the file and is part of what is trusted; a reader compares
   it with `certify/README.md`.
2. The bookkeeping of `certify/run_certification.py`: that the shards of the
   plain search are exactly the slices of the valid list, that the gap and
   difference lists are the differences of two certified valid lists, that
   the counts of the two methods are compared with the number of claims, and
   that each statement about minimum weights has a stage file of each method
   that holds. Part of this rule is a set of SHA-256 equalities, computed
   with Python's `hashlib`: the stage files name the hashes of the two C++
   sources on disk; each shard's slice hash equals that of the slice of the
   valid list; the gap and difference stage files name the hash of the list
   formed from the valid lists; the two methods' verdict columns in the
   difference stage have equal hashes; and certcheck's own hash of each
   valid list equals `hashlib`'s. No verdict of certcheck depends on a hash,
   but the certificate assumes that `hashlib`'s SHA-256 is correct and that
   no two different files compared here have the same hash (`certify/README.md`,
   "The role of SHA-256"). Only `stream_sha256` is a record and nothing
   else. The summary records the SHA-256 of the driver that wrote it
   (`tools.driver`).
3. The C++ compiler and the hardware.

**Not trusted**, in the sense that an error there can only make the
certificate fail, never make it wrongly succeed: the generator
`twoflag/cpp/twoflag.cpp`, the whole `twoflag` Python package, the reduction
theorem, the relabelling lemma and the orbit bookkeeping.

**Not used at all by the certificate**: Stim, `twoflag_stim/`, `proof/`.

Inside the checker there are two methods for a valid verdict. The *plain
search* shares neither code nor idea with the generator. The *block method*
shares no code with it but does share its central idea
([block_method.md](block_method.md), section 5). The certificate requires
both on every valid schedule and requires them to agree; each statement
about minimum weights likewise requires the stage files of both methods.

For the claims about the **physical model** (C2, C3: the column model
describes the circuit, for one round and for R rounds) the evidence is the
written proof. The machine checks in `proof/checks/` and the campaigns of
`twoflag_stim/` corroborate it; neither carries it. See
[stim_search_audit.md](stim_search_audit.md).

## 3. Deliberate duplication

The same definition is written out in several places so that no stack
depends on another. These copies must stay separate. Each is pinned to the
others by a test or a check, so they cannot drift apart silently.

| what | copies | why | pinned by |
|---|---|---|---|
| check supports of D5, D7, D9 (and D3 outside the checker) | `certify/certcheck.cpp` §3 | trusted statement of the problem | `proof/checks/certificate_summary.py` parses them from the C++ source and compares them with the proof's |
| | `twoflag/codes.py`, `twoflag/cpp/twoflag.cpp` | one stack in two languages; the C++ file must compile alone | `tests/twoflag/test_cpp.py` |
| | `proof/checks/lib/codes.py` | the checks must not import `twoflag` | `proof/checks/code_properties.py` |
| | `twoflag_stim/circuits.py` | independent Stim side | `tests/twoflag_stim/test_stim_circuits.py` |
| the 954 placements | `certcheck.cpp` §4 (filter of all 3^12 strings) | trusted | `certcheck --self-test` (the count); the stream stage (every line names its placement by its string, and each of the 954 × 8! schedules must occur exactly once) |
| | `twoflag/placements.py`, `twoflag.cpp` | generator stack | `tests/twoflag/test_cpp.py` |
| | `proof/checks/lib/placements.py` | independent of `twoflag` | `proof/checks/placement_census.py` |
| | `twoflag_stim/placements.py` | independent of `twoflag` | `tests/twoflag_stim/test_stim_placements.py` |
| | `certify/run_certification.py` (`placements()`) | the driver must not import `twoflag`; used only to translate placement ids for a consistency check | `certify/tests/test_certcheck.py` |
| Lehmer rank of π | one per stack: `certcheck.cpp`, `twoflag.cpp`, `twoflag/permutations.py`, `twoflag_stim/placements.py` | independence | the tests above; `certcheck --self-test` (round trip over all 8!) |
| weight-4 gadget `d0 F d1 d2 F d3` | one per stack: `certcheck.cpp`, `twoflag/schedule.py` (`W4_EVENTS`), `twoflag.cpp`, `proof/checks/lib/columns.py`, `proof/checks/stimlib.py`, `twoflag_stim/circuits.py` | independence | the cross-stack comparisons of verdicts and distances |
| toll table κ by subset enumeration | `twoflag/tables.py`, `twoflag.cpp`, `proof/checks/lib/columns.py` | self-contained stacks. These are the same algorithm written again: copies, not independent methods | `tests/twoflag/test_cpp.py`, `proof/checks/reduction.py` |
| the block dynamic programme for w\* | `twoflag.cpp`, `twoflag/verify.py`, `proof/checks/lib/dp.py` | as above | `tests/twoflag/test_verify.py` (against brute force), `proof/tests/test_block_dp.py` |
| a search that knows nothing about tolls | `certcheck.cpp` §7 (plain search), `twoflag/bruteforce.py`, `proof/checks/lib/bruteforce.py` | each stack has its own check of the reduction | `certcheck --self-test`, `tests/twoflag/test_verify.py`, `proof/tests/test_meet_in_the_middle.py` |
| Stim circuit builders | `twoflag_stim/circuits.py`, `proof/checks/stimlib.py` | the proof's builder is written from the text of the assumptions and shares only the supports | pinned circuit texts in `tests/twoflag_stim/test_stim_circuit_text.py` and `proof/tests/test_stimlib_circuits.py` |
| exact minimum-weight search on a DEM | `twoflag_stim/dem_mindist.cpp`, `min_weight` in `proof/checks/stimlib.py` | independent searches | `tests/twoflag_stim/test_dem_mindist_brute_force.py`, `proof/tests/test_meet_in_the_middle.py` |
| compile-if-stale helper | `twoflag/cppcore.py`, `certify/run_certification.py`, `twoflag_stim/distance.py` | each stack builds its own C++ file, by the same rule: `$CXX` if set, else `clang++`, else `g++` | – |

"Independent" in this table means "no import and no shared code". It does not
always mean "a different idea": the copies of the toll table and of the block
dynamic programme implement the same mathematics. The independence that the
certificate relies on is of a stronger kind and is confined to
`certcheck.cpp`: the witness check (one XOR per fault) and the plain search
use none of that mathematics.

## 4. Data flow of the certificate

```
                      twoflag/cpp/twoflag.cpp --witness-stream            UNTRUSTED
                                   |
                                   |  38,465,280 lines, one per schedule:
                                   |     "<placement> <pi> V"
                                   |     "<placement> <pi> W <fault> ..."
                                   v
 stream stage         certify/certcheck.cpp --distance d                  TRUSTED
 (per d)                 - W line: XOR the listed faults; accept only
                           "parity 1, syndrome 0, flags 0", < d faults
                         - V line: prove it with the BLOCK METHOD
                         - coverage: every schedule exactly once
                                   |
                                   +--> results/d{d}_stream.json
                                   +--> results/d{d}_valid.txt.gz      (the V claims, sorted)
                                   |
 exhaustive stage     certcheck --check-list <slice> --method mitm        TRUSTED
 (per d, per shard)      every line must come back VALID (PLAIN SEARCH)
                                   |
                                   +--> results/shards/d{d}_shard{i}of{N}.json
                                   |
 gap stage            V_7 minus V_9 (3,072 schedules)                     TRUSTED
 (d = 9)              certcheck --check-list ... --max-weight 7
                         block method AND --method mitm (both required)
                                   |
                                   +--> results/d9_gap_lower_bound.json
                                   +--> results/d9_gap_lower_bound_mitm.json
                                   |
 difference stage     V_5 minus V_7 (777,216 schedules)                   TRUSTED
 (d = 7)              certcheck --check-list ... --max-weight 4, then 5
                         block method AND --method mitm (both required,
                         same verdict on every schedule)
                                   |
                                   +--> results/d7_difference_min_weight_block.json
                                   +--> results/d7_difference_min_weight_mitm.json
                                   |
 minimum stage        generator --witness-min | certcheck                 optional
 (d = 5, 7)              minimum-weight witnesses, each verified
                                   |
                                   +--> results/d{d}_minimum_witnesses.json
                                   v
 summarize            certify/run_certification.py                        TRUSTED bookkeeping
                         - every stage ran on the present sources (SHA-256 of both C++ files)
                         - coverage complete; witnesses + valid = 38,465,280
                         - shards = the contiguous slices of the valid list (recomputed hashes)
                         - block-method count = plain-search count = number of V claims
                         - gap / difference list = difference of two certified valid lists
                         - gap, difference: both methods' stage files present and holding
                                   |
                                   +--> results/certificate_summary.json   ("certified": true, and a
                                                                            flag for each statement)
                                   v
 afterwards           proof/checks/certificate_summary.py    re-checks the summary against the
                                                             sources, the lists and the report
                      proof/make_certvalues.py           --> report/proof/certvalues.tex
                                                             (the report's numbers; never hand-copied)
```

All paths under `results/` are relative to `certify/`. Every stage except
`build` takes `--results-dir DIR`, so a trial run does not touch the
recorded certificate.

## 5. Where each result file comes from

| file | written by | content |
|---|---|---|
| `certify/results/certificate_summary.json` | `python -m certify.run_certification summarize` | the certificate: counts, coverage, hashes, both methods' counts, timings, source hashes |
| `certify/results/d{5,7,9}_stream.json`, `d{5,7,9}_valid.txt.gz` | `… stream --distance d` | raw stream-stage record; the certified valid list |
| `certify/results/shards/d{d}_shard{i}of{N}.json` | `… exhaustive --distance d [--shard i --nshards N]` | plain-search confirmation of one slice of the valid list |
| `certify/results/d9_gap_lower_bound.json`, `d9_gap_lower_bound_mitm.json` | `… gap --distance 9` and `… gap --distance 9 --method mitm` (both required) | no bad set of at most 7 faults on V_7 ∖ V_9, by each method |
| `certify/results/d7_difference_min_weight_block.json`, `d7_difference_min_weight_mitm.json` | `… difference --distance 7` and `… difference --distance 7 --method mitm` (both required) | verdicts at bounds 4 and 5 on V_5 ∖ V_7, by each method: counts, verdict hashes, bad-set sizes, histogram of minimum weights |
| `certify/results/d{5,7}_minimum_witnesses.json` | `… minimum --distance d` | verified minimum-weight witnesses (upper bounds on w\*) and their histogram |
| `twoflag/results/d{5,7,9}_valid.csv.gz`, `d{d}_counts.csv`, `d{d}_summary.json`, `comparison.json` | `python -m twoflag.reproduce` | the generator's own sweep; nesting, reversal closure and legacy714 comparison |
| `twoflag/data/legacy714/legacy_d{5,7}_valid_bitset.bin.gz` | not regenerated by any command here: the D5 and D7 valid sets of the legacy714 space as computed locally with a port of the earlier code (`RESEARCH_LOG.md`, Iteration 2; the original lists were never committed), kept as data | reference for claims C4, C5 |
| `twoflag_stim/results/<set>__<exps>[__<tag>].{json,csv.gz}` | `python -m twoflag_stim.campaign SET --exps …` | exact circuit distance of every schedule of a set, with the predicted value |
| `twoflag_stim/results/solver_validation.json` | `python -m twoflag_stim.solver_check --n7 30` (the stored file has 30 D7 schedules, the default) | `dem_mindist` against Stim's untruncated search and a MILP |
| `proof/results/checks_summary.json` | `python proof/run_all.py` | every machine check with its sub-checks |
| `report/proof/certvalues.tex` | `python proof/make_certvalues.py` | TeX macros with the certificate's numbers |
| `figures/*.pdf`, `figures/*.png`, `figures/analysis_summary.json` | `python -m twoflag.analysis.make_figures` | analysis figures and every number quoted from the analysis |
| `figures/report/*` | `python report/figures_src/make_report_figures.py` | figures that only the report uses |
| `report/two_flag_report.pdf`, `report/proof/proof.pdf` | `latexmk` (see `README.md`) | the report and the stand-alone proof |

The result directories are tracked in git although the root `.gitignore`
ignores `*.json` and `*.csv`. They are re-included by `certify/results/.gitignore`,
`twoflag/results/.gitignore`, `twoflag_stim/.gitignore` (for
`twoflag_stim/results/`), `figures/.gitignore` and `figures/report/.gitignore`;
`proof/results/` has none and is re-included by the root `.gitignore`.

## 6. Conventions shared by all programs

- **Threads.** Every Python command that runs in parallel takes
  `--threads N`; without it, the environment variable `TWOFLAG_THREADS`;
  without that, a per-program default (see each `--help`). The compiled
  programs (`certcheck` and the generator) do not read
  `TWOFLAG_THREADS`: run by hand, they use all cores unless given
  `--threads N`.
- **Compiler.** The three C++ files are compiled on first use with `$CXX` if
  it is set, else `clang++`, else `g++`, flags `-std=c++20 -O3`, into a
  `build/` directory next to the source (ignored by git). A binary is rebuilt
  when its source is newer.
- **Schedules on the command line.** A placement is its 12-character string
  or its id; π is 8 digits. certcheck and the stream use
  `<placement string> <pi>`.
- **Determinism.** The stream is a deterministic function of the generator's
  source: its SHA-256 per distance is recorded in the certificate and does
  not depend on the machine or on the number of threads. Sampled checks use
  fixed seeds.
- **Stim version.** `pyproject.toml` pins `stim==1.16.0`, the version that
  produced the stored `twoflag_stim` results.
