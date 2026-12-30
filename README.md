# Two-flag syndrome extraction for 4.8.8 color codes

This project asks when **two flag qubits per weight-8 stabilizer** are enough
for distance-preserving syndrome extraction in the 4.8.8 (square-octagon)
color codes. They are, at every odd distance d ≥ 5, if the gates are applied in a suitable order.

Pato, Tansuwannont and Brown ([arXiv:2403.09978](https://arxiv.org/abs/2403.09978),
App. B) proved that **one** flag per octagon cannot preserve the distance for
any d ≥ 5. This repository settles the next case. It proves that two flags
suffice at every odd d ≥ 5, determines which gadget schedules preserve each distance, and certifies the
counts at d = 5, 7, 9 and 11 by computer.

A schedule (P, π) is chosen once and used on every weight-8 check:

- P is one of the **954** placements of the two flags' four CNOTs among the
  8 data CNOTs (up to swapping the flag labels).
- π ∈ S₈ is the order of the data CNOTs.

That makes 954 × 8! = 38,465,280 schedules. The weight-4 checks use a fixed
single-flag gadget. A schedule *preserves distance d* if no set of fewer than
d faults is undetected (zero syndrome, zero flags) and still has a nontrivial
logical effect. The fault model is one noisy round followed by a perfect
readout. `certify/README.md` and `report/proof/` give the exact statement and
its assumptions; `docs/GLOSSARY.md` defines every term.

## Results

| d | schedules that preserve d | up to time reversal | in the legacy714 subspace (714 × 8!) |
|---|---:|---:|---:|
| 5 | **794,880** | 397,440 | 679,680 |
| 7 | **17,664** | 8,832 | 16,128 |
| 9 | **14,592** | 7,296 | 13,056 |

**All odd distances.** In the one-round model the same **14,592** shared
schedules are the valid ones at every odd distance from 9 onward. Each of them also
works at 5 and 7. At 3 there is no octagon. For example, use
`12DDD1DDDD2D` with data order `06723145`. The proof is Theorem T10 in
`report/proof/09_sufficiency.tex` (first version: [chain proof](experiments/sweep/chain.pdf)). All theorems of the article, the three counts,
and the statements on repeated rounds are verified in Lean 4: see [`experiments/formal_spec`](experiments/formal_spec/README.md), where
`Spec.lean` contains the definitions and `Theorems.lean` the statements. See [21 fixed tests](experiments/sweep/MINIMAL.md) and
[Duke experiments](experiments/sweep/README.md). For repeated rounds see Theorems T6 and T11
(schedules that change between rounds, d ≥ 7). A draft on [fixed subrounds](experiments/sweep/fixed_order.pdf)
has not been reviewed.

- **The counts are certified.** `certify/` decides every one of the
  38,465,280 schedules at each d on its own. An invalid schedule gets an
  explicit bad fault set, which the checker verifies. A valid schedule is
  proved valid by the checker `certify/certcheck.cpp` with two exact methods,
  a fast *block method* and a plain meet-in-the-middle search, and the
  certificate requires them to agree on every valid schedule. The checker
  shares no code with `twoflag/`. The SHA-256 hashes of the valid lists are
  in `certify/README.md`.
- **The valid sets are nested:** D9 ⊂ D7 ⊂ D5. 3,072 schedules preserve d = 7
  but not d = 9, and each of them has a smallest bad set of exactly 8 faults
  at d = 9 (also certified, by both methods). One step down the analogue
  fails: of the 777,216 schedules that preserve d = 5 but not d = 7, 269,760
  have a smallest bad set of 5 faults at d = 7 and 507,456 one of 6 faults
  (also certified, by both methods).
- **At d = 11 nothing more is lost:** the valid schedules are exactly the
  14,592 of d = 9, certified by the same checker (`certify/results/d11/`). For larger d this is the theorem above.
  Independent computations, one of them with software written by others (`experiments/tropidist/`), find the
  same set at every odd d up to 33 (`experiments/beyond_d9/`). For every odd d ≥ 5 one flag on a single
  octagon loses the distance (`report/proof/08_alldistances.tex`).
- **What is trusted.** Only the C++ checker, the bookkeeping of its driver
  (including the SHA-256 equalities its rule uses), the compiler and the
  hardware. The program that finds the schedules
  (`twoflag/`) is not trusted, and no certified claim rests on Stim.
- **Corroboration by physical circuits.** `twoflag_stim/` builds Stim
  circuits and computes their exact circuit-level distance with its own
  search. The distances agree schedule by schedule with the certified
  values: on all 17,664 D7-valid schedules at d = 7 and d = 9, in both X and
  Z sectors, and with R = 2 or 3 noisy rounds.
- **The earlier search was incomplete.** The code before the cleanup covered
  only 714 of the 954 placements. The 240 placements it missed add valid
  schedules but no new CNOT orders.

`RESEARCH_LOG.md` records the status and evidence of every claim (C1 to C38),
including the earlier claims that turned out to be wrong. The last column of
the table is claim C25, recomputed from the certified lists.

## Repository layout

```
.
├── README.md             this file
├── RESEARCH_LOG.md       claims register + research history
├── CREDITS.md            who wrote what (baseline release vs. two-flag work)
├── pyproject.toml        packages (twoflag, twoflag_stim, certify), dependencies, pytest config
├── docs/                 GLOSSARY, ARCHITECTURE, block_method, baseline_comparison, stim_search_audit
│   └── earlier/          the earlier boundary-toll report (April 2026), with notes on what is superseded
├── twoflag/              the fast verifier (untrusted): codes, placements, toll tables, sweeps
│   ├── placements.py permutations.py legacy714.py schedule.py    the schedule space
│   ├── columns.py tables.py verify.py bruteforce.py              fault model, toll tables, verdicts
│   ├── cpp/twoflag.cpp   dependency-free C++ core and witness generator (compiled on first use)
│   ├── cpp/fast_sweep.cpp   joint frontier and all-distance chain sweeps
│   ├── cpp/compact_sweep.cpp   21-test generator and graph count
│   ├── analysis/         structure / symmetry / literature analyses, figure generation
│   └── results/          d{5,7,9}_valid.csv.gz, per-placement counts, summaries
├── certify/              the certificate (trusted): certcheck.cpp + driver run_certification.py
│   └── results/          certificate_summary.json, certified valid lists, stage files
├── twoflag_stim/         independent Stim circuits + own exact DEM distance search, campaigns
├── proof/                machine checks, one script per statement of the proof (INDEX.md, run_all.py)
├── report/               report (main.tex, sections/), proof (proof/), literature review, bibliography
├── figures/              analysis figures + analysis_summary.json
├── tests/                pytest suites for twoflag, twoflag_stim, analysis (certify/ and proof/ have their own tests/)
└── hpc/                  SLURM templates (d = 9 plain-search shards, Stim campaigns)
```

`docs/ARCHITECTURE.md` explains how the four stacks (`twoflag`, `certify`,
`twoflag_stim`, `proof`) are kept independent, what is trusted, and which
command writes each result file.

## Install

You need Python ≥ 3.11, [uv](https://docs.astral.sh/uv/) (or plain `venv` and
`pip`) and a C++20 compiler. The three C++ programs are compiled on first use
with `$CXX` if it is set, else `clang++`, else `g++`.

```bash
git clone https://github.com/Michael-OvO/two-flag-color-code-syndrome-extraction
cd two-flag-color-code-syndrome-extraction
git checkout two-flag-proof               # this work lives on this branch until it is merged into main
uv venv --python 3.11                     # creates .venv   (or: python3.11 -m venv .venv)
uv pip install -e '.[test]'               # numpy, scipy, stim 1.16.0, matplotlib; extra "test" adds pytest
source .venv/bin/activate
```

Stim is pinned to 1.16.0, the version that produced the stored
`twoflag_stim` results. Every Python command that runs in parallel takes
`--threads N`; without it, the environment variable `TWOFLAG_THREADS` sets
the number of threads. Direct native invocations ignore `TWOFLAG_THREADS`.
The fast sweeps default to one thread. The reference generator and
`certcheck` use all cores unless given `--threads N`.

## Run the tests

```bash
pytest -q -m "not slow"                   # a few minutes on 4 threads
pytest -q                                 # also the tests marked slow (mostly re-runs of proof checks): a few minutes more
```

The suites are `tests/`, `certify/tests/` and `proof/tests/`; they compile
the C++ programs on first use. At the commit of the re-certification
(`18a6cfb`) there were 372 tests, 22 of them marked slow, and all passed.
The tree that added the `difference` stage collects 479 (22 marked slow), and all passed;
`pytest --collect-only -q` gives the current number.

## Use the verifier

```bash
python -m twoflag codes --distance 9      # validate the code: CSS, k = 1, exact distance
python -m twoflag count                   # 954 placements (714 legacy), 38,465,280 schedules
python -m twoflag check --distance 9 --placement-id 34 --pi 06723145   # one schedule -> "preserves": true
python -m twoflag check --distance 9 --placement-id 34 --pi 01234567   # -> min bad weight 7, "preserves": false
python -m twoflag sweep --distance 9 --out d9_valid.csv                # full sweep
python -m twoflag sweep --distance 101 --counts d101_counts.csv        # explicit joint minimum
python -m twoflag sweep --distance 1000001 --engine chain              # apply the chain argument
python -m twoflag sweep --distance 1000001 --engine compact            # count with 21 tests
python -m twoflag sweep --distance 9 --engine reference                # original per-table solver
python -m twoflag.reproduce --out-dir /tmp/twoflag_results             # all d + legacy714 comparison
```

The default sweep uses the frontier. For a single schedule, `check`
reports an exact capped minimum by default. On failure `--engine compact`
reports the first witness and `--engine chain` reports a best single-block
witness. Both can exceed the global minimum. See the
[worked example](experiments/sweep/WITNESSES.md).

`python -m twoflag <command> --help` lists every option. Without `--out-dir`,
`twoflag.reproduce` rewrites the tracked files in `twoflag/results/`.

## Re-run the certificate

About 12 minutes in the recorded runs (10 threads; the `difference` stages
on 6), nearly all of it the plain search: the d = 9 shards, the gap stage and
the difference stage. `certify/README.md` explains each stage, the rule for
`certified` and why the result is a proof.

```bash
cert() { python -m certify.run_certification "$@"; }
cert build                                         # compile generator and checker; checker self-test
for d in 5 7 9; do cert stream --distance $d; done # witnesses, coverage, block-method proofs (10-16 s each)
cert exhaustive --distance 5                       # plain search on the valid list
cert exhaustive --distance 7
for i in 0 1 2; do cert exhaustive --distance 9 --shard $i --nshards 3; done   # about 2.5 min per shard
cert gap --distance 9                              # exactly 8 faults on the 3,072 schedules of D7-valid minus D9-valid
cert gap --distance 9 --method mitm                # the same by the plain search; both are needed (about 1.5 min)
cert difference --distance 7                       # weights 5 and 6 on the 777,216 schedules of D5-valid minus D7-valid
cert difference --distance 7 --method mitm         # the same by the plain search; both are needed (about 2 min)
cert minimum --distance 5                          # optional: minimum-weight witnesses (also 7)
cert summarize                                     # -> certify/results/certificate_summary.json
```

`summarize` needs the stream stage file of all three distances; without one
it names the stage to run and writes nothing. Otherwise it writes the summary
and reports `"certified": true` for the counts if every stage they need is
present and holds, or says which is missing. The gap and difference
statements have flags of their own (`further_statements`); each is certified
only if the stage files of both methods are present and hold.
Add `--results-dir DIR` to every stage except `build` to try a run without
touching the recorded certificate in `certify/results/`. On a SLURM cluster,
`hpc/certify_d9_shards.sbatch` runs the d = 9 shards.

To ask the checker about schedules of your own:

```bash
certify/build/certcheck --distance 9 --threads 4 --check-list my_schedules.txt                 # lines "<placement> <pi>"
certify/build/certcheck --distance 9 --threads 4 --check-list my_schedules.txt --method mitm   # the plain search instead
certify/build/certcheck --distance 9 --threads 4 --check-list my_schedules.txt --max-weight 7  # no bad set of at most 7 faults?
```

## Corroborating checks

**Physical circuits** (`twoflag_stim/`; see its README):

```bash
python -m twoflag_stim.campaign d7valid@9 --exps A,AX,B2 --limit 200 \
       --tag sample --results-dir /tmp/stim_sample                       # exact circuit distance vs. prediction
python -m twoflag_stim.solver_check --n7 30 --results-dir /tmp/solver_check   # the DEM search vs. two reference solvers
```

A campaign writes `<set>__<exps>[__<tag>].{json,csv.gz}` into
`--results-dir`, which defaults to the tracked directory
`twoflag_stim/results/`. There, a run without `--tag` overwrites the stored
result of the same set and experiments (for the command above, the result of
all 17,664 schedules, `d7valid_at9__A+AX+B2`), so give sample runs a tag or
their own directory. The stored `solver_validation.json` was made with
`--n7 30` (30 D7 schedules), which is now the default. `solver_check` runs for up to
25 minutes by default (`--deadline 1500`) and, without `--results-dir`,
replaces the tracked file. Full campaigns are long; use
`hpc/stim_campaign.sbatch`.

**Proof checks and analysis:**

```bash
python proof/run_all.py --out /tmp/checks_summary.json   # all 37 machine checks; proof/INDEX.md maps them to statements
python proof/make_certvalues.py                          # certificate numbers -> report/proof/certvalues.tex
python -m twoflag.analysis.make_figures --out /tmp/figures   # figures + analysis_summary.json
```

Without `--out`, `run_all.py` rewrites `proof/results/checks_summary.json`
and `make_figures` rewrites `figures/`.

**Report.** The report (`report/main.tex`: results, verification
architecture, structure, literature, and the complete proof as Part II) and
the stand-alone proof both use `report/references.bib` through their
`latexmkrc`:

```bash
python report/figures_src/make_report_figures.py   # figures/report/*.pdf
(cd report && latexmk -pdf main.tex)                # the report
(cd report/proof && latexmk -pdf proof.tex)         # the proof alone
```

**Article and Supplemental Material.** The supplement (`paper/two_flag_supplement.pdf`) consists of the
proof sections of `report/proof/` and of the data and details in `paper/supplement/1*.tex`, with S-numbers; the article cites those numbers through `paper/smrefs.tex`:

```bash
(cd paper/supplement && latexmk)                    # paper/two_flag_supplement.pdf
python paper/scripts/make_smrefs.py                 # paper/smrefs.tex
(cd paper && latexmk)                               # paper/two_flag_paper.pdf
```

A prebuilt copy of the report is tracked as `report/two_flag_report.pdf`
(and of the proof as `report/proof/proof.pdf`). It is rebuilt only when it
is committed, so check with `git log -1 -- report/two_flag_report.pdf` that
it is not older than the last change under `report/`, or build it as above.

## Documentation

| file | content |
|---|---|
| `RESEARCH_LOG.md` | every claim with its status and evidence; the history of the research |
| `certify/README.md` | the certified statement, the two methods, the two statements about minimum weights, the rule for `certified`, what is trusted (including the role of SHA-256), how to reproduce |
| `docs/GLOSSARY.md` | one meaning per term; naming collisions and how they were resolved |
| `docs/ARCHITECTURE.md` | packages, trust, deliberate duplication, data flow, origin of each result file |
| `docs/block_method.md` | the fast exact method of the checker and its lemmas, in plain language |
| `docs/baseline_comparison.md` | results and speed against Pato's code and the earlier two-flag checker |
| `docs/stim_search_audit.md` | where Stim is used, and why no certified claim rests on it |
| `twoflag_stim/README.md` | the Stim circuits, the exact DEM search and its proof, campaign results |
| `proof/INDEX.md` | statement of the proof ↔ machine-check script |

## Baseline: the single-flag concatenated Steane release

The project started from the code and data release for *Concatenated Steane
code with single-flag syndrome checks* (Pato, Tansuwannont and Brown,
[Zenodo](https://doi.org/10.5281/zenodo.13312437), CC BY 4.0). It is **not part
of this repository**, and no verifier, certificate or proof needs it. Only two
comparisons use it: 4.8.8 against the concatenated Steane code
(`experiments/488_vs_steane/`) and `docs/baseline_comparison.md`.

The changes made for them are in
`experiments/488_vs_steane/baseline_changes.patch`. The patched release, with
its build instructions, is kept in the history at the tag
`archive/with-baseline`. To put it at `baseline/`, where the job scripts expect
it (the directory is ignored by git):

```bash
git archive archive/with-baseline baseline | tar x
```

## History

The 2025-06 to 2026-04 exploration code was removed from the tree in the
cleanup. That includes the SAT and Stim searches in `stim_analysis/`, the
D5 SLURM shard scripts and the earlier C++ verifiers. Some of it was
superseded, and some was wrong: the old D9 Stim circuits had the wrong CNOT
direction (`RESEARCH_LOG.md` C9). All of it is kept at the git tag
`archive/pre-cleanup`:

```bash
git show archive/pre-cleanup --stat
git checkout archive/pre-cleanup -- stim_analysis    # restore a directory, if ever needed
```

The tag is pushed separately from the branch: `git push origin archive/pre-cleanup`.

## Credits and citation

The two-flag 4.8.8 work is by **Michael Wang**. The question, and the baseline
release that the project started from, are by **Balint Pato, Theerapat
Tansuwannont and Kenneth R. Brown**. See [CREDITS.md](CREDITS.md).

Code and data are under the MIT licence ([LICENSE](LICENSE)). It does not cover
the text and figures of the article and the report (`paper/`, `report/`), nor
the parts of the baseline release (CC BY 4.0) that appear as context in
`experiments/488_vs_steane/baseline_changes.patch`.

If you use the baseline code or data, cite the Zenodo dataset (BibTeX in
`CREDITS.md`, doi:[10.5281/zenodo.13312437](https://doi.org/10.5281/zenodo.13312437))
and arXiv:2403.09978. To cite the two-flag results, use:

```bibtex
@software{wang_twoflag_488,
  author = {Wang, Michael},
  title  = {Two-flag syndrome extraction for 4.8.8 color codes:
            exact verifier and certified schedule counts},
  year   = {2026},
  url    = {https://github.com/Michael-OvO/two-flag-color-code-syndrome-extraction}
}
```
