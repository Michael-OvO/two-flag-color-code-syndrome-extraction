/-!
# The statement, in the words of the article

This file imports nothing.  It is what a reader has to check.  The theorems about it are in `Certified.lean`.

Setting: one CSS sector.  Every octagon and every weight-4 check is measured once by a faulty gadget, then
the checks are evaluated without faults.  In this sector a flipped ancilla flips the target of each later CNOT,
a flipped target stays flipped, and nothing spreads from a data qubit or a flag back to an ancilla.
-/
namespace Spec

/-! ## The code -/

/-- Qubits are points of the plane. -/
abbrev Qubit := Int × Int

/-- Corner `k = 0,…,7` of an octagon, relative to its centre. -/
def corner : Nat → Int × Int
  | 0 => (5,2) | 1 => (2,5) | 2 => (5,-2) | 3 => (-2,5)
  | 4 => (2,-5) | 5 => (-5,2) | 6 => (-2,-5) | _ => (-5,-2)

/-- Corner `k` of octagon `(a,b)`, whose centre is `(-10a,-10b)`. -/
def vertex (a b : Int) (k : Nat) : Qubit := ((corner k).1 - 10*a, (corner k).2 - 10*b)

/-- The checks of the 4.8.8 code of distance `2L+3`, as lists of qubits. -/
inductive Check (L : Int) : List Qubit → Prop
  | octagon (a b : Int) : 0 ≤ a → 0 ≤ b → a+b < L → Check L ([0,1,2,3,4,5,6,7].map (vertex a b))
  | square (a b : Int) : 0 ≤ a → 0 ≤ b → a+b ≤ L →
      Check L [(5-10*a,2-10*b),(2-10*a,5-10*b),(8-10*a,5-10*b),(5-10*a,8-10*b)]
  | hypotenuse (a b : Int) : 0 ≤ a → 0 ≤ b → a+b = L → Check L ([0,1,2,3].map (vertex a b))
  | top (a : Int) : 0 ≤ a → a ≤ L → a % 2 = 1 → Check L ([2,4,6,7].map (vertex a (-1)))
  | right (b : Int) : 0 ≤ b → b ≤ L → b % 2 = 0 → Check L ([3,5,6,7].map (vertex (-1) b))

/-! ## The gadgets -/

/-- The target of a CNOT whose control is the ancilla: a data qubit or one of two flags. -/
inductive Target | data (q : Qubit) | flag (f : Bool)
  deriving DecidableEq

/-- A step of the octagon schedule: data corner `k`, or a CNOT to a flag. -/
inductive Step | d (k : Nat) | f (second : Bool)
  deriving DecidableEq

/-- A schedule couples each of the eight corners once and each flag twice, in any order. -/
structure Schedule where
  steps : List Step
  complete : steps.Perm [.d 0,.d 1,.d 2,.d 3,.d 4,.d 5,.d 6,.d 7,.f false,.f false,.f true,.f true]

def Step.target (a b : Int) : Step → Target
  | .d k => .data (vertex a b k)
  | .f x => .flag x

/-- The gadget of a weight-4 check, `D F D D F D`, with one flag. -/
def four : List Qubit → List Target
  | [w,x,y,z] => [.data w, .flag false, .data x, .data y, .flag false, .data z]
  | _ => []

/-! ## The faults -/

/-- What can go wrong in one execution of a gadget. -/
structure Run where
  cnots : List Target
  /-- the ancilla is prepared flipped -/
  prep : Bool
  /-- after each CNOT: is the ancilla flipped, is the target flipped? -/
  gates : List (Bool × Bool)
  flagPrep : Bool → Bool
  flagRead : Bool → Bool

/-- Each preparation, CNOT and flag readout that goes wrong counts as one fault. -/
def Run.cost (r : Run) : Nat :=
  r.prep.toNat + r.gates.countP (fun g => g.1 || g.2) + (r.flagPrep false).toNat + (r.flagPrep true).toNat +
    (r.flagRead false).toNat + (r.flagRead true).toNat

/-- Run the CNOTs in order, with the ancilla flipped or not (`anc`).  Is `t` flipped at the end? -/
def spread : List Target → List (Bool × Bool) → Bool → Target → Bool
  | c :: cs, g :: gs, anc, t => (decide (c = t) && (anc ^^ g.2)) ^^ spread cs gs (anc ^^ g.1) t
  | _, _, _, _ => false

def Run.flipped (r : Run) (t : Target) : Bool := spread r.cnots r.gates r.prep t

/-- No flag is raised. -/
def Run.silent (r : Run) : Prop :=
  r.gates.length = r.cnots.length ∧ ∀ f, (r.flipped (.flag f) ^^ r.flagPrep f ^^ r.flagRead f) = false

/-- A set of faults: flips of data qubits, and faulty runs of octagon gadgets and of weight-4 gadgets. -/
structure Faults where
  data : List Qubit
  octagons : List ((Nat × Nat) × Run)
  fours : List (List Qubit × Run)

def Faults.cost (F : Faults) : Nat :=
  F.data.length + (F.octagons.map fun r => r.2.cost).sum + (F.fours.map fun r => r.2.cost).sum

def odd (n : Nat) : Bool := decide (n % 2 = 1)
def parity (l : List Bool) : Bool := l.foldr xor false

/-- Is qubit `q` flipped at the end of the round? -/
def Faults.error (F : Faults) (q : Qubit) : Bool :=
  odd (F.data.count q) ^^ parity (F.octagons.map fun r => r.2.flipped (.data q)) ^^
    parity (F.fours.map fun r => r.2.flipped (.data q))

/-- The faults belong to the circuit with octagon schedule `S`; `order` orders the qubits of each weight-4 check. -/
structure Faults.Legal (S : Schedule) (order : List Qubit → List Qubit) (L : Nat) (F : Faults) : Prop where
  data_on : ∀ q ∈ F.data, ∃ c, Check L c ∧ q ∈ c
  octagon_once : (F.octagons.map fun r => r.1).Nodup
  octagon_on : ∀ r ∈ F.octagons, r.1.1 + r.1.2 < L ∧ r.2.cnots = S.steps.map (Step.target r.1.1 r.1.2)
  four_once : (F.fours.map fun r => r.1).Nodup
  four_on : ∀ r ∈ F.fours, Check L r.1 ∧ r.1.length = 4 ∧ r.2.cnots = four (order r.1)

/-- An undetected logical error: no flag is raised, the final error violates no check and has odd weight. -/
def Faults.Bad (S : Schedule) (order : List Qubit → List Qubit) (L : Nat) (F : Faults) : Prop :=
  F.Legal S order L ∧ (∀ r ∈ F.octagons, r.2.silent) ∧ (∀ r ∈ F.fours, r.2.silent) ∧
  ∃ e : List Qubit, e.Nodup ∧ (∀ q, q ∈ e ↔ F.error q = true) ∧ e.length % 2 = 1 ∧
    ∀ c, Check L c → (e.filter fun q => decide (q ∈ c)).length % 2 = 0

/-- The least number of faults that make an undetected logical error is `d`. -/
def Distance (S : Schedule) (order : List Qubit → List Qubit) (L d : Nat) : Prop :=
  (∃ F : Faults, F.Bad S order L ∧ F.cost = d) ∧ ∀ F : Faults, F.Bad S order L → d ≤ F.cost

/-- Eq. (1) of the article: `P = 12DDD1DDDD2D`, `π = (0,6,7,2,3,1,4,5)`. -/
def article : Schedule :=
  ⟨[.f false,.f true,.d 0,.d 6,.d 7,.f false,.d 2,.d 3,.d 1,.d 4,.f true,.d 5], by decide⟩

end Spec
