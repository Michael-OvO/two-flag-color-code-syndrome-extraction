import PauliRows
import PauliInterleave

/-! Physical names for the private ancillas, private flags and shared
data wires. A piece is one row with every CNOT and post-gate error. -/
namespace TwoFlag.Chain.Clifford

abbrev Key := Bool × Sharp.Face
inductive Wire where
  | data (p : Sharp.Point)
  | flag (key : Key) (f : Bool)
  | absent
  deriving DecidableEq

abbrev State := Frame Key Wire
abbrev Pulse := Event Key Wire
def basis (a : Key) : Bool := a.1

structure Piece where
  key : Key
  atData : Sharp.Slot → Option Sharp.Point
  es : List Target
  run : Run es

namespace Piece

def pin (p : Piece) : Target → Wire
  | .flag f => .flag p.key f
  | .data i => match p.atData i with
    | some q => .data q
    | none => .absent

def pulses (p : Piece) : List Pulse :=
  List.zipWith (fun e g => ⟨p.key, p.pin e, g⟩) p.es p.run.gates

def legal (p : Piece) : Prop :=
  (∀ i j q, p.atData i = some q → p.atData j = some q → i = j) ∧
  (∀ i, Target.data i ∈ p.es → p.atData i ≠ none)

def prepared (p : Piece) (s : State) : Prop :=
  s.anc p.key = p.run.prep ∧ ∀ f, s.partner (.flag p.key f) = p.run.ready f

def dark (p : Piece) (s : State) : Prop :=
  ∀ f, ((s.partner (.flag p.key f)).get p.key.1 ^^ p.run.readout f) = false

def primary (p : Piece) : Points :=
  Sharp.slots.filterMap fun i =>
    if (p.run.data p.key.1).atSlot i then p.atData i else none

def secondary (p : Piece) : Points :=
  (hits p.key.2 p.atData p.key.1 p.es p.run.gates).map Prod.snd

def changes (p : Piece) (b : Bool) : Points :=
  if p.key.1 = b then p.primary else p.secondary

end Piece

def parityAt (q : Sharp.Point) (ps : Points) := decide (ps.count q % 2 = 1)

def script (ps : List Piece) : List Pulse := ps.flatMap Piece.pulses

def distinct (ps : List Piece) := (ps.map Piece.key).Nodup
def ready (ps : List Piece) (s : State) := ∀ p ∈ ps, Piece.prepared p s
def silent (ps : List Piece) (s : State) := ∀ p ∈ ps, Piece.dark p s

def Wide.piece {S : Gadget} (x : Bool) (t : Wide S) : Piece :=
  ⟨(x,.oct t.a t.b), fun i => some (Sharp.atOct t.a t.b i), S.events, t.run⟩

def Small.piece (order : Layout) (x : Bool) (t : Small) : Piece :=
  ⟨(x,t.face), fun i => (order t.face)[slot4 i]?, six, t.run⟩

namespace Rows
variable {S : Gadget}

def pieces (order : Layout) (x : Bool) (r : Rows S) : List Piece :=
  r.large.map (Wide.piece x) ++ r.small.map (Small.piece order x)

/-- Purely structural conditions with no reference to flag outcomes. -/
def wiring (L : Nat) (order : Layout) (r : Rows S) : Prop :=
  (∀ t ∈ r.large, t.a+t.b < L) ∧ (r.large.map fun t => (t.a,t.b)).Nodup ∧
  (∀ u ∈ r.small, Sharp.actual L 0 u.face ∧
    (order u.face).Perm (Sharp.checkPoints L u.face) ∧
    (order u.face).length = 4 ∧ u.run.spare) ∧ (r.small.map Small.face).Nodup

end Rows

def circuit {S : Gadget} (order : Layout) (x z : Rows S) : List Piece :=
  x.pieces order true ++ z.pieces order false

end TwoFlag.Chain.Clifford
