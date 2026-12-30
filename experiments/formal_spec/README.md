# Formal check of the all-distance theorem

`Spec.lean` (125 lines, no imports) defines the codes, the two-flag gadgets and the faults in the words of the
article. It is the only file that has to be read to know what is proved. The model is one noisy round and one type of
data error, followed by a noiseless measurement of the checks; distance `d` is written `2L+3`.

| Theorem | File | Statement |
|---|---|---|
| `every_distance` | `Certified.lean` | a schedule has distance 2L+3 for every L if and only if it has distance 9 at L = 3 |
| `same_from_nine` | `Certified.lean` | for L >= 3 it has distance 2L+3 if and only if it has distance 9 at L = 3 |
| `article_every_distance` | `Certified.lean` | the schedule of Eq. (1) has distance 2L+3 for every L |
| `seven_separates` | `Separate.lean` | some schedule has distance 7 but fails at every d >= 9 |
| `total`, `count` | `Count.lean` | 38,465,280 schedules, of which exactly 14,592 have distance 2L+3 for every L |

The proofs use the modules in `../sweep/formal`. They need Lean 4.24.0 and no library.

```
.venv/bin/python experiments/formal_spec/check.py --count --lean PATH/TO/lean-4.24.0/bin/lean
```

compiles the 68 modules from source, lists the axioms (the three standard ones), compares the gadget with Stim and the
schedules with the certified list, changes `Spec.lean` in ten ways, one at a time (the proofs must stop compiling),
and passes every compiled declaration to the Lean kernel again. `recorded_run.txt` is the output of the run of
2026-12-30. Not covered: the reduction from all Pauli faults to one type of error, the completeness of the 954
placements, different schedules on different octagons, the counts at d = 5 and 7, repeated rounds, and the necessity of two flags.
