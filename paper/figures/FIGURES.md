# Figures of the paper

Generated 2026-11-30. Twelve vector PDFs (eleven of `paper/PLAN.md` Section 5 and the optional
timing figure), each made by one script in `paper/figures/src/`. No figure is drawn by hand and
no number in a figure is typed: every script reads tracked result files of the repository or
computes with the repository's packages, asserts the facts its figure shows, and records every
number shown in `paper/figures/data/<name>.numbers.json`.

```
.venv/bin/python paper/figures/src/make_all.py            # all figures, about 15 s (1-2 min with a cold TeX cache)
.venv/bin/python paper/figures/src/make_all.py --only fig04_counts fig10_windows
.venv/bin/python paper/figures/src/make_all.py --list
.venv/bin/python paper/figures/src/fig06_toll.py           # one figure
```

Requirements: the project `.venv` (matplotlib 3.11, numpy, the `twoflag` package; nothing was
installed for the figures) and `pdflatex` (text of the figures through `text.usetex`; TikZ for
F7). Single thread; no compiled extension is called.

## Common style (`src/pubstyle.py`)

- Widths: one column 3.375 in, two columns 7.0 in (REVTeX 4.2 `aps,pra,reprint`). The PDFs have
  exactly these widths (`make_all.py` checks the MediaBox), so they are included at natural size:
  `\includegraphics{...}` or `width=\columnwidth` / `\textwidth` gives a scale of 1.
- Fonts: Computer Modern set by LaTeX, as in the manuscript; 8 pt labels, 7 pt annotations,
  6 pt smallest (qubit indices, bar counts), 9 pt panel labels `(a)`, `(b)`, ... . No titles
  inside figures.
- Colour: Okabe-Ito palette (blue `#0072B2`, vermillion `#D55E00`, bluish green `#009E73`,
  orange). Everything that colour distinguishes is also distinguished by lightness, hatching,
  marker shape or line style. Checked by rendering F1 and F2 in greyscale.
- Output: vector PDF, Type 1 fonts embedded, no Type 3 fonts, no raster images; 44-102 kB each.
- Checked in context: all twelve figures were included at natural size in a REVTeX
  `aps,pra,reprint` test document (not kept) and the pages inspected; every figure was also
  rendered to PNG at 200-300 dpi and inspected for overlaps, clipped labels and unreadable text.

## Files

| | File | Width | Script | Label (article or supplement) |
|---|---|---|---|---|
| F1 | `fig01_lattice.pdf` | 7.0 in | `src/fig01_lattice.py`, `src/lattice.py` | `fig:patches` |
| F2 | `fig02_gadget.pdf` | 7.0 in | `src/fig02_gadget.py`, `src/gadgetdraw.py` | `fig:gadget` |
| F3 | `fig03_columns.pdf` | 3.375 in | `src/fig03_columns.py` | `fig:columns` |
| F4 | `fig04_counts.pdf` | 3.375 in | `src/fig04_counts.py`, `src/certdata.py` | `fig:counts` |
| F5 | `fig05_minweight.pdf` | 7.0 in | `src/fig05_minweight.py` | `fig:hist` |
| F6 | `fig06_toll.pdf` | 3.375 in | `src/fig06_toll.py` | `fig:toll` |
| F7 | `fig07_architecture.pdf` | 7.0 in | `src/fig07_architecture.py` (writes `src/tex/fig07_architecture.tex`), `src/texbuild.py` | `fig:arch` |
| F8 | `fig08_stim.pdf` | 3.375 in | `src/fig08_stim.py` | `fig:stim` |
| F9 | `fig09_types.pdf` | 7.0 in | `src/fig09_types.py` | `fig:types` |
| F10 | `fig10_windows.pdf` | 3.375 in | `src/fig10_windows.py` | `fig:windows` |
| F11 | `fig11_oneflag.pdf` | 3.375 in | `src/fig11_oneflag.py` | `fig:oneflag` |
| F12 | `fig12_timing.pdf` (removed) | 3.375 in | `src/fig12_timing.py`, `src/collect_scratch_data.py` | not used; PDF deleted and no longer built by `make_all.py` (the timings are in Table `tab:baseline` of the supplement) |
| F15 | `fig15_search.pdf` | 7.0 in | `src/fig15_search.py` (writes `src/tex/fig15_search.tex`), `src/texbuild.py` | `fig:search` |
| F16 | `fig16_critical.pdf` | 7.0 in | `src/fig16_critical.py` | `fig:critical` |
| F17 | `fig17_chains.pdf` | 3.375 in | `src/fig17_chains.py` | `fig:chains` (article and supplement) |

Other files: `data/*.numbers.json` (numbers shown, per figure), `data/baseline_comparison.json`
(durable copy of scratch numbers, F12), `.gitignore` (re-includes `data/*.json`, which the
repository ignores by default; ignores `build/`).

Words used below for the kind of evidence, as in `paper/PLAN.md` Section 0: **[C]**
computer-certified, **[P]** proved, **[A]** computer-assisted, **[N]** numerically
corroborated, **[S]** supported / conjectured.

---

## F1 `fig01_lattice.pdf`: the patches

**Data.** Check supports `twoflag/codes.py`; coordinates from
`twoflag/analysis/geometry.py` (`patch_layout`: embedding of the supports into the regular
4.8.8 tiling, octagons on the integer lattice, squares on the half-integer points). The three
qubits that lie in a single check (the corners of the triangle) can sit at either end of their
half octagon; `src/lattice.py` takes the choice with the smallest convex hull, which makes the
hypotenuse an exactly straight line. Scale: 0.639 in per tiling unit.

**Draft caption.** The triangular 4.8.8 color codes of distance (a) 5, (b) 7 and (c) 9, drawn
in the regular square-octagon tiling. Circles are the data qubits with their indices. Every
face carries an X-type and a Z-type check on its qubits: squares (red), octagons, and halves of
octagons on the boundary (green, light, and blue, dark); faces that share a qubit have different
colours. The octagons, outlined in black and numbered b = 0, 1, ..., are the weight-8 checks,
measured with two flag qubits; every other face is a weight-4 check, measured with one. The
coloured lines mark the three boundaries (top: blue, right: green, hypotenuse: red). The legend shows
shapes without colour, because the colour of a face does not decide how it is measured. (d) The
local labels 0, ..., 7 of the qubits of an octagon, to which the data order of a schedule refers;
they are placed in the same way in every octagon of the three codes.

**Self-check run** (`lattice.verify`, executed by the script before drawing; the figure is not
drawn if a check fails):
- every polygon drawn has exactly the qubits of one check of `twoflag.codes`, every check is
  drawn once, every qubit appears, at distinct points, and no two qubits are closer than a tiling
  edge: n = 17 / 31 / 49 qubits, 8 / 15 / 24 checks, 1 / 3 / 6 octagons, 3 / 6 / 10 squares,
  4 / 6 / 8 half octagons;
- every polygon is geometrically a regular octagon of the tiling, a square of the tiling, or four
  consecutive vertices of an octagon of the tiling (edge lengths and circumradius tested to 2e-4);
- the colouring (squares red; octagons and half octagons by the parity of their lattice site) is
  a proper 3-colouring in the strong sense: two checks that share a qubit never have the same
  colour, and no qubit sees a colour twice;
- the boundary is one simple cycle that the three corner qubits (1, 12, 16 / 1, 24, 30 /
  1, 40, 48) cut into three sides; the faces along each side have exactly two colours and the
  three sides get three different colours; the hypotenuse deviates from a straight line by 0.0
  (the two legs are staircases of amplitude 0.29 tiling units, which is what the tiling gives);
- local label i of every one of the 10 octagons sits at the same direction from the octagon
  centre: 22.5, 67.5, 337.5, 112.5, 292.5, 157.5, 247.5, 202.5 degrees for i = 0, ..., 7, in the
  cyclic order `OCTAGON_CYCLE` = (0, 1, 3, 5, 7, 6, 4, 2).

**Note.** The legs of the triangle are not straight in the regular tiling (octagon edges and
chords of half octagons alternate at two different heights). A stylised drawing with straight
legs would not be an embedding into the tiling; the figure keeps the true geometry.

## F2 `fig02_gadget.pdf`: the gadgets

**Data.** Schedule pi = (0, 6, 7, 2, 3, 1, 4, 5), placement `12DDD1DDDD2D` (placement id 34; the
first line of `certify/results/d9_valid.txt.gz`). Events from
`twoflag.schedule.Schedule.events` and `W4_EVENTS`; flag windows from
`twoflag.placements.flag_gaps`; octagon orientation from F1.

**Draft caption.** (a) Two-flag circuit for the X-type check of an octagon: a syndrome ancilla
prepared in |+> and measured in the X basis, two flag qubits prepared in |0> and measured in the
Z basis, eight CNOTs onto the data qubits and two onto each flag, all controlled on the ancilla.
The schedule shown, placement P = `12DDD1DDDD2D` and data order pi = (0, 6, 7, 2, 3, 1, 4, 5),
preserves the distance at d = 5, 7 and 9 (computer-certified). The rows below the circuit give
the position k of each CNOT, the placement word and the data order; the shaded bands are the
flag windows. The Z-type circuit is its Hadamard dual. (b) The fixed single-flag circuit
`DFDDFD` of a weight-4 check. (c) The order in which the data CNOTs visit the qubits of the
octagon (labels as in Fig. 1(d), starting at the filled node), and the flag windows as pairs of
gaps (a, b): flag 1 from gap 0 to gap 3, flag 2 from gap 0 to gap 7.

**Self-check run.** The schedule is found in all three certified lists
(`d5_valid.txt.gz`, `d7_valid.txt.gz`, `d9_valid.txt.gz`); the drawn event sequence spells the
placement word and its data events spell pi (asserted); flag gaps (0, 3) and (0, 7).

## F3 `fig03_columns.pdf`: the column model

**Data.** The schedule of F2 on the octagon (check row 7) of the d = 5 code. Location columns
from `twoflag.columns`; toll from `twoflag.tables`; completing data faults from
`twoflag.analysis.common.min_weight_data_error`.

**Draft caption.** The column model, for the schedule of Fig. 2 on the octagon of the d = 5
code. (a) An X fault on the syndrome ancilla just before the CNOT at position k = 7 is copied onto
every later target: the data qubits with local labels 3, 1, 4, 5 and flag 2, whose window
contains the fault; flag 1 is not flipped. (b) A bad set of five faults: this ancilla fault
(`g7.7` in the code, printed as "ancilla"), a flipped measurement of flag 2 (`f7.1`, printed as "flag 2"), and X errors on the data qubits 1, 9 and 14.
Each row shows the logical parity bit l, the eight syndrome bits and the nine flag bits (one per
weight-4 check, two for the octagon) of one fault; the sum has only the parity bit set. No bad
set of this schedule has fewer than five faults at d = 5 (computer-certified).

**Self-check run.** The data error of the drawn fault equals the location column of
`gadget_location_columns` (asserted); the fault plus one flag flip is a cheapest realisation of
that data error (toll 2 = 1 + 1, asserted against the toll table); the five packed keys of
`twoflag.columns.build_columns` XOR to the key with only the parity bit (asserted); the set has
exactly d = 5 faults; the schedule is in the certified d = 5 list.

## F4 `fig04_counts.pdf`: counts and nesting

**Data.** `certify/results/certificate_summary.json` (counts, space, `gap_exact_weight`) and
the certified lists (distinct data orders, placements with a valid schedule, set differences).

**Draft caption.** (a) Number of schedules that preserve the distance at d = 5, 7 and 9
(computer-certified; out of 38,465,280), of distinct data orders among them (out of 8! =
40,320) and of placements that carry at least one of them (out of 954). (b) The three sets are
nested, V_9 in V_7 in V_5. Each of the 3,072 schedules of V_7 \ V_9 has minimum bad weight
exactly 8 at d = 9 (computer-certified).

**Self-check run.** List lengths 794,880 / 17,664 / 14,592 equal the certified counts; the
summary has `certified: true`, coverage 38,465,280 lines with 0 missing, 0 duplicated, 0
malformed, and both methods equal to the count at each d (asserted in `certdata.summary`);
V_9 subset of V_7 subset of V_5 as sets of lines (asserted); |V_7 \ V_9| = 3,072 =
`gap_exact_weight.n` = lower bounds confirmed by both methods (asserted); |V_5 \ V_7| = 777,216;
distinct orders 21,600 / 1,744 / 1,376; placements 212 / 128 / 128.
Status: the counts and the gap are [C]; the inclusion V_7 in V_5 is [P], V_9 in V_7 is [A] and
holds between the certified lists.

## F5 `fig05_minweight.pdf`: minimum bad weight over the space

**Data.** d = 5, 7: `certify/results/d{5,7}_minimum_witnesses.json`
(`min_weight_histogram_invalid`) plus the certified valid counts; d = 9:
`figures/analysis_summary.json` (`min_weight_histograms`, uniform sample of 100,000).

**Draft caption.** Fraction of the schedules by minimum bad weight w*, with the number of
schedules above each bar; the dark bar is the valid schedules (w* = d). (a) d = 5 and (b) d = 7:
all 38,465,280 schedules. For the invalid schedules the bar gives the weight of a verified bad
set (a computer-certified upper bound on w*); that no smaller bad set exists is
computer-assisted at d = 5 and rests on the reduction theorem at d = 7. (c) d = 9: a uniform
random sample of 100,000 schedules evaluated exactly (computer-assisted), with binomial standard
errors; the horizontal line on the last bar is the certified fraction of valid schedules,
14,592 / 38,465,280.

**Self-check run.** The d = 5 and d = 7 histograms add up to the space and their invalid parts
to the certified numbers of invalid schedules; the d = 5 histogram
{2: 1,670,400, 3: 13,962,240, 4: 22,037,760, 5: 794,880} is recomputed by
`twoflag.analysis.structure.block_minimum` and agrees; the d = 9 sample adds up to 100,000; the
d = 7 sample of the same file agrees with the full d = 7 histogram (z-scores -0.74, -1.14,
-0.59, 2.5, 0.31); the sampled valid fraction at d = 9 (40 of 100,000) agrees with the
certified one (z = 0.34).
**Caveat (PLAN W7).** The three panels have different status; the caption must keep the
sentence on status. A full d = 9 minimum-weight histogram does not exist.

## F6 `fig06_toll.pdf`: toll against requirement

**Data.** Toll tables `twoflag.tables` (via `schedule_toll_table`), danger
`twoflag.analysis.common.danger_profile(9, b)`, type names
`twoflag.analysis.structure.block_types`. Top row: the schedule of F2. Bottom row: placement
`1D2DDD1DDD2D`, pi = (2, 0, 6, 7, 3, 4, 1, 5), the first schedule of the certified d = 7 list
that is not in the d = 9 list.

**Draft caption.** The single-octagon conditions on the six octagons of the d = 9 code. Each
cell gives the number of patterns E (127 nonzero patterns modulo the octagon) with danger
m_9^b(E) (horizontal: the number of further data faults that complete E to a logical operator)
and toll kappa_S(E) (vertical); octagons with identical danger tables are shown together. A
pattern in the hatched region, kappa + m < 9, is a bad set of fewer than nine faults. (a) The
valid schedule of Fig. 2: no pattern lies in the hatched region. (b) A schedule of V_7 \ V_9: on
the octagons b = 1, 2 one pattern has toll 3 and danger 5, a bad set of eight faults.

**Self-check run.** Both schedules have the membership stated (certified lists); every panel
counts 127 patterns; m is invariant under complement (asserted); minimum of kappa + m - 9 is 0
on every octagon for the top row and -1 (exactly one pattern, on b = 1, 2) for the bottom row
(asserted), in agreement with the certified w* = 8 on V_7 \ V_9; tight patterns 15 / 14 / 14
(top) and 17 / 14 / 16 (bottom).
Status: the tables are [A] (computed by the `twoflag` package, not by the checker); validity of
the two schedules is [C]. That a schedule is valid iff every octagon passes is [A] on the whole
space (RESEARCH_LOG C21).

## F7 `fig07_architecture.pdf`: verification architecture

**Data.** TikZ source generated by the script with numbers from
`certify/results/certificate_summary.json` (counts, space, gap, `certcheck 2.1`) and the Stim
campaign summaries `twoflag_stim/results/d7valid_at7__A+AX+B2+B3.json`,
`d7valid_at9__A+AX+B2.json`, `d7valid_at9__B3.json`. Structure after `certify/README.md` and
`report/sections/05_verification.tex`, updated for certcheck 2.x (two methods).

**Draft caption.** Verification architecture. An untrusted generator decides every schedule and
writes one line per schedule, either a claim of validity (V) or an explicit bad set (W). The
checker, an independent program that rebuilds the problem statement in its own code, verifies
every bad set by adding up the effects of its faults, proves every claim of validity by two
exact methods (the block method and a plain meet-in-the-middle search) that must agree, and
checks that every schedule occurs exactly once; the certified statements rest on the checker
alone. Exact circuit distances from Stim circuits agree on every schedule tested; they are
independent corroboration, and no claim rests on them. Solid arrows: data; dashed arrow:
comparison.

**Self-check run.** The summary says the generator is untrusted and the gap is certified by
both methods (asserted); every Stim experiment (A, AX, B2, B3 at d = 7 and d = 9) has 17,664
matches and 0 mismatches and the expected histogram at d = 9 is {8: 3,072, 9: 14,592}
(asserted); compiled width 6.994 in.

## F8 `fig08_stim.pdf`: circuit-level corroboration

**Data.** Per-schedule tables and summaries of the Stim campaign (files as in F7, `.csv.gz` and
`.json`), checked row by row against the certified lists.

**Draft caption.** Circuit-level corroboration on all 17,664 schedules of V_7. (a) Exact
circuit distance against the certified one-round value w*, at d = 7 and at d = 9; each cell
gives the number of schedules, the same in each of the four experiments (A and AX: one noisy
round in the X and in the Z sector; B2, B3: two and three noisy rounds in the X sector). No
schedule lies off the diagonal; hatched cells cannot occur. (b) CPU time of the exact search
per schedule. No claim of this paper rests on these computations.

**Self-check run.** The schedules of each table are exactly the certified V_7 (asserted as
sets); the predicted value in each row equals the certificate (7 at d = 7; at d = 9, 9 on V_9
and 8 on V_7 \ V_9; asserted row by row); the circuit distance equals the predicted value in
all 8 x 17,664 (schedule, experiment) pairs (asserted): 4 x 17,664, 4 x 3,072, 4 x 14,592 on
the diagonal, 0 elsewhere.
**Wording (PLAN W6).** "Both sectors and 1-3 rounds" is accurate only as stated in the caption:
multi-round runs are X sector; Z-sector multi-round runs exist on samples only and are not in
this figure.

## F9 `fig09_types.pdf`: two types of octagon

**Data.** Profiles computed by `twoflag.analysis.structure` (`type_profiles`, `block_types`)
from the check supports; label orbits from `figures/analysis_summary.json`
(`structure.aut_boundary`, `structure.aut_interior`).

**Draft caption.** The two kinds of octagon. (a) Types of the octagons of the d = 5, 7 and 9
codes; for the octagons marked rho the profile applies after a relabelling rho_b of the local
labels. (b) Reduced danger mu_bd(E) of the boundary type, which depends on E only through the
numbers of its elements among the labels {0, 1, 2, 4, 6} and {3, 5, 7}. (c) Reduced danger
mu_in(E) of the interior type, which depends on the numbers of elements among {0, 1, 2, 4},
{3, 5} and {6, 7}. (d) Number of patterns for each value of mu. For these three codes
m_d^b(E) = (d - 5) + mu(rho_b^{-1} E) (computer-assisted), so that the toll an octagon requires
for E is 5 - mu(E) at each of these distances. That the same two profiles occur at larger
distances is conjectured, not established.

**Self-check run.** Every one of the 10 octagons matches one of the two profiles under a
relabelling found by exhaustive search (`block_types` raises otherwise): d = 5 boundary;
d = 7 one interior (b = 0), two boundary (b = 1, 2, relabelled); d = 9 three interior (b = 1, 2
relabelled), three boundary; each profile is a function of the orbit counts used as axes
(asserted for all 256 patterns); the histograms {1: 10, 2: 52, 3: 116, 4: 76, 5: 2} (boundary)
and {1: 18, 2: 80, 3: 108, 4: 48, 5: 2} (interior) equal `structure.danger_histograms` of the
summary file shifted by d - 5 for every octagon (asserted).
The figure marks relabelled octagons with a superscript rho, the symbol of the equation of
the octagon types in `paper/supplement/11_data.tex`.

## F10 `fig10_windows.pdf`: flag windows

**Data.** Certified lists (placements that carry a valid schedule), `twoflag.placements` (all
954 placements).

**Draft caption.** Flag windows of the placements that carry at least one valid schedule,
(a) at d = 5 (212 placements) and (b) at d = 7 and 9 (the same 128 placements). Entry (a, b)
counts the flags whose two CNOTs lie in the gaps a < b (gap g follows g data CNOTs; two windows
per placement). Solid frame: windows that start in gap 0 or 1; dashed frame: windows that end in
gap 7 or 8. Every such placement has a window of each kind (computer-assisted, from the
certified lists); 335 of the 954 placements have this property.

**Self-check run.** Matrices recomputed from the certified lists equal `window_matrix` of
`figures/report/report_numbers.json` (asserted); the valid placements at d = 7 and d = 9 are
the same set and a subset of those at d = 5 (asserted); every valid placement has a window with
a <= 1 and one with b >= 7 (asserted); 335 of 954 placements have the property; each matrix
sums to twice the number of placements.

## F11 `fig11_oneflag.pdf`: one flag against two

**Data.** Single flag: `twoflag.analysis.literature.pato_no_go(5)`, recomputed by the script
(36 windows x 8! = 1,451,520 gadgets); two flags: the d = 5 histogram of F5.

**Draft caption.** One flag against two on the octagon, at d = 5: distribution of the minimum
bad weight w* over all single-flag gadgets with a nonempty flag window and all data orders
(1,451,520 schedules), where it never reaches 5, next to the distribution over the two-flag
schedule space (38,465,280 schedules). The single-flag result reproduces, for d = 5, the no-go
theorem of Pato, Tansuwannont and Brown (their Appendix B); it is a regression check and not
part of the certificate.

**Self-check run.** Recomputed histogram {2: 115,200, 3: 688,320, 4: 648,000} equals
`pato_single_flag_no_go.5.min_weight_hist` of `figures/analysis_summary.json`, sums to
36 x 40,320, maximum 4 (asserted).
**Caveat (PLAN W9).** This is the 36-window enumeration; the other enumeration of
RESEARCH_LOG C15 (45 placements plus the flag-free gadget) is not shown.

## F12 `fig12_timing.pdf` (optional): time per schedule

**Status (revision 2026-11-30).** Not used by the article and no longer built by `make_all.py`;
the PDF was deleted. Its bar labels also disagree with `docs/baseline_comparison.md` about which
prototype is which (paper/README.md). The script is kept for reference.

**Data.** `data/baseline_comparison.json`, copied by `src/collect_scratch_data.py` from the
scratch report of the baseline comparison (`compare_baseline/REPORT.md` and `out/*`, dated
2026-11-29); the JSON file records the source file and SHA-256 of every source and the caveats.
The same measurements are described in `docs/baseline_comparison.md` (Section 5), whose tool
names the figure uses.

**Draft caption.** Wall time per schedule, on one thread, of six exact checkers on schedules
that are valid at d = 7 (no early exit; lists of 1,000 schedules, 80 for the slowest tool):
the search routine of the code released with Ref. [parent paper] applied to the two-flag
effective parity-check matrix, two search routines of our earlier checker, the plain search of
an earlier version of the checker (certcheck 1.1), and two prototypes of the block method. The values were measured once on a loaded shared machine and are indicative
(uncertainty of a few tens of percent); none of the three fastest programs is the certified
checker certcheck 2.0.

**Self-check run.** The values equal those of the scratch report, Section 5 (1.14 s, 23 ms,
13 ms, 1.4 ms, 0.11 ms, 70 microseconds); the ratios to the fastest tool are about 16,000, 330,
190, 21 and 1.6.
**Caveats (PLAN W10), which decide whether the figure can be used.** Timings are rough, the
tools timed are not `certcheck 2.0` (in-process times of certcheck 2.0, 0.06 ms for the block
method and 0.82 ms for the plain search at d = 7 according to `docs/baseline_comparison.md`
Section 6, exclude process start-up and are therefore not in the figure), the comparison concerns
code written by others, and d = 9 was not measured. Use the figure only if the comparison stays in the main text, and after the
re-measurement asked for in W10; quote ratios with one significant figure. It is not referenced
by `paper/main.tex` at present.

---

## Reserved: d = 11 and structural proofs

`research_d11/REPORT.md` and `research_theory/REPORT.md` did not exist on 2026-11-30 (both
scratch directories contain work files only), so no figure uses any result from them. If a
d = 11 result is later marked there as proved or exactly computed:

- F4 would get a fourth point and a fourth set, labelled preliminary unless it has been through
  `certify/`; `fig04_counts.py` takes its distances from `certdata.DISTANCES` and its numbers
  from the certificate summary, so it changes only when the certificate does;
- F1 and F9(a) need the d = 11 supports in `twoflag/codes.py`; `lattice.patch(d)` and
  `lattice.verify` then apply unchanged (`DISTANCES` in `fig01_lattice.py`);
- the conjecture sentence of the F9 caption changes only if the two-type statement is proved.

## Notes for the author

- Physical Review A asks that AI-generated figures are stated and explained in the caption
  (`paper/VENUE.md` Section 4). All twelve figures were generated by scripts written with AI
  assistance; where and how to say this (each caption or the AI Use Disclosure) is the author's
  decision.
- The plan (`paper/PLAN.md` Section 3) names `paper/scripts/` for the figure generators; they
  are in `paper/figures/src/` instead, the directory assigned to the figures.
- Qubit indices in F1 and bar counts in F5, F9, F11 are 6 pt, the smallest size used.

## Memory experiment (Sec. VI D)

`fig13_memory.pdf` and `fig14_memory_d7.pdf` are byte copies of
`experiments/memory/logical_error_rates.pdf` and `logical_error_rates_d7.pdf`, produced by
`experiments/memory/analyze.py` (and `analyze.py --d 7`); they are not made by `make_all.py`.
After a rerun of the memory experiment, copy them again.

## F15 `fig15_search.pdf`: the generator (supplement since 2026-12-30)

**Data.** `twoflag/results/d9_summary.json` (schedules, different toll tables, additions of the
recursion divided by the number of valid tables), `paper/scripts/search_numbers.json` (patterns left
after pruning, over all valid schedules at d = 9), `certify/results/certificate_summary.json`.
The upper row holds for valid schedules at d = 9; the lower row for the whole set.

## F16 `fig16_critical.pdf`: critical patterns

**Data.** Completion weights from `twoflag` (d = 5, 7, 9), toll tables of two schedules: Eq. (1) of the
article and the first schedule of the certified d = 7 list that is not in the d = 9 list (the same as in F6).
A critical pattern is a set of four qubits with completion weight d - 4 on some octagon.

**Shown.** (a) A logical operator of weight 9 at d = 9 that meets octagon b = 1 in {0, 1, 5, 6}. (b) The 14
critical patterns, by the distance at which they first occur (5, 7, 2). (c) The other 21 divisions of the
eight qubits into two sets of four. Under each pattern: least number of faults that leave it or its
complement with no raised flag, for the two schedules.

**Self-check run.** 5 / 12 / 14 critical patterns at d = 5 / 7 / 9; the schedule of Eq. (1) has at least four
at every critical pattern; the other one has 3 at exactly one, {0, 1, 5, 6}.

## F17 `fig17_chains.pdf`: the chains of the sufficiency proof

**Data.** Check supports of the d = 11 code (`twoflag/codes.py`), embedded by `src/lattice.py`.

**Shown.** The chains of Theorem T10 (supplement): each starts at one of the (d - 1)/2 = 5 weight-4 checks along the two
short sides that are not squares, and ends at a check on the diagonal side. Filled qubits are shared by consecutive
checks of a chain.

**Self-check run.** Five disjoint chains; consecutive checks share two qubits; first and last checks have weight 4, all
others weight 8.
