# paper/: the journal article

"Certified two-flag syndrome extraction for triangular 4.8.8 color codes up to distance 11",
Michael Wang, Balint Pato, Kenneth R. Brown.

Target: Physical Review A, Regular Article, REVTeX 4.2 (`aps,pra,reprint`). The reasons for
the venue are in `VENUE.md`, the plan the text follows is `PLAN.md`. Draft of 2026-12-23:
35 two-column pages.

## Build

```
.venv/bin/python paper/scripts/make_values.py     # result files -> paper/values.tex (about 2 s)
cd paper && latexmk                               # -> paper/two_flag_paper.pdf; aux files in paper/build/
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
| `sections/00_abstract.tex` ... `10_endmatter.tex` | abstract; I Introduction; II Setting; III Main results; IV Reduction; V Certification; VI Repeated rounds and circuit-level corroboration; VII Structure; VIII Relation to earlier work and tools; IX Discussion; X Conclusion, Acknowledgments, Data availability, AI use disclosure |
| `appendices/A_proofs.tex` ... `G_placeholder.tex` | A proof sketches; B the block method (complete proof); C plain search, acceptance of a bad set, coverage; D the codes (supports); E reproducibility (commands, hashes, run times); F all valid schedules at d = 9 (232 orbit representatives); G reserved for d >= 11 and structural proofs |
| `refs.bib` | 27 entries: a subset of `report/references.bib` plus four entries verified on arXiv on 2026-11-30 (Bombin and Martin-Delgado, Shor, Steane) and the Zenodo record of the baseline release |
| `values.tex` | **generated**; every number of the article, printed with `\val{key}` |
| `scripts/make_values.py` | generator of `values.tex`; reads the repository read-only, writes only `values.tex`, and stops if the result files disagree with each other or with the certified sources |
| `latexmkrc`, `.gitignore` | build configuration |
| `figures/` | **not written by the text author**: figure PDFs, their scripts and `FIGURES.md` |
| `two_flag_paper.pdf` | the built article |

`values.tex` and `scripts/` are named in `PLAN.md` Section 3; they are the only files here
outside the list main.tex / refs.bib / sections / appendices / latexmkrc / README.

## Where every number comes from

No number is typed in the `.tex` files. `scripts/make_values.py` reads:

| Keys | Source | Status in the article |
|---|---|---|
| `cert.*` | `certify/results/certificate_summary.json` (including the gap stage at d = 9 and the difference stage at d = 7, `cert.gap.*` and `cert.diff.*`) | computer-certified |
| `cert.11.*` | `certify/results/d11/` (merged record, stream, negative control) | computer-certified |
| `dp.*` | `experiments/beyond_d9/logs`, `experiments/beyond_d9/r5/logs` (frontier DP, octagon profiles, odd d = 11 to 33) | computer-assisted, unrefereed |
| `s8.*`, `s10.*`, `s11.*` | `experiments/488_vs_steane/results/` | numerical corroboration |
| `lists.*`, `orbit.*` | recomputed by the script from `certify/results/d{5,7,9}_valid.txt.gz` (SHA-256 checked): nesting, time-reversal closure, placements, data orders, flag-window property, placement classes of V9, the label group of order 32 and the 232 orbits of V9 | computed from the certified lists |
| `code.*`, `block.*` | the supports parsed from `certify/certcheck.cpp` (the certified source, SHA-256 checked) | problem statement |
| `stim.*` | `twoflag_stim/results/*.json` | numerical corroboration |
| `ana.*` | `figures/analysis_summary.json`, `figures/report/report_numbers.json` | computer-assisted |
| `chk.*` | `proof/results/checks_summary.json` (37 scripts, 327 checks) | computer-assisted / corroboration |
| `sweep.*` | `twoflag/results/d{5,7,9}_summary.json` | untrusted generator |
| `base.*` | `docs/baseline_comparison.md` (transcribed in the script, each value checked to be present in the note) | record of one measurement |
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

## Vocabulary of evidence (used consistently, defined at the end of Sec. I)

| Word | Environment | Meaning |
|---|---|---|
| proved | Theorem, Proposition, Lemma | written proof in the Supplemental Material; sketch in Appendix A; a finite computation inside a proof is named |
| computer-certified | Result | decided schedule by schedule by `certify/certcheck.cpp`; trust base stated in the Result |
| computer-assisted | Observation | exhaustive computation outside the checker |
| numerically corroborated | (text, Tables VII and VIII) | agreement with independent computations; nothing is deduced from it |
| conjectured | Conjecture | evidence not exhaustive or not independent |

## Figures

`main.tex` defines the file names once (`\FigPatches` = `fig01_lattice.pdf`, ...,
`\FigOneFlag` = `fig11_oneflag.pdf`) and includes each with `\paperfig`, which prints a
framed note when a file is missing, so the build never breaks. Labels are those of
`figures/FIGURES.md`. The captions were written after looking at the eleven PDFs.
`fig12_timing.pdf` was **removed** (no longer built by `make_all.py`): its two fastest bars are labelled "block
method (prototype)" 110 microseconds and "toll-table method (prototype)" 70 microseconds,
whereas `docs/baseline_comparison.md` and Table VIII call the 70-microsecond program the
prototype of the block method. Seen in passing in `fig03_columns.pdf`, panel (b): the
headings "syndrome s (check)" and "flags f (...)" touch.

## What the article claims that the internal report does not (to carry into the Supplemental Material)

- Sec. VI A: for every schedule of V_d the circuit distance of the memory experiment is
  exactly d for every interleaving that satisfies the crossing condition (lower bound:
  Theorem 3; upper bound: a weight-d logical operator at the data preparations). This is a
  two-line consequence of the theorem; `report/proof/05_multiround.tex` states only the
  bound and the sub-round equality.
- Appendix F: V9 as the union of 232 orbits under four label transpositions and time
  reversal (recomputed by `make_values.py`, which checks closure and exhaustion).
- Sec. VII B: "the boundary type occurs exactly on the octagons along the diagonal side",
  read off the block types of `figures/analysis_summary.json` and Fig. 9(a).

## Open items

To be supplied or decided by the author (all marked in the sources; `\todo{...}` prints in
red in the PDF, `TODO-AUTHOR` is a comment):

1. Affiliation (`\affilTODO`), co-authors, contact e-mail (APS requires one), funding and
   computing acknowledgments, conflict-of-interest statement.
2. AI Use Disclosure (`sections/10_endmatter.tex`): names and versions of the tools of every
   phase; confirmation of how the work was directed. The APS policy also asks that
   AI-generated figures be explained; where to say this is the author's decision
   (`figures/FIGURES.md`, last section). The session that drafted this manuscript identified
   itself as Claude Code (Anthropic), model ID `claude-fable-5-2`; earlier sessions are not
   recorded in the repository.
3. The author's personal reading of the trusted core (problem statement and witness check of
   `certify/certcheck.cpp`, Appendices B and C, the statements of the propositions and
   theorems). Two `\todo` markers ask for this confirmation.
4. Repository: the URL in `\repoURL` is the `origin` remote; the branch and the tag are not
   pushed, there is no LICENSE file, the licence of `baseline/` is not recorded, and there is
   no archive DOI. The Data Availability statement must cite the DOI.
5. Supplemental Material: the article cites it (`\cite{SM}`) for the complete proofs. It has
   to be produced from `report/proof/` (re-titled, self-contained, every reference also in
   `refs.bib`). `report/` was being revised while this draft was written; where the two
   differ, the article follows `certify/results/certificate_summary.json` and
   `RESEARCH_LOG.md` (claims C26, C27, C30 for the block method, the exact weight 8 on V7
   minus V9, and the weights 5 and 6 on V5 minus V7).
6. Novelty (Sec. VIII, last paragraph, with a `\todo`): Du et al., Adv. Quantum Technol. 7,
   2300291 (2024) has not been read; the flag count of the Takada-Fujii octagon gadget is not
   pinned down; the preprint search must be repeated on the submission date; the journal
   status of the six preprint entries of `refs.bib` must be rechecked.
7. The paragraph on the minimum-distance search of the baseline release (Sec. VIII C) concerns
   code written by others and should be shown to its authors before submission.
8. Appendix G and two comment blocks ("PLACEHOLDER") are reserved for d = 11 and structural
   proofs. No `REPORT.md` existed in `research_d11/` or `research_theory/` on 2026-11-30, so
   nothing from them is used. `\showplaceholderfalse` in `main.tex` removes Appendix G.
9. A directory `experiments/memory/` (memory-experiment simulations) appeared in the
   repository while this draft was written; it had no write-up and nothing from it is used.
   If it yields a logical-error-rate study, the abstract's last sentence, the scope paragraph
   of Sec. I and "Distance, not performance" in Sec. IX have to be revised.

Weak spots of `PLAN.md` Section 10 that the text states but does not remove:

- W1: the certified model is one noisy round; repeated rounds are a theorem (Sec. VI A).
- W2: the counts at d = 7, 9 depend on the orientation convention of the local labels; other
  conventions were not computed (Sec. IX).
- W4: no logical error rates, thresholds or decoders; called "the main gap" in Sec. IX.
- W6: the Stim runs on all of V7 are X sector with 1, 2, 3 rounds and Z sector with 1 round;
  Z sector with 2 rounds and the combined circuit are samples (Sec. VI B, Table VII).
- W7: the d = 7 histogram is certified as upper bounds, the d = 9 histogram is a sample
  (Table IV).
- W10: the baseline comparison is a sample with rough timings, taken with prototypes; its
  harness is not in the repository (Table VIII).
- Length: 30 pages against the 18-21 of the plan. PRA has no limit for Regular Articles; the
  natural cuts, if wanted, are Appendix A (to the Supplemental Material), Table VI and
  Sec. VIII C-D.
