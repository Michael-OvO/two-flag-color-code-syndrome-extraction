/-!
# The codes, the circuits and the faults, in the words of the article

This file imports nothing.  It is what a reader has to check.  The theorems about it are in `Theorems.lean`.
-/
set_option autoImplicit false
namespace Spec

/-! ## The code -/

/-- Data qubits are points of the plane. -/
abbrev Qubit := Int × Int

/-- Corner `k = 0,…,7` of an octagon, relative to its centre. -/
def corner : Nat → Int × Int
  | 0 => (5,2) | 1 => (2,5) | 2 => (5,-2) | 3 => (-2,5)
  | 4 => (2,-5) | 5 => (-5,2) | 6 => (-2,-5) | _ => (-5,-2)

/-- Corner `k` of octagon `(a,b)`, whose centre is `(-10a,-10b)`. -/
def vertex (a b : Int) (k : Nat) : Qubit := ((corner k).1 - 10*a, (corner k).2 - 10*b)

/-- The octagons, the squares, and the halves of octagons along the three sides of the triangle. -/
inductive Face
  | octagon (a b : Nat) | square (a b : Nat) | hypotenuse (a b : Nat) | top (a : Nat) | right (b : Nat)
  deriving DecidableEq

/-- The faces of the 4.8.8 code of distance `2L+3`. -/
def Face.On (L : Nat) : Face → Prop
  | octagon a b => a+b < L
  | square a b => a+b ≤ L
  | hypotenuse a b => a+b = L
  | top a => a ≤ L ∧ a % 2 = 1
  | right b => b ≤ L ∧ b % 2 = 0

/-- The qubits of a face.  Every face carries an X-type and a Z-type check on these qubits. -/
def Face.qubits : Face → List Qubit
  | octagon a b => [0,1,2,3,4,5,6,7].map (vertex a b)
  | square a b => [(5-10*a,2-10*b),(2-10*a,5-10*b),(8-10*a,5-10*b),(5-10*a,8-10*b)]
  | hypotenuse a b => [0,1,2,3].map (vertex a b)
  | top a => [2,4,6,7].map (vertex a (-1))
  | right b => [3,5,6,7].map (vertex (-1) b)

/-! ## The gadgets -/

/-- A CNOT of the ancilla of an octagon: with the data qubit at corner `k`, or with flag `i`. -/
inductive Step | d (k : Nat) | f (i : Nat)
  deriving DecidableEq

/-- A schedule: one ancilla and any number of flags.  The ancilla is coupled once to each of the eight corners and
twice to each flag, in any order. -/
structure Schedule where
  flags : Nat
  steps : List Step
  complete : steps.Perm ([0,1,2,3,4,5,6,7].map .d ++ (List.range flags ++ List.range flags).map .f)

def Step.isData : Step → Bool
  | .d _ => true
  | .f _ => false

/-- The first flag that is coupled is flag 0. -/
def Schedule.first (S : Schedule) : Bool := (S.steps.dropWhile Step.isData).head? == some (.f 0)

/-- There is a coupling to a data qubit between the two couplings to flag `i`. -/
def Schedule.opens (S : Schedule) (i : Nat) : Bool :=
  (((S.steps.dropWhile (· != .f i)).drop 1).takeWhile (· != .f i)).any Step.isData

/-- Exchange the names of flags 0 and 1. -/
def Step.exchange : Step → Step
  | .d k => .d k
  | .f i => .f (1-i)

/-- The set of schedules of the article: two flags, each with a data coupling inside, up to the names of the flags. -/
def Schedule.Listed (S : Schedule) : Prop := S.flags = 2 ∧ (S.first && S.opens 0 && S.opens 1) = true

/-- The same CNOTs in the opposite order. -/
def Schedule.reverse (S : Schedule) : Schedule := ⟨S.flags, S.steps.reverse, S.steps.reverse_perm.trans S.complete⟩

/-- The gadget that measures the X-type check (`isX`) or the Z-type check of a face in round `round`. -/
structure Gadget where
  round : Nat
  isX : Bool
  face : Face
  deriving DecidableEq

/-- What the ancilla of a gadget is coupled to. -/
inductive Partner | data (q : Qubit) | flag (i : Nat)
  deriving DecidableEq

/-- The schedule of every octagon gadget and the order of the qubits in every weight-4 gadget. -/
structure Plan where
  octagon : (round : Nat) → (isX : Bool) → (a b : Nat) → Schedule
  order : Gadget → List Qubit
  order_perm : ∀ g, (order g).Perm g.face.qubits

/-- The CNOTs of a gadget, in order.  A weight-4 gadget has one flag and the sequence `D F D D F D`. -/
def Plan.cnots (P : Plan) (g : Gadget) : List Partner :=
  match g.face, P.order g with
  | .octagon a b, _ => (P.octagon g.round g.isX a b).steps.map fun
      | .d k => .data (vertex a b k)
      | .f i => .flag i
  | _, [w,x,y,z] => [.data w, .flag 0, .data x, .data y, .flag 0, .data z]
  | _, _ => []

/-! ## The circuits -/

/-- Every gadget has an ancilla and flags of its own, in every round. -/
inductive Wire | data (q : Qubit) | ancilla (g : Gadget) | flag (g : Gadget) (i : Nat)
  deriving DecidableEq

def Partner.wire (g : Gadget) : Partner → Wire
  | .data q => .data q
  | .flag i => .flag g i

/-- `cnot g p` couples the ancilla of `g` to `p`.  `other w` is a preparation, a measurement or an idle step of `w`. -/
inductive Op | cnot (g : Gadget) (p : Partner) | other (w : Wire)

/-- The partner in an operation of gadget `g`. -/
def Op.of (g : Gadget) : Op → Option Partner
  | .cnot h p => if h = g then some p else none
  | .other _ => none

def Gadget.On (L R : Nat) (g : Gadget) : Prop := g.round < R ∧ g.face.On L

/-- The circuit `c` measures both checks of every face once in each of `R` rounds, as planned.  Its operations may be
interleaved in any way, and there may be any number of preparations, measurements and idle steps. -/
structure Measures (c : List Op) (P : Plan) (L R : Nat) : Prop where
  planned : ∀ g, g.On L R → c.filterMap (Op.of g) = P.cnots g
  no_other : ∀ g p, .cnot g p ∈ c → g.On L R
  on_code : ∀ q, .other (.data q) ∈ c → ∃ f : Face, f.On L ∧ q ∈ f.qubits

/-! ## The faults -/

/-- A Pauli error up to sign, `X^x Z^z`. -/
structure Pauli where
  x : Bool
  z : Bool
  deriving DecidableEq

def Pauli.mul (p q : Pauli) : Pauli := ⟨p.x ^^ q.x, p.z ^^ q.z⟩
def Pauli.one : Pauli := ⟨false, false⟩

/-- The error on every wire. -/
abbrev Frame := Wire → Pauli

/-- A CNOT copies X from the control to the target and Z from the target to the control. -/
def copy (control target : Wire) (f : Frame) : Frame := fun w =>
  if w = control then ⟨(f control).x, (f control).z ^^ (f target).z⟩
  else if w = target then ⟨(f target).x ^^ (f control).x, (f target).z⟩ else f w

def hit (v : Wire) (e : Pauli) (f : Frame) : Frame := fun w => if w = v then e.mul (f w) else f w

/-- A fault is a Pauli error on the qubits of an operation, after it (for a measurement: before it).  For a CNOT it has a
part on the ancilla and one on the partner; otherwise only the first part is used. -/
abbrev Fault := Pauli × Pauli

/-- The ancilla is the control in an X-type gadget and the target in a Z-type gadget. -/
def Op.act (e : Fault) (f : Frame) : Op → Frame
  | .cnot g p => hit (.ancilla g) e.1 (hit (p.wire g) e.2
      (if g.isX then copy (.ancilla g) (p.wire g) f else copy (p.wire g) (.ancilla g) f))
  | .other w => hit w e.1 f

/-- The error after the circuit, for a list with one entry for each operation. -/
def run : List Op → List Fault → Frame → Frame
  | o :: c, e :: es, f => run c es (o.act e f)
  | _, _, f => f

/-- The error at the end of a circuit that starts without error. -/
def final (c : List Op) (F : List Fault) : Frame := run c F fun _ => .one

/-- The number of faults. -/
def cost (F : List Fault) : Nat := F.countP fun e => e ≠ (.one, .one)

/-! ## What is observed

An ancilla or a flag is not used after its measurement, so its error at the end determines whether the outcome is
flipped.  In an X-type gadget the ancilla is measured in the X basis and the flags in the Z basis. -/

/-- The part of a Pauli error that flips an outcome in the Z basis (`x = true`) or in the X basis. -/
def Pauli.part (p : Pauli) (x : Bool) : Bool := if x then p.x else p.z

def outcome (f : Frame) (g : Gadget) : Bool := (f (.ancilla g)).part (!g.isX)
def raised (f : Frame) (g : Gadget) (i : Nat) : Bool := (f (.flag g i)).part g.isX

def odd (n : Nat) : Bool := n % 2 == 1

/-- The parity of the X errors (`x = true`) or Z errors on a list of qubits. -/
def parity (f : Frame) (x : Bool) (qs : List Qubit) : Bool := odd (qs.countP fun q => (f (.data q)).part x)

/-- X errors (`x = true`) or Z errors on an odd number of data qubits. -/
def OddWeight (f : Frame) (x : Bool) : Prop :=
  ∃ e : List Qubit, e.Nodup ∧ (∀ q, q ∈ e ↔ (f (.data q)).part x = true) ∧ odd e.length = true

/-- One noisy round on an ideal code state, then an ideal readout: no flag is raised, no check is violated, and there is a
logical error. -/
def RoundError (L : Nat) (c : List Op) (F : List Fault) : Prop :=
  F.length = c.length ∧
  (∀ g i, g.On L 1 → raised (final c F) g i = false) ∧
  (∀ (a : Face) x, a.On L → parity (final c F) x a.qubits = false) ∧
  ∃ x, OddWeight (final c F) x

/-- A memory experiment with `R` rounds in the Z basis (`x = true`, sensitive to X errors) or in the X basis: the error `f` flips no
detector.  The detectors are all flags, the differences between the outcomes of a check in consecutive rounds, for the checks
that detect these errors also the outcomes of the first round, and the comparison of the last round with the readout of
the data qubits. -/
def Undetected (L R : Nat) (x : Bool) (f : Frame) : Prop :=
  (∀ g i, g.On L R → raised f g i = false) ∧
  (∀ (a : Face) t r, a.On L → r+1 < R → outcome f ⟨r+1, t, a⟩ = outcome f ⟨r, t, a⟩) ∧
  (∀ a : Face, a.On L → outcome f ⟨0, !x, a⟩ = false) ∧
  (∀ a : Face, a.On L → outcome f ⟨R-1, !x, a⟩ = parity f x a.qubits)

/-- The faults `F` flip no detector of the memory experiment, but they flip the logical result. -/
def MemoryError (L R : Nat) (x : Bool) (c : List Op) (F : List Fault) : Prop :=
  F.length = c.length ∧ Undetected L R x (final c F) ∧ OddWeight (final c F) x

/-- The memory experiment starts with a preparation of every data qubit. -/
def Prepares (L : Nat) (c : List Op) : Prop :=
  ∃ (qs : List Qubit) (rest : List Op), c = qs.map (fun q => .other (.data q)) ++ rest ∧ qs.Nodup ∧
    ∀ a : Face, a.On L → ∀ q ∈ a.qubits, q ∈ qs

/-- The least number of faults that cause an error of the given kind is `d`. -/
def Distance (Error : List Fault → Prop) (d : Nat) : Prop :=
  (∃ F, Error F ∧ cost F = d) ∧ ∀ F, Error F → d ≤ cost F

/-- The schedule `S` preserves the distance `2L+3`: every circuit of one round in which all octagon gadgets use `S`
has this distance. -/
def Schedule.Valid (S : Schedule) (L : Nat) : Prop :=
  ∀ (c : List Op) (P : Plan), (∀ x a b, P.octagon 0 x a b = S) → Measures c P L 1 → Distance (RoundError L c) (2*L+3)

/-! ## The order of the gadgets in repeated rounds -/

/-- The operation is the CNOT of gadget `g` with the data qubit `q`. -/
def Op.couples (g : Gadget) (q : Qubit) : Op → Bool
  | .cnot k p => decide (k = g ∧ p = .data q)
  | .other _ => false

/-- In `c`, gadget `h` acts on `q` before gadget `g` does. -/
def before (c : List Op) (h g : Gadget) (q : Qubit) : Bool := (c.takeWhile fun o => !o.couples g q).any (·.couples h q)

/-- For every pair of an X-type gadget `g` and a Z-type gadget `h`, the number of shared qubits on which `h` acts first is even. -/
def Crossing (c : List Op) (L R : Nat) : Prop := ∀ g h : Gadget, g.On L R → h.On L R → g.isX = true → h.isX = false →
  odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c h g q) = false

/-- An error at the beginning that does not change the prepared states: X on an ancilla in the state `|+⟩`, Z on one in the state `|0⟩`,
the corresponding errors on the flags, and Z on the data qubits in the Z-basis experiment (X in the X basis).  A detector has a fixed
value without faults if and only if no such error flips it, because these errors generate the stabilizer of the prepared
states and every ancilla and flag is measured once, after its last gate. -/
def Trivial (x : Bool) (f : Frame) : Prop :=
  (∀ q, (f (.data q)).part x = false) ∧ (∀ g, (f (.ancilla g)).part (!g.isX) = false) ∧
    ∀ g i, (f (.flag g i)).part g.isX = false

/-- The error `f` at the beginning, carried through the circuit without faults. -/
def carried (c : List Op) (f : Frame) : Frame := run c (c.map fun _ => (.one, .one)) f

/-- In round `r` the gadgets of type `x` run in a part of the circuit of their own: during it no other gadget has a CNOT, and
every gadget of the other type runs either before or after it. -/
def Separate (c : List Op) (x : Bool) (r : Nat) : Prop := ∃ u v w : List Op, c = u ++ v ++ w ∧
  (∀ g p, .cnot g p ∈ v → g.round = r ∧ g.isX = x) ∧ (∀ g p, .cnot g p ∈ u ++ w → ¬ (g.round = r ∧ g.isX = x)) ∧
  ∀ g : Gadget, g.isX = !x → (∀ p, .cnot g p ∉ u) ∨ ∀ p, .cnot g p ∉ w

/-! ## Critical patterns -/

/-- A logical operator: an error of odd weight that violates no check. -/
def Logical (L : Nat) (e : List Qubit) : Prop :=
  e.Nodup ∧ odd e.length = true ∧ (∀ q ∈ e, ∃ a : Face, a.On L ∧ q ∈ a.qubits) ∧
    ∀ a : Face, a.On L → odd (a.qubits.countP fun q => q ∈ e) = false

/-- `Y` is a critical pattern of octagon `(a,b)`: a logical operator of weight `2L+3` meets the octagon in the four
qubits `Y`. -/
def Critical (L a b : Nat) (Y : List Qubit) : Prop :=
  Y.Nodup ∧ Y.length = 4 ∧ ∃ e, Logical L e ∧ e.length = 2*L+3 ∧
    ∀ q, q ∈ Y ↔ q ∈ e ∧ q ∈ (Face.octagon a b).qubits

/-- The faults `F` in one round raise no flag and leave X errors (`x = true`) or Z errors exactly on `Y`. -/
def Leaves (L : Nat) (c : List Op) (F : List Fault) (x : Bool) (Y : List Qubit) : Prop :=
  F.length = c.length ∧ (∀ g i, g.On L 1 → raised (final c F) g i = false) ∧
    ∀ q, (final c F (.data q)).part x = true ↔ q ∈ Y

/-! ## Columns

Proposition 2 of the article describes one round by columns.  The other theorems do not use these definitions. -/

/-- A data qubit of the code. -/
def OnCode (L : Nat) (q : Qubit) : Prop := ∃ a : Face, a.On L ∧ q ∈ a.qubits

/-- The effect of a fault on the errors of one type: an error on a data qubit, an error on the ancilla of gadget `g`, which the CNOTs
`ps` after it copy to their partners, or a flipped flag. -/
inductive Column | data (q : Qubit) | ancilla (g : Gadget) (ps : List Partner) | flag (g : Gadget) (i : Nat)

/-- Whether the column flips a wire. -/
def Column.hits : Column → Wire → Bool
  | .data q, w => decide (w = .data q)
  | .ancilla g ps, w => odd (ps.countP fun p => decide (p.wire g = w))
  | .flag g i, w => decide (w = .flag g i)

/-- The columns for errors of type `x` in `R` rounds with the plan `P`.  They come from the gadgets of type `x`. -/
def Column.Valid (P : Plan) (L R : Nat) (x : Bool) : Column → Prop
  | .data q => OnCode L q
  | .ancilla g ps => g.On L R ∧ g.isX = x ∧ ps <:+ P.cnots g
  | .flag g i => g.On L R ∧ g.isX = x ∧ .flag i ∈ P.cnots g

/-- A bad set of columns of one round: no flag is raised, and the sum of the data errors is a logical operator. -/
def Bad (P : Plan) (L : Nat) (x : Bool) (C : List Column) : Prop :=
  (∀ k ∈ C, k.Valid P L 1 x) ∧ (∀ g i, odd (C.countP (·.hits (.flag g i))) = false) ∧
    ∃ y, Logical L y ∧ ∀ q, q ∈ y ↔ odd (C.countP (·.hits (.data q))) = true

/-! ## The faults of one gadget

Theorems 1, 2(a) and 3 of the article speak about one type of error and one gadget at a time.  The other theorems do not use
these definitions. -/

/-- A fault of the gadget of an octagon: an error on the ancilla, which the CNOTs `st` after it copy to their partners, or a
flipped flag. -/
inductive Loc | ancilla (st : List Step) | flag (i : Nat)

/-- The fault can occur in a gadget with schedule `S`. -/
def Loc.On (S : Schedule) : Loc → Prop
  | .ancilla st => st <:+ S.steps
  | .flag i => i < S.flags

/-- Whether the fault flips the partner of `t`. -/
def Loc.hits : Loc → Step → Bool
  | .ancilla st, t => odd (st.count t)
  | .flag i, t => decide (t = .f i)

/-- The faults `A` occur in a gadget with schedule `S` and raise no flag. -/
def Quiet (S : Schedule) (A : List Loc) : Prop := (∀ k ∈ A, k.On S) ∧ ∀ i, odd (A.countP (·.hits (.f i))) = false

/-- The data qubits on which the faults `A` in the gadget of octagon `(a,b)` leave an error. -/
def left (a b : Nat) (A : List Loc) : List Qubit :=
  ([0,1,2,3,4,5,6,7].filter fun k => odd (A.countP (·.hits (.d k)))).map (vertex a b)

/-- Single errors on the qubits `l`, which may contain a qubit several times, add up to the error `y`. -/
def Adds (l y : List Qubit) : Prop := ∀ q, q ∈ y ↔ odd (l.count q) = true

/-- The octagons of the code. -/
def octagons (L : Nat) : List (Nat × Nat) := (List.range L).flatMap fun a => (List.range (L-a)).map fun b => (a, b)

/-- Eq. (1) of the article: `P = 12DDD1DDDD2D`, `π = (0,6,7,2,3,1,4,5)`. -/
def article : Schedule := ⟨2, [.f 0,.f 1,.d 0,.d 6,.d 7,.f 0,.d 2,.d 3,.d 1,.d 4,.f 1,.d 5], by decide⟩

end Spec
