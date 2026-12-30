/- A permutation relates time-order data positions to physical labels. -/
import Gadget

namespace TwoFlag.Chain.Census

abbrev Vertex := Sharp.Slot

def number : Vertex → Nat
  | .v0 => 0 | .v1 => 1 | .v2 => 2 | .v3 => 3
  | .v4 => 4 | .v5 => 5 | .v6 => 6 | .v7 => 7

def vertex : Nat → Vertex
  | 0 => .v0 | 1 => .v1 | 2 => .v2 | 3 => .v3
  | 4 => .v4 | 5 => .v5 | 6 => .v6 | _ => .v7

theorem vertex_number (i : Vertex) : vertex (number i) = i := by cases i <;> rfl

theorem number_vertex {i : Nat} (h : i < 8) : number (vertex i) = i := by
  have : i = 0 ∨ i = 1 ∨ i = 2 ∨ i = 3 ∨ i = 4 ∨ i = 5 ∨ i = 6 ∨ i = 7 := by omega
  rcases this with h|h|h|h|h|h|h|h <;> rw [h] <;> rfl

theorem number_lt (i : Vertex) : number i < 8 := by cases i <;> decide

structure Order where
  label : Vertex → Vertex
  time : Vertex → Vertex
  lt : ∀ i, label (time i) = i
  tl : ∀ i, time (label i) = i

def makeMask (f : Vertex → Bool) : Mask :=
  ⟨f .v0,f .v1,f .v2,f .v3,f .v4,f .v5,f .v6,f .v7⟩

theorem make_at (f : Vertex → Bool) (i : Vertex) : (makeMask f).atSlot i = f i := by
  cases i <;> rfl

def relabel (o : Order) (m : Mask) : Mask := makeMask (fun i => m.atSlot (o.time i))

def renameEvent (o : Order) : Target → Target
  | .data i => .data (o.label i)
  | .flag b => .flag b


end TwoFlag.Chain.Census
