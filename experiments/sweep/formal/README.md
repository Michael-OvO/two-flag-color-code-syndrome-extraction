# A kernel-checked one-round theorem for every odd distance

Start with [CircuitDistance.lean](CircuitDistance.lean). For the project's
triangular 4.8.8 patches, write $d=2L+3$ for $L\ge 0$. The same
weight-eight schedule is used on every full octagon. The following
statements are theorems in `TwoFlag.Chain.Clifford`.

| Declaration | Content |
|---|---|
| `explicit_circuit` | Layout `12DDD1DDDD2D` and data order `06723145` attain distance $d$ for every $L$, including the seven-qubit patch. |
| `circuit_budget` | For every integer budget, a silent nontrivial residual exists within budget exactly when it exists in the local price model. |
| `circuit_test` | For $L\ge1$, [21 fixed tests](../MINIMAL.md) decide distance preservation. |
| `circuit_stability`, `strict_inclusions` | $V_5\supsetneq V_7\supsetneq V_9=V_{11}=\cdots$. |
| `all_circuits` | The test at nine is equivalent to preserving distance for every odd size, every allowed four-body listing, every interleaving and either choice about input faults. |
| `all_circuit_count` | A duplicate-free list of exactly 14,592 schedules contains every admissible all-distance schedule and only those schedules. |
| `all_circuit_classes` | Identifying a schedule with its time reverse, with flag labels canonicalized again, leaves 7,296 classes. |

These are separate claims about a mathematical model. The archived
[finite certificates](../../../certify/README.md) retain their original
scope. No result here certifies a physical noise threshold, a particular
decoder, a hardware implementation or a repeated-round detector model.

## What to check in the statement

* [Gadget.lean](Gadget.lean) requires every octagon data target exactly
  once and each of its two private flags twice. [Minimal.lean](Minimal.lean)
  defines `admissible`. The first flag is called 1 and each flag interval
  contains at least one data gate. [Examples.lean](Examples.lean) lists all
  twelve events for the three example schedules.
* [Sharp.lean](Sharp.lean) specifies the physical points, the checks and
  the order of the octagon corners. [Decision.lean](Decision.lean) permits
  any permutation of each four-body support. [Active.lean](Active.lean)
  uses $D_0,F,D_1,D_2,F,D_3$ in that order. A project listing may differ
  from the default `listed` on a square. The universal quantifier covers
  each such listing. The Z gadget has the same event order as its X dual.
* [PauliModel.lean](PauliModel.lean) represents a Pauli by its two binary
  components. `step` applies symplectic CNOT propagation then a pair of
  arbitrary Paulis. The pair costs one if either Pauli is nonidentity.
  The model includes ancillary preparations, the private flag and
  syndrome measurements, and optional input Pauli errors. A Y at one
  input costs one. No noisy syndrome readout is used as a detector.
* [Circuit.lean](Circuit.lean) assigns each check its own ancilla and
  flags. A shared data point has one physical wire. [ReplayRows.lean](ReplayRows.lean)
  allows any event order preserving the ordered partner and error list
  of each ancilla. [CircuitDistance.lean](CircuitDistance.lean) tests
  private flags and the entire final data frame after replay.
  [Output.lean](Output.lean) requires a perfect final syndrome in
  both sectors and an error outside the CSS stabilizer group.
  [CSSParity.lean](CSSParity.lean) and [CSSPair.lean](CSSPair.lean)
  prove the equivalence with odd weight in at least one closed sector.
* This starts at the binary Pauli rule of [the project model](../../../report/proof/01_model.tex).
  The interpretation of this rule as Clifford conjugation, initialization
  and measurement on a quantum state is the physical input. Lean does
  not verify a state-vector simulator or compile an external Stim file.

## How the proofs connect

**Circuit to local cost.** [PauliInterleave.lean](PauliInterleave.lean)
shows that shuffling distinct ancillas preserves the data and flag
frames. [QuietRows.lean](QuietRows.lean) checks that inserting rows with
clean ancillas and identity post-gate errors leaves those outputs intact.
[WireGeometry.lean](WireGeometry.lean), [WireFlags.lean](WireFlags.lean),
[WireData.lean](WireData.lean) and [WireParity.lean](WireParity.lean)
connect the gate list to the physical supports and their XOR. The key
equivalence is `replay_iff`, including both directions at the same weight.

[PauliRound.lean](PauliRound.lean) proves that projection to the active
and passive bits never increases the charge. A single CNOT can affect
both sectors. Conversely [PauliCover.lean](PauliCover.lean) and
[PauliPassive.lean](PauliPassive.lean) realize the needed data faults at
distinct actual CNOTs of opposite-basis four-body checks. This works
even with no input faults. [Round.lean](Round.lean), [Gates.lean](Gates.lean)
and [Columns.lean](Columns.lean) relate arbitrary budgets to
[Bridge.lean](Bridge.lean)'s physical cost. The weight-four reduction
uses [Four.lean](Four.lean) and [Absorb.lean](Absorb.lean).

**Physical cost to chains.** The [six-page argument](../chain.pdf)
explains the simultaneous bound for arbitrary choices of masks on
all full octagons. [AllDistances.lean](AllDistances.lean) proves
`regroup_physical` and discharges the `expands` premise of the intermediate
theorem `from_regrouping`. The common price function needs $K(0)=0$,
proved for every gadget by `kappa_zero`. [Pairs.lean](Pairs.lean) gives
the lower bound for arbitrary pairings. [Sharp.lean](Sharp.lean) and
[Bridge.lean](Bridge.lean) construct matching witnesses.
[Three.lean](Three.lean) handles $L=0$.

**Decision to count.** [Placements.lean](Placements.lean) constructs
954 admissible placements with data labels in time order.
[Bijection.lean](Bijection.lean) proves unique decomposition, and
[Orders.lean](Orders.lean) proves a bijection from $0,\ldots,40319$
to the eight-point orders by factorial digits. [Enumeration.lean](Enumeration.lean)
proves absence of omissions and duplicates among the 38,465,280 inputs.
[Transpose.lean](Transpose.lean) simulates the 21 ancilla trails as
columns of one integer. [WordOrder.lean](WordOrder.lean) and
[Lane.lean](Lane.lean) evaluate a Boolean decision at each bit of a
40,320-bit word. [Screen.lean](Screen.lean) proves equality to the
scalar predicate, including early rejection. [Population.lean](Population.lean)
proves the low-bit population count. [Census.lean](Census.lean)
recomputes eight disjoint slices using `decide +kernel` to bound peak
memory. The literal subtotals are checked conclusions. No external
counts, CSVs or native evaluation appear as hypotheses. [Orbits.lean](Orbits.lean)
pairs opposite time directions by the half containing slot zero.

## Why the path bound works

In [Chain.lean](Chain.lean) slot $j$ means physical slot $j$ XOR row
parity. A face stores its mask in this order. The spin of a full face
either leaves the mask alone or complements it. Let $v$ be that result.
The northeast and southwest square bits are $m,n$, with a missing
southwest square assigned one. Put $D(m,x)=x\oplus(1-m)$. The eight
normalized bits are

$$
 u=(D(m,v_0),D(m,v_1),v_2,v_3,v_4,v_5,D(n,v_6),D(n,v_7)).
$$

The available shapes are the complements of four-subsets of
$\{0,1,2,4,6\}$, and off the last row also of $\{0,1,2,4,7\}$,
together with their opposite signs. The score is $2|Y\cap v|-|v|$.
`Pays` checks those scores in both directions. Thus complementing the
mask is harmless. The signed residual of a block is

$$
 R=K+\sum_{j\text{ even}}u_j-\sum_{j\text{ odd}}u_j.
$$

The signed sum is minus the score for $Y=\{m,3,5,6+n\}$, so $R\ge0$.
If $m=0$, $u_0=1$ and $R<2$, replacing slot zero by 2 or 4 forces
$u_2=u_4=0$. When $n=1$ the same reasoning gives $u_6=0$.
This is the lemma `signal`.

At a site with endpoint bits $a,b$, the actual flip is $[a=b]$.
On a chain this costs $a+b-1+2(1-a)(1-b)$. Off a chain it costs at
least $1-a-b$. For a path with $r$ full blocks there are $2r+3$
on-chain edges. Summing the on-chain contributions, subtracting the
off-chain bits for this path and adding $2r+3$ leaves the quantity
`Path.energy`. It consists of the leg payment, all block residuals and
the nonnegative edge penalties. The identities `trace_eq` and `regroup`
check the accounting, including the empty path of full blocks.

The four-bit state at entry to a face stores its $m$, the next face's
$m$ (called $m'$), and the preceding normalized outputs $p,q$ at slots
4 and 6. Define the amount still due to be two exactly when

$$
m=0,\quad p=0,\quad (m'=1\ \Rightarrow\ q=0)
$$

and zero otherwise. `entry` proves the leg payment plus this amount is
at least two. `transfer` proves that the current payment plus the next
amount due covers the current amount due. `exit_bound` proves that the
hypotenuse pays the last outstanding amount. This gives two per path
by ordinary list induction. The off-chain edge count exceeds the on-chain
edge count by one. The total is at least $1+2(L+1)=2L+3$.

## Matching physical coordinates to paths

[Spin.lean](Spin.lean) reconstructs the spin representation directly from
the physical check parities. [ClosedDot.lean](ClosedDot.lean) closes the
remaining parity equation. The independent [rank](Rank.lean) and
[span](Span.lean) arguments are supplementary. The main proof uses
direct reconstruction.

[Geometry.lean](Geometry.lean) gives the shift and disjointness identities.
[Inventory.lean](Inventory.lean) and [Ports.lean](Ports.lean) enumerate
the physical endpoints. [Moves.lean](Moves.lean) computes the XOR at each
site with both incident masks present. [BuildPaths.lean](BuildPaths.lean),
[Wiring.lean](Wiring.lean), [Join.lean](Join.lean) and
[Partition.lean](Partition.lean) place these endpoints into the chains
and the remaining pairs, including the shortest path and the virtual
faces. The [slot table](CHAIN_SLOTS.md) and
[reconstruction notes](reconstruct.md) give additional derivations.

## Reproduce

Use Lean 4.24.0 with its standard library. Run from the repository root.

~~~sh
python3 -B experiments/sweep/formal/verify.py --replay --frames --lists
PYTHONPATH=. python3 -BOO experiments/sweep/formal/chain_slots.py --project 0 1 2 3 4 50 100 250
python3 -BOO experiments/sweep/formal/reconstruct.py 201
~~~

Set `LEAN` to the executable path if needed. The first command builds
in an empty directory, treats warnings as errors and audits the named
declarations with `#print axioms`. Only `propext`, `Classical.choice` and
`Quot.sound` are allowed. [The recorded run](verified.txt) lists the source
digests, axiom reports and cross-checks. Omitting all three switches still
checks all theorems and all three census counts. To check that the record
matches the current proof sources without installing Lean, run
`python3 -B experiments/sweep/validate_results.py`.

* `--replay` starts a [second kernel check](tools/Recheck.lean) with only
  `Init` and `Std` loaded. It reads the freshly compiled project modules as
  data and submits their declarations to `Lean.Environment.replay`.
  It rejects new axioms and uses of `sorryAx`. The recorded run checks
  5,232 declarations, including 3,755 theorem proofs. These include generated
  equations. Where two modules generate the same theorem name, the checker
  requires identical statements and checks each proof under a distinct name.
  The only excluded entries are 44 compiler-generated `_unsafe_rec`
  helpers for execution. The logical recursive definitions are replayed.
* `--frames` compares 6,013 individual Pauli faults and 720 mixed cases
  with an independent full CNOT simulator at distances three, five and
  seven. It compares data, flags and the projected weight.
* `--lists` exports the Lean decisions from [ListCheck.lean](ListCheck.lean).
  A [separate Python checker](list_fixtures.py) verifies every accepted
  and rejected order against the three certified lists, a total of
  115,395,840 decisions. The independent comparison uses a fast
  implementation proved equal to the counting formula.
