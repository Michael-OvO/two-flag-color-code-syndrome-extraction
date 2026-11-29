# Two-flag syndrome extraction for 4.8.8 color codes

This project asks when **two flag qubits per weight-8 stabilizer** are enough
for distance-preserving syndrome extraction in the 4.8.8 (square-octagon)
color codes. The answer is exact, and it is certified by a computer.

Pato, Tansuwannont and Brown ([arXiv:2403.09978](https://arxiv.org/abs/2403.09978),
App. B) proved that **one** flag per octagon cannot preserve the distance for
any d ≥ 5. This repository settles the next case. It finds which two-flag
gadget schedules preserve d = 5, 7 and 9, and it counts all of them.

A schedule (P, π) is chosen once and used on every weight-8 check:

- P is one of the **954** placements of the two flags' four CNOTs among the
  8 data CNOTs (up to swapping the flag labels).
- π ∈ S₈ is the order of the data CNOTs.

That makes 954 × 8! = 38,465,280 schedules. The weight-4 checks use a fixed
single-flag gadget. A schedule *preserves distance d* if no set of fewer than
d faults is undetected (zero syndrome, zero flags) and still has a nontrivial
logical effect. The fault model is one noisy round followed by a perfect
readout. `certify/README.md` and `report/proof/` give the exact statement and
its assumptions.

## Results

| d | schedules that preserve d | up to time reversal | in the legacy 714 × 8! subspace |
|---|---:|---:|---:|
| 5 | **794,880** | 397,440 | 679,680 |
| 7 | **17,664** | 8,832 | 16,128 |
| 9 | **14,592** | 7,296 | 13,056 ¹ |

- The counts are certified: `certify/` decides every one of the 38,465,280
  schedules at each d on its own. An invalid schedule gets an explicit bad
  fault set that has been checked. A valid schedule is re-proved by an
  independent exhaustive search in `certify/certcheck.cpp`, which shares no
  code with `twoflag/`. The SHA-256 hashes of the valid lists are in
  `certify/README.md`.
- The valid sets are nested: D9 ⊂ D7 ⊂ D5. 3,072 schedules preserve d = 7 but
  not d = 9.
- Stim cross-checks: exact circuit-level distances of physical Stim circuits
  in `twoflag_stim/` agree schedule by schedule. They cover all 17,664
  D7-valid schedules at d = 7 and d = 9, in both X and Z sectors, and with
  R = 2 or 3 noisy rounds.
- The old code (pre-cleanup) searched only 714 of the 954 placements. The 240
  placements it missed add valid schedules but, according to the `twoflag`
  sweep, no new CNOT orders ¹.

¹ From the `twoflag` sweep only (`twoflag/results/d9_summary.json`, Iteration
3c in `RESEARCH_LOG.md`); not separately certified and not yet in the claims
register. The d = 5 and d = 7 legacy counts are claims C4 and C5.

`RESEARCH_LOG.md` records the status and evidence for every claim (C1 to C24),
including the earlier claims that turned out to be wrong.

## Repository layout

```
.
├── README.md             this file
├── CREDITS.md            who wrote what (baseline release vs. two-flag work)
├── RESEARCH_LOG.md       claims register + research history
├── pyproject.toml        package metadata (twoflag, twoflag_stim, certify) and pytest config
├── twoflag/              exact verifier: codes, 954 placements, toll tables, Python + C++ sweep
│   ├── cpp/twoflag.cpp   dependency-free C++ core (compiled on first use)
│   ├── analysis/         structure / symmetry / literature analyses, figure generation
│   └── results/          d{5,7,9}_valid.csv.gz, per-placement counts, summaries
├── twoflag_stim/         independent Stim circuits + exact DEM distance search, campaigns
├── certify/              independent certificate checker (certcheck.cpp) + driver
│   └── results/          certificate_summary.json, certified valid lists, d=9 shards
├── proof/                machine checks, one per lemma of the proof (run_all.py)
├── report/               final report (main.tex, sections/), proof (proof/), literature review, bibliography
├── figures/              analysis figures + analysis_summary.json
├── tests/                pytest suites for twoflag, twoflag_stim, analysis
├── hpc/                  SLURM scripts (d=9 certificate shards, Stim campaigns)
├── docs/earlier/         the earlier boundary-toll report (April 2026), with notes on what is superseded
└── baseline/             original release of Pato, Tansuwannont & Brown (C++ + Python), still builds
```

## Quickstart

You need Python ≥ 3.11 and a C++20 compiler. `twoflag` and `certify` use
`$CXX` and default to `clang++`. `twoflag_stim` calls `clang++`.

```bash
uv venv --python 3.11                     # creates .venv (or: python3.11 -m venv .venv)
uv pip install -e '.[test]'
source .venv/bin/activate

pytest -q -m "not slow"                   # ~1.5 min; drop -m to include the 3 slow cross-checks
```

The verifier:

```bash
python -m twoflag codes --distance 9      # validate the code: CSS, k = 1, exact distance
python -m twoflag count                   # 954 placements (714 legacy), 38,465,280 schedules
python -m twoflag check --distance 9 --placement-id 34 --pi 06723145   # one schedule -> preserves: true
python -m twoflag check --distance 9 --placement-id 34 --pi 01234567   # -> min bad weight 7, preserves: false
python -m twoflag sweep --distance 9 --out d9_valid.csv                # full sweep, a few seconds
python -m twoflag.reproduce               # regenerate twoflag/results/ (all d, legacy comparison)
```

Run `python -m twoflag <command> --help` to see every option.

## How to verify the results

**1. Certificate** (`certify/`; about 10 minutes on 18 threads, most of it the d = 9 exhaustive search; see `certify/README.md`):

```bash
python -m certify.run_certification build
python -m certify.run_certification stream --distance 5     # then 7 and 9
python -m certify.run_certification exhaustive --distance 9 --shard 0 --nshards 3   # shards 0, 1, 2
python -m certify.run_certification summarize               # -> certify/results/certificate_summary.json
```

`summarize` reports `"certified": true` and the counts above. The only code
you have to trust is `certify/certcheck.cpp`, plus the compiler and the
hardware. The witness generator (`twoflag/cpp/twoflag.cpp`) is untrusted. On
a SLURM cluster, `hpc/certify_d9_shards.sbatch` runs the d = 9 shards.

**2. Independent circuit-level check** (`twoflag_stim/`; see its README):

```bash
python -m twoflag_stim.campaign d7valid@9 --exps A,AX,B2 --limit 200 --tag sample   # Stim exact distance vs. prediction
python -m twoflag_stim.solver_check                                    # validates the DEM solver
```

The campaign writes `twoflag_stim/results/<set>__<exps>[__<tag>].{json,csv.gz}`.
Keep `--tag` on sample runs. Without it, the command above overwrites the
stored full 17,664-schedule result `d7valid_at9__A+AX+B2`. `solver_check` is
not quick: by default it runs for up to 25 minutes (`--deadline 1500`) on 17
processes (`--procs 17`), and it rewrites the tracked
`twoflag_stim/results/solver_validation.json`.

Full campaigns are long, so use `hpc/stim_campaign.sbatch` for them. Stored
results are in `twoflag_stim/results/`.

**3. Proof checks and analysis:**

```bash
python proof/run_all.py                    # every lemma's machine check -> proof/results/checks_summary.json
python proof/make_certvalues.py            # certificate numbers -> report/proof/certvalues.tex
python -m twoflag.analysis.make_figures    # figures/*.pdf|png + figures/analysis_summary.json
```

**4. Report.** The full report (`report/main.tex`: results, verification
architecture, structure, literature, and the complete proof as Part II) and the
standalone proof both use `report/references.bib` via their `latexmkrc`:

```bash
python report/figures_src/make_report_figures.py   # figures/report/*.pdf
(cd report && latexmk -pdf main.tex)                # full report, ~60 pages (prebuilt: report/two_flag_report.pdf)
(cd report/proof && latexmk -pdf proof.tex)         # proof only
```

## Baseline: the single-flag concatenated Steane release

`baseline/` holds the original code and data release for *Concatenated Steane
code with single-flag syndrome checks*. It includes the C++ simulator and
decoders and the `concatenated_steane` Python package. Its build and tests
still work:

```bash
cd baseline
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build build -j 8 --target steane_test
hack/tests -f                              # C++ unit tests (5 need conf/*.json files that are not in the repo)
pytest concatenated_steane -q              # needs baseline/requirements.txt (cirq-core, stimcirq, galois, ...)
```

`baseline/README.md` has the original setup, sampling, decoding, plotting and
data-reproduction guide. The files are the original import, with only
platform build fixes; `baseline/README.md` lists each change. The later
two-flag edits to these files are not included, and they remain in the tag
`archive/pre-cleanup`.

## History

The 2025-06 to 2026-04 exploration code was removed from the tree in the
cleanup. That includes the SAT and Stim searches in `stim_analysis/`, the
D5 SLURM shard scripts and the legacy C++ verifiers. Some of it was
superseded, and some was wrong: the old D9 Stim circuits had the wrong CNOT
direction (`RESEARCH_LOG.md` C9). All of it is kept at the git tag
`archive/pre-cleanup`:

```bash
git show archive/pre-cleanup --stat
git checkout archive/pre-cleanup -- stim_analysis    # restore a directory, if ever needed
```

The tag is pushed separately from the branch: `git push origin archive/pre-cleanup`.

## Credits and citation

The baseline release, and the infrastructure this project grew from, is by
**Balint Pato, Theerapat Tansuwannont and Kenneth R. Brown**. The two-flag
4.8.8 work is by **Michael Wang**. See [CREDITS.md](CREDITS.md).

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
