# paper/: the journal article

"Two flag qubits per octagon preserve the distance of all triangular 4.8.8 color codes",
Michael Wang, Balint Pato, Kenneth R. Brown.

Target: Physical Review A, Regular Article, REVTeX 4.2 (`aps,pra,reprint`). The reasons for
the venue are in `VENUE.md`. `PLAN.md` is the plan of the first, long version (36 pages). The
article was shortened on 2026-12-24; everything else is in the supplement. It was restructured and rewritten on
2026-12-30 after B. Pato's comments, and on the same day once more around one argument, the critical patterns (15 pages), and
in the night of 2026-12-30 the theorem for all distances and its formal verification were added (16 pages).
Since 2026-12-31 the formal verification covers all theorems.

## Rules for the text

- The article follows one line: why the question matters; why the existing tests do not answer it; separation of
  circuit and code; what the code requires (critical patterns); which schedules satisfy it; certification; repeated
  rounds and error rates; discussion. Data, proofs, and technical details go to the supplement.
- Each section opens with its finding, and the evidence stands next to the claim.
- Ordinary journal prose (B. Pato's comments): no slogans, no questions as display text, no remarks on
  what the reader should trust or find surprising, no reading guide, no announcement of a fact before the fact.
- No metaphors for technical terms. A pattern has a *toll* and a *completion weight*; a set of four qubits in which a
  logical operator of weight d meets an octagon is a *critical pattern*. There are no prices, demands, or silenced flags. Faults *produce* a pattern if
  they leave an error on exactly its qubits and raise no flag; errors on the data qubits count, whereas the toll counts only
  faults in the gadget. The three programs are the *pattern search*, the *generator*, and the *checker*; "criterion" is
  only the t-flag criterion of the literature. Flags are *not shared between gadgets* (not "private").
- The article has no symbol for the code; the supplement writes D_d (its \mathcal{C}(S) is the set of columns).
- Say each thing once. Caveats are collected in Sec. VIII B, not repeated next to every claim.
- The name of a statement carries its kind of evidence (table below); Results and Observations also say "certified" or "computed".
- After each statement, name the item of the supplement that contains the proof.
- Introduce an idea in words before its formula. New terms go into Table I.
- A speed factor compares times of the same machine and the same number of threads (`scripts/measure_timing.py`).
- After a statement, a full sentence says where the proof is; no bare parentheses.

## Build

```
.venv/bin/python paper/scripts/make_values.py     # result files -> paper/values.tex (about 2 s)
(cd paper/supplement && latexmk)                  # -> paper/two_flag_supplement.pdf
.venv/bin/python paper/scripts/make_smrefs.py     # numbers of the supplement -> paper/smrefs.tex
(cd paper && latexmk)                             # -> paper/two_flag_paper.pdf; aux files in paper/build/
```

`latexmkrc` sets the job name, the auxiliary directory `build/` (in `.gitignore`) and the
BibTeX paths. The last build has no errors, no undefined references or citations and no
overfull boxes; the remaining warnings are a few underfull boxes in narrow table cells, the
usual `nameref` and REVTeX `jnrlst` notices, and BibTeX's "empty year in SM" for the
Supplemental Material entry.

## Files

| File | Content |
|---|---|
| `main.tex` | preamble, macros, title, the list of inputs; **all items the author must supply are marked `TODO-AUTHOR` at the top** |
| `shared.tex` | macros used by the article and the supplement: generated numbers, figure files |
| `sections/00_abstract.tex` ... `09_endmatter.tex` | abstract; I Introduction; II Codes, circuits, and fault model; III Separation of the circuit from the code; IV Conditions imposed by the code (critical patterns); V Valid schedules; VI Certification; VII Repeated rounds and logical error rates; VIII Discussion; IX Conclusion and outlook; acknowledgments, data availability, conflicts of interest, AI use disclosure |
| `refs.bib` | references of the article and of the supplement; every entry cited in the supplement is cited in the article (an APS rule, tested) |
| `values.tex` | **generated**; every number of the article, printed with `\val{key}` |
| `scripts/make_values.py` | generator of `values.tex`; reads the repository read-only, writes only `values.tex`, and stops if the result files disagree with each other or with the certified sources |
| `supplement/` | the Supplemental Material: title and introduction in `supplement.tex`; S1-S10 are the proofs, `report/proof/0*.tex`; S11-S19 are the data and details, `supplement/1*.tex` |
| `smrefs.tex`, `scripts/make_smrefs.py` | **generated** numbers of the supplement, printed with `\smref{label}`, and their generator |
| `scripts/make_submission.py` | packs the sources for a journal or arXiv into `build/two_flag_submission.tar.gz` and checks that they compile alone |
| `latexmkrc`, `.gitignore` | build configuration |
| `figures/` | **not written by the text author**: figure PDFs, their scripts and `FIGURES.md` |
| `two_flag_paper.pdf` | the built article |

## Where every number comes from

No number is typed in the `.tex` files. `scripts/make_values.py` reads:

| Keys | Source | Status in the article |
|---|---|---|
| `cert.*` | `certify/results/certificate_summary.json` (including the gap stage at d = 9 and the difference stage at d = 7, `cert.gap.*` and `cert.diff.*`) | computer-certified |
| `cert.11.*` | `certify/results/d11/` (merged record, stream, negative control) | computer-certified |
| `dp.*` | `experiments/beyond_d9/logs`, `experiments/beyond_d9/r5/logs` (frontier DP, octagon profiles, odd d = 11 to 33) | computer-assisted, reviewed (`experiments/beyond_d9/review/`) |
| `s8.*`, `s10.*`, `s11.*` | `experiments/488_vs_steane/results/` | numerical corroboration |
| `lists.*`, `orbit.*` | recomputed by the script from `certify/results/d{5,7,9}_valid.txt.gz` (SHA-256 checked): nesting, time-reversal closure, placements, data orders, flag-window property, placement classes of V9, the label group of order 32 and the 232 orbits of V9 | computed from the certified lists |
| `code.*`, `block.*` | the supports parsed from `certify/certcheck.cpp` (the certified source, SHA-256 checked) | problem statement |
| `stim.*` | `twoflag_stim/results/*.json` | numerical corroboration |
| `ana.*` | `figures/analysis_summary.json`, `figures/report/report_numbers.json` | computer-assisted |
| `chk.*` | `proof/results/checks_summary.json` (41 scripts, 369 checks) | computer-assisted / corroboration |
| `trop.*` | `experiments/tropidist/logs` | check with foreign software; corroboration |
| `search.*` | `paper/scripts/search_numbers.json` (written by `measure_search.py`) and `search_timing.json` (written by `measure_timing.py`: every program on the same laptop, one thread) | cost of the fast search and times |
| `crit.*`, `pat.*` | `figures/data/fig16_critical.numbers.json`, `pattern_timing.json` (written by `measure_patterns.py`, same laptop, one thread), compared with `checks_summary.json` | computer-assisted |
| `lean.*` | `experiments/formal_spec/` (`Spec.lean`, `recorded_run.txt`) | formally verified |
| `sweep.*` | `twoflag/results/d{5,7,9}_summary.json` | untrusted generator |
| `base.*` | `docs/baseline_comparison.md` (transcribed in the script, each value checked to be present in the note) | record of one measurement |
| `dec.*` | `experiments/decoders/results/` (`summary.json`, samples with equal priors) | numerical corroboration |
| `mem.*` | `experiments/memory/results/` (census CSV files, their meta files, `summary.json`) | numerical corroboration |
| `mut.*` | message of commit `c4b7ef2` (mutation test, 93 of 95) | record |
| `res.*` | arithmetic on the gadget definition | - |

A key without a value prints a red marker and a `papervalues` warning in the log.

Checks done while writing, beyond reading the files:

- the certified checker was compiled from `certify/certcheck.cpp` into a scratch directory
  (nothing written to the repository); its self-test passed; `--distance 7 --max-weight 5`
  on the 777,216 schedules of V5 minus V7 gave 269,760 BAD / 507,456 VALID and
  `--max-weight 4` gave 777,216 VALID (4 threads, 13 s), which reproduces the two numbers of
  `docs/block_method.md`; `--distance 9 --max-weight 7` on V7 minus V9 gave 3,072 VALID and
  `--max-weight 8` gave 3,072 BAD;
- the bad set of Fig. 3(b) was checked by hand against the supports of D5;
- Bombin and Martin-Delgado, Chao and Reichardt (d + 1 extra qubits), Shor and Steane were
  checked on their arXiv abstract pages on 2026-11-30.

## Vocabulary of evidence (used consistently)

| Kind | Environment | Meaning |
|---|---|---|
| proved | Theorem, Proposition, Corollary | written proof in the supplement; an exhaustive computation inside a proof is named in the text |
| computer-certified | Result | decided schedule by schedule by `certify/certcheck.cpp` (Sec. VI) |
| computer-assisted | Observation | exhaustive computation outside the checker |
| corroboration | (text) | agreement with independent computations; nothing is deduced from it |

## Figures

`shared.tex` defines the file names once (`\FigPatches` = `fig01_lattice.pdf`, ...,
`\FigOneFlag` = `fig11_oneflag.pdf`) and includes each with `\paperfig`, which prints a
framed note when a file is missing, so the build never breaks. Labels are those of
`figures/FIGURES.md`. The article prints F1-F3, F16, F17, F7 and the d = 5 memory figure; the supplement prints the others.
`fig12_timing.pdf` was **removed** (no longer built by `make_all.py`): its two fastest bars are labelled "block
method (prototype)" 110 microseconds and "toll-table method (prototype)" 70 microseconds,
whereas `docs/baseline_comparison.md` and Table VIII call the 70-microsecond program the
prototype of the block method. Seen in passing in `fig03_columns.pdf`, panel (b): the
headings "syndrome s (check)" and "flags f (...)" touch.

## Open items

To be supplied or decided by the author (marked `TODO-AUTHOR` in the sources):

1. Filled in on 2026-12-24: affiliations, contact e-mail, computing acknowledgment,
   conflict-of-interest statement (none, stated by the owner). Still open: B. Pato and
   K. R. Brown confirm their affiliation lines and the conflict-of-interest statement; funding.
2. AI Use Disclosure (`sections/09_endmatter.tex`): filled in from the local Claude Code session
   logs (from 2026-11-29 on). Exact versions of the earlier Claude and Codex tools are not
   recorded, and the article says so. The APS policy also asks that AI-generated figures be
   explained; where to say this is the author's decision (`figures/FIGURES.md`, last section).
3. The author's personal reading of the trusted core (problem statement and witness check of
   `certify/certcheck.cpp`, supplement Sec. S7.4, the statements of the propositions and
   theorems).
4. Repository: `LICENSE` is MIT (code and data). No archive DOI yet; the Data Availability
   statement must cite it once it exists.
5. Supplemental Material: done (`two_flag_supplement.pdf`). The authors still have to read it.
6. Novelty (Sec. VIII A, last paragraph): Du et al., Adv. Quantum Technol. 7,
   2300291 (2024) has not been read; the flag count of the Takada-Fujii octagon gadget is not
   pinned down; the preprint search must be repeated on the submission date; the journal
   status of the six preprint entries of `refs.bib` must be rechecked.
7. The paragraph on the minimum-distance search of the baseline release (supplement, "Comparison with earlier programs") concerns
   code written by others and should be shown to its authors before submission.
