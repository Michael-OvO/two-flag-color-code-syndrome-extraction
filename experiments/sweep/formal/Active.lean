/-
  One projected Pauli component on an active check. After each CNOT a
  single faulty location may flip the ancilla bit, the target bit, or both.
  Readout is recorded on private flags. Ancilla outcomes are ignored.
-/
import Gadget

namespace TwoFlag.Chain

structure Gate where
  anc : Bool
  tgt : Bool

def gateScore (g : Gate) := bit (g.anc || g.tgt)

def gateFeed : List Target → List Gate → Bool → Target → Bool
  | e :: es, g :: gs, a, t =>
    ((a ^^ g.tgt) && decide (e = t)) ^^ gateFeed es gs (a ^^ g.anc) t
  | _, _, _, _ => false

structure Active (es : List Target) where
  prep : Bool
  gates : List Gate
  width : gates.length = es.length
  ready : Bool → Bool
  readout : Bool → Bool

namespace Active
variable {es : List Target}

def output (T : Active es) (t : Target) : Bool :=
  match t with
  | .data _ => gateFeed es T.gates T.prep t
  | .flag f => gateFeed es T.gates T.prep t ^^ T.ready f ^^ T.readout f

def quiet (T : Active es) : Prop := ∀ f, T.output (.flag f) = false

def amount (T : Active es) : Int :=
  bit T.prep + (T.gates.map gateScore).sum + bit (T.ready false) + bit (T.ready true) +
    bit (T.readout false) + bit (T.readout true)

def data (T : Active es) : Mask :=
  ⟨T.output (.data .v0),T.output (.data .v1),T.output (.data .v2),T.output (.data .v3),
   T.output (.data .v4),T.output (.data .v5),T.output (.data .v6),T.output (.data .v7)⟩

theorem data_at (T : Active es) (i : Sharp.Slot) :
    T.data.atSlot i = T.output (.data i) := by cases i <;> rfl

end Active

def switched (es : List Target) (bs : List Bool) : Mask :=
  ⟨Gadget.scan es bs false (.data .v0),Gadget.scan es bs false (.data .v1),
   Gadget.scan es bs false (.data .v2),Gadget.scan es bs false (.data .v3),
   Gadget.scan es bs false (.data .v4),Gadget.scan es bs false (.data .v5),
   Gadget.scan es bs false (.data .v6),Gadget.scan es bs false (.data .v7)⟩

def toll (es : List Target) (bs : List Bool) : Int :=
  Gadget.flips bs + bit (Gadget.scan es bs false (.flag false)) +
    bit (Gadget.scan es bs false (.flag true))

def mismatch (u v : Mask) : Mask :=
  ⟨u.v0 ^^ v.v0, u.v1 ^^ v.v1, u.v2 ^^ v.v2, u.v3 ^^ v.v3,
   u.v4 ^^ v.v4, u.v5 ^^ v.v5, u.v6 ^^ v.v6, u.v7 ^^ v.v7⟩

theorem mismatch_at (u v : Mask) (i : Sharp.Slot) :
    (mismatch u v).atSlot i = (u.atSlot i ^^ v.atSlot i) := by cases i <;> rfl

def six : List Target :=
  [.data .v0, .flag false, .data .v1, .data .v2, .flag false, .data .v3]

def unused (T : Active six) : Prop := T.ready true = false ∧ T.readout true = false

end TwoFlag.Chain
