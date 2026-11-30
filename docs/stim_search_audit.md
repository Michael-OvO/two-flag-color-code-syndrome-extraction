# Audit: what rests on Stim, and what does not

**Position (owner, 2026-11-29).** The C++ checker `certify/certcheck.cpp` is
the trusted side of this project. Stim is corroboration only. No certified
claim may rest on Stim, and none does.

This note records the audit behind that statement: where Stim is used, which
of its functions is a heuristic, what was used for every reported distance,
and what evidence the Stim-based results still provide. The package itself is
documented in `twoflag_stim/README.md`.

## 1. Where Stim is used

| use | what Stim does | where |
|---|---|---|
| building circuits | holds the physical circuits (gates, noise channels, detectors, observables) | `twoflag_stim/circuits.py`, `proof/checks/stimlib.py` |
| circuit → detector error model | computes the DEM of a circuit, with `decompose_errors=False`, so that every Pauli component of every noise channel is one hyperedge mechanism | `twoflag_stim/distance.py` (`dem_of`, `dem_mechanisms`); `proof/checks/stimlib.py` (`dem_keys`) |
| minimum-weight logical error of the DEM, `twoflag_stim` | **not Stim**: the repository's own exact search | `twoflag_stim/dem_mindist.cpp`, called through `exact_distance` |
| minimum-weight logical error of the DEM, proof checks | **not Stim**: a second exact search of the repository, written separately (meet in the middle over the symptom keys; its exactness argument is in its docstring) | `min_weight` in `proof/checks/stimlib.py`, used by `stim_columns.py`, `reduction.py`, `reduction_d9.py` and `multiround_stim.py`; tested in `proof/tests/test_meet_in_the_middle.py` |
| a second opinion on that search | Stim's `search_for_undetectable_logical_errors`, with every truncation disabled | `twoflag_stim/distance.py` (`stim_search`), used only by `solver_check.py` and by tests |

`certify/` does not use Stim at all: `certcheck.cpp` is one C++ file with no
dependency, and `run_certification.py` imports neither `stim` nor `twoflag`.

## 2. Stim's search is a heuristic

Stim's documentation of `Circuit.search_for_undetectable_logical_errors`
(version 1.16.0, the version pinned in `pyproject.toml`) says so in capital
letters: "THIS IS A HEURISTIC METHOD." It goes on to say that the function
gives no guarantee to find errors of a particular size, that what it finds
depends on its truncation arguments (`dont_explore_*`), and that its
behaviour may change between versions. A truncated search can miss the
shortest logical error, and then its result is only an upper bound on the
distance.

Consequence: a distance obtained from this function is not a proof of
anything, whatever its arguments.

## 3. What the pipeline used for reported distances

Every circuit-level distance reported by this project comes from one of the
project's own two exact searches, never from Stim's search:

- `twoflag_stim/campaign.py` computes distances with `exact_distance`
  (`dem_mindist.cpp`) only; `stim_search` is not imported there.
- The Stim-based proof checks (`proof/checks/stim_columns.py`,
  `reduction.py`, `reduction_d9.py`, `multiround_stim.py`) compute DEM
  distances with `min_weight` of `proof/checks/stimlib.py`. It shares no code
  with `dem_mindist.cpp` or with the column-side search `mitm_min_bad` of
  `proof/checks/lib/bruteforce.py`; `proof/tests/test_meet_in_the_middle.py`
  compares it with plain enumeration and runs every test of `mitm_min_bad`
  on it as well.
- `stim_search` and the MILP reference `milp_distance` occur in
  `twoflag_stim/solver_check.py` and in `tests/twoflag_stim/` only.

The literature sweep of Iteration 3b (`RESEARCH_LOG.md`) had already flagged
the heuristic nature of Stim's search, and the package was built with its own
exact search from the start (Iteration 3c).

The rest of this section is about `dem_mindist.cpp`, which carries what an
exact method needs:

- **A correctness proof** in the header of the file and, in short form, in
  `twoflag_stim/README.md` ("Why the computed distance is exact"): an
  iterative-deepening search over mechanism sets with one invariant, proved
  case by case for each way a search node can fail.
- **Exact table keys.** Both tables compare the full detector words; the hash
  only selects a probe position, so a collision can cost time but cannot
  change an answer. (An earlier version keyed its tables by a 64-bit hash
  alone. It was replaced before the first commit; `twoflag_stim/README.md`
  records the 2,280-case comparison between the two.)
- **A brute-force regression test**,
  `tests/twoflag_stim/test_dem_mindist_brute_force.py`: the production build
  and a stress build (leaf-table depth 1, 4096 hash values) against
  enumeration of all subsets on 340 small random hypergraph DEMs, with
  designed cases for the refutation table, repeated detectors and malformed
  input.
- **Re-verification of every witness**, in C++ and again in Python.

Findings of the audit in `dem_mindist.cpp` and its harness, all fixed in the
refactor (commits `25ef30f`, `1fdc866`):

| finding | effect | fix |
|---|---|---|
| A truncated input was read through indeterminate variables; a negative mechanism count aborted | wrong behaviour on malformed input only; no stored result is affected, since the inputs are generated by `distance.py` | `read_dem` stops at the first failed read and rejects negative sizes; exit status 2 with the reason |
| Replacing `^=` by `\|=` in `read_dem` passed every test | a detector listed twice in one mechanism would not have cancelled; Stim does not emit such mechanisms, so no result is affected | new instance family and designed cases with repeated detectors |
| `error(0)` instructions were counted as mechanisms | none on these circuits (Stim never emits one from a circuit) | `dem_mechanisms` skips them, as Stim's own searches do, with a test |
| The README claimed provenance that the repository could not show (a hash-only solver and legacy comparison inputs that were never committed) | documentation only | `twoflag_stim/README.md` now says what can and cannot be repeated from the repository |

## 4. Stim's search, tested with truncation disabled

`stim_search` calls Stim's function with both size limits above the number
of detectors and with the degree-increase cut off, so that nothing is
truncated. Stim's documentation describes its internal optimisations as
correct when not truncating, but gives no formal guarantee for that case
either, so this was tested.

- **Against brute force (audit, scratch space).** Random hypergraph DEMs were
  realised as circuits (one qubit per detector and observable, one correlated
  error per mechanism) and Stim's search, called exactly as `stim_search`
  calls it, was compared with enumeration of all subsets up to weight 10. On
  2,768 cases from four seeds (694 + 690 + 691 + 693) there was no
  disagreement: in 2,421 cases both gave the same minimum weight (1 to 10),
  in 329 neither found a logical within the cap, and in 18 the capped brute
  force found none and Stim found one above the cap. The audit script and
  its logs were in scratch space and are not in the repository.
- **Against `dem_mindist` on real circuits (in the repository).**
  `twoflag_stim/results/solver_validation.json`: 400 D5 schedules (300
  random, 100 valid) in each of the experiments A, AX and B2, 0 mismatches,
  distances 2 to 5. `tests/twoflag_stim/test_stim_solver.py` repeats a small
  version of this on every test run.

The conclusion is limited: untruncated, Stim's search agreed with an exact
method on everything tried. That is evidence from an independent
implementation. It is used as one solver comparison and nothing more.

## 5. What each kind of claim rests on

| claim (`RESEARCH_LOG.md`) | rests on | role of Stim |
|---|---|---|
| C11: the counts 794,880 / 17,664 / 14,592 | the certificate: `certcheck.cpp`, both methods on every valid schedule, a verified bad set for every other schedule | none |
| C19, C27: minimum bad-set weight exactly 8 on the 3,072 schedules valid at d = 7 but not at d = 9 | the certificate's gap stage (both methods of certcheck, both required) and the verified 8-fault witnesses | corroboration: exact circuit distance 8 on all 3,072, in four experiments |
| C30: minimum weights 5 and 6 at d = 7 on the 777,216 schedules valid at d = 5 but not at d = 7 | the certificate's difference stage (both methods, both required) and the verified witnesses of the D7 stream | none |
| C26: the block method is exact | the proof in `report/proof/06_computation.tex` and in section 8 of `certcheck.cpp` | none |
| C2: the column model is a sound model of the circuit for one round | the proof (`report/proof`, sections 01 and 05) | corroboration: circuit distances equal the model's value on every schedule tested |
| C3: R noisy rounds | the proof (Theorem T6, under the crossing condition) | corroboration, same kind |
| C12: schedules exist that preserve d = 9 | the certificate | corroboration: distance 9 on each of the 14,592 |

Before 2026-11-30 the value 8 in C19 rested on the generator's dynamic
programme and on the Stim-based exact distances; the certificate gave only
"at most 8". The gap stage of certcheck 2.0 closed that, and the planned D9
minimum-witness run is no longer needed for it.

## 6. What the Stim-based results are still worth

The campaigns of `twoflag_stim` remain the only check in the repository that
starts from a *physical circuit* with gates, resets, measurements and noise
channels, and not from the column model. They compare, schedule by schedule,
the exact minimum weight of an undetectable logical error of that circuit
with the value the model predicts, and they have found no mismatch
(`twoflag_stim/README.md`, "Results"). This is strong evidence that the
model in the proof describes the circuits it is meant to describe.

It is evidence, not proof, for three reasons that the audit could not remove:

1. The DEM is computed by Stim. A result is only as good as Stim's
   circuit-to-DEM conversion for version 1.16.0.
2. The circuits are built by this repository's own code; they are one
   concrete compilation (layering, noise placement) of the gadgets.
3. Finite samples: the campaigns cover all 17,664 D7-valid schedules at
   d = 7 and d = 9, and samples elsewhere.

None of the three touches a certified claim.
