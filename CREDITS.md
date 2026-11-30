# Credits

## Original release: Pato, Tansuwannont and Brown

This repository started as the code and data release for

> Balint Pato, Theerapat Tansuwannont, Kenneth R. Brown,
> "Concatenated Steane code with single-flag syndrome checks",
> [arXiv:2403.09978](https://arxiv.org/abs/2403.09978).

Balint Pato wrote that release: the C++ simulator, decoders, lookup-table
tooling and experiments, the `concatenated_steane` Python package (circuit
generation, reproduction and plotting), and the build and test scripts. It
also includes vendored third-party code: TCLAP in `deps/`, and CMake modules in
`cmake/` under their own licences. The release lives on in
[`baseline/`](baseline/), as originally imported apart from a few
platform build fixes. Its original reproduction
instructions are in [`baseline/README.md`](baseline/README.md). The upstream
repository is https://gitlab.com/dqc/error_correction/concatenated_steane.

Michael Wang imported the C++ part in commit `ce5cd74` and the Python package
in `cad5aa7`. Every commit in this git history is his, including the import
commits, so git authorship does not show who wrote the baseline code.

Please cite the dataset if you use the baseline:

```bibtex
@dataset{pato_2024_13312437,
  author       = {Pato, Balint and
                  Tansuwannont, Theerapat and
                  Brown, Kenneth R},
  title        = {{Code and data for ``Concatenated Steane code with
                   single-flag syndrome checks''}},
  month        = aug,
  year         = 2024,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.13312437},
  url          = {https://doi.org/10.5281/zenodo.13312437}
}
```

and the paper (arXiv:2403.09978). Its Appendix B no-go result for one flag per
weight-8 check is the starting point of the two-flag question.

## Two-flag 4.8.8 work: Michael Wang

Michael Wang did the two-flag syndrome-extraction research for 4.8.8 color
codes, 2025-06 to 2026-11. That covers everything outside `baseline/`:

| path | content |
|---|---|
| `twoflag/` | exact verifier (Python and C++), sweeps, analysis |
| `twoflag_stim/` | independent Stim circuits and exact DEM-distance search |
| `certify/` | independent certificate checker (`certcheck.cpp`) and its driver |
| `proof/`, `report/` | machine-checked lemmas, proof write-up, literature review |
| `figures/`, `tests/`, `hpc/` | figures, test suites, SLURM scripts |
| `docs/` | glossary, architecture, the block method, the baseline comparison, the Stim audit |
| `docs/earlier/` | the earlier boundary-toll report (April 2026) |
| `RESEARCH_LOG.md` | claims register and research history |

In `baseline/`, his only changes are the platform build fixes listed in
`baseline/README.md`. His later two-flag edits to the baseline C++ sources
(D9 effective parity, schema parser, two-flag time decoder) were removed in
the cleanup and remain in the tag `archive/pre-cleanup`.

The exploratory code from 2025-06 to 2026-04 has been removed from the tree.
It includes the `stim_analysis/` SAT and Stim searches, the D5 shard scripts
and the earlier two-flag C++ programs. All of it is kept at the git tag
`archive/pre-cleanup`.

`docs/baseline_comparison.md` compares the checkers of this repository with
Balint Pato's unmodified code in `baseline/` and with the earlier two-flag
checker at that tag, on samples at d = 5 and d = 7. It also records one
difference in reported values that comes from the baseline's `spark_logical`
function; it changed no verdict on the schedules and gadgets compared.

## Third-party software

The two-flag work uses [Stim](https://github.com/quantumlib/Stim) (Craig
Gidney; version 1.16.0, pinned in `pyproject.toml`) to build circuits and
their detector error models, NumPy, SciPy (with the HiGHS solver, as one
reference solver) and Matplotlib. None of them is part of the trusted
checker, which is a single C++ file without dependencies.
