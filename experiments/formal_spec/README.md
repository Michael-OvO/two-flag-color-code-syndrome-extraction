# The theorems of the article in Lean 4

[`Spec.lean`](Spec.lean) defines the 4.8.8 codes, the gadgets, circuits with any interleaving, Pauli faults at every
operation, and what is observed after one round and in a memory experiment. It imports nothing.
[`Theorems.lean`](Theorems.lean) states the results of the article in these terms. To know what is proved, it is enough to
read these two files. The proofs are in [`proofs/`](proofs) and in [`../sweep/formal`](../sweep/formal/README.md). They need
Lean 4.24.0 and no library, and they use only the three standard axioms of Lean. Distance `d` is written `2L+3`.

| Article | In `Theorems.lean` |
|---|---|
| Size of the set of schedules | `number_of_schedules` |
| Proposition 1, completeness | `completeness`, `names_of_flags` |
| Proposition 2, columns, any interleaving, reversed order | `columns`, `columns_valid`, `any_interleaving`, `time_reversal` |
| Theorem 1, reduction | `reduction` |
| Theorem 2, critical patterns | `one_octagon`, `complement`, `boundary_and_interior`, `orientation`, `number_of_patterns` |
| Theorem 3, critical patterns decide validity | `patterns_decide`, `patterns_in_circuit`, `different_schedules` |
| Corollary 1, all distances | `all_distances`, `number_for_all_distances`, `example_schedule`, `seven_is_not_enough` |
| Counts at d = 5, 7, 9 | `numbers_of_valid` |
| Theorem 4, two flags are necessary | `necessity` |
| Condition (6) on the gate order | `crossing_condition`, `logical_result` |
| Theorem 5, repeated rounds | `rounds_at_least`, `rounds_separate`, `rounds_exactly` |
| Schedules that change between rounds | `changing_schedules`, `changing_schedules_five` |
| The definitions fit the code | `code_distance`, `even_errors`, `circuits_exist` |

Not in Lean: that the definitions describe the experiment (the rule by which CNOTs copy Pauli errors is an input), the distances
of invalid schedules, the certificate in `certify/`, the search programs, the decoders, and the simulations.

```
.venv/bin/python experiments/formal_spec/check.py --lean PATH/TO/lean-4.24.0/bin/lean
```

- compiles all modules from source and lists the axioms of every theorem;
- compares the definitions with other programs: the codes with `twoflag/codes.py`, the effect of every single fault of a
  circuit with two rounds with Stim, and the schedules that pass the test in the proofs with the certified lists for d = 5, 7, and 9;
- puts errors into `Spec.lean`, one at a time; each time some proof must fail;
- feeds every compiled proof to the Lean kernel a second time.

[`recorded_run.txt`](recorded_run.txt) is the output of the last run.
