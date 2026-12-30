# Streaming a counterexample at any odd distance

[`twoflag.linear_witness`](../../twoflag/linear_witness.py) uses the chain bound and the nine shapes in the appendix to
`chain.tex`. It accepts a canonical placement and a permutation of 0 through 7.
The generator uses only the Python 3.10+ standard library. From the repository root run

```sh
python3 -m twoflag.linear_witness 7 1D2DDD1DDD2D 20673415
python3 -m twoflag.linear_witness 9 1D2DDD1DDD2D 20673415
python3 -m twoflag.linear_witness 1000001 1D2DDD1DDD2D 20673415 --summary
```

The first two commands give

```text
1D2DDD1DDD2D 20673415 V
1D2DDD1DDD2D 20673415 W g4.2 g4.5 g4.9 q34 q43 q15 q16 q17
```

The third command reports a witness of weight 1,000,000 without printing a
million tokens. A `V` result relies on the all-distance argument. A `W` line
can be checked directly by propagating the named faults. By default its
weight is optimal among witnesses using at most one octagon gadget. The
`--compact` option returns the first failed test. More than one octagon
can yield an even shorter witness.

The qubit IDs follow `twoflag.family.build`. The gadget rows at distances
5, 7, 9 and 11 are the historical IDs in `twoflag.codes`. For larger distances
we use the zero-based insertion order of `twoflag.family.build(d).faces`.
The existing `certcheck` handles the four historical distances and requires
a complete stream to certify coverage.

## Why no global search is needed

For a shared schedule one checks the strongest occurring profile of each row
parity. The representatives are (0,0) and, starting at distance 7, (0,1).
Every required toll is at most 4. A violation can therefore use at most three
location faults. Location zero adds the whole block, preserving the toll
by complement symmetry and leaving all flags unchanged. Dropping that fault
strictly improves the cost. Removing switches at the two ends and pairs
at distance one or two preserves or improves the best positive deficit.
The resulting search uses at most 40 spaced sets. Each residual flag
bit incurs one measurement fault. The [parity reduction](MINIMAL.md)
then retains 21 tests if only a verdict and some violation are needed.
For example at distance 35, placement 0 and order `01234567`, the compact
witness costs 34, the best one-block witness costs 33, and the global
minimum is 19.

For any violating local pattern E, select a shape Y maximizing the profile.
Generate the logical from the appendix with its anchor changed to Y XOR E.
The emitted data faults are exactly the remaining error needed to complete
the gadget pattern to the logical. Their count is d minus the required toll.
The generator accounts for later translations at the time each vertex is
emitted. The number of working words is constant. The decision uses constant
time in d, and the output uses linear time in machine-word operations. Each
word holds O(log d) bits. Writing all decimal labels may take O(d log d)
bytes.

## Independent replay

For d above 11 the following test also needs only the standard library.
For smaller distances include the project on PYTHONPATH to resolve the
historical row order.

```python
from twoflag.linear_witness import find_witness
from twoflag.sparse_check import verify

p, pi = "1D2DDD1DDD2D", "20673415"
w = find_witness(100001, p, pi, block=(24138, 25137))
assert w is not None
peak = verify(w, p, pi)
print(w.weight, peak)  # 100000 7
```

With `block=(a,b)`, the function tests that octagon alone. Omit it to test a
shared schedule. The sparse replay recovers square positions from qubit IDs
by integer square root, propagates each CNOT suffix, toggles its incident
physical checks and tests the final flags, syndrome, parity, distinctness
and weight. It checks distinctness using the known output order of the
generator. It is specific to this witness family.

Only a bounded number of checks are odd at once. The initial anchor and
seed have bounded size. After each complete growth pair the translated
support has just the three openings from the appendix in the infinite
tiling. A partially emitted pair can add at most three incident checks.
Physical checks are a subset of those incidences. This explains why the
replay of the generated order also runs with constant working words.

Run the full cross-check from the project root.

```sh
python -m pytest tests/twoflag/test_linear_witness.py -v
```

The tests compare all 1,024 shape-table entries with the closed forms, all
954 placements with one seeded permutation each against 4,096 local
location sets, and selected witness labels with `twoflag.columns.build_columns`.
They test every block and shape through distance 31, sample distances 51 and
101, reject mutated witnesses, and fully replay three distance-100001 witnesses.
