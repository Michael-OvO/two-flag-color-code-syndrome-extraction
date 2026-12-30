import PauliRows
import Addresses

namespace TwoFlag.Chain.Clifford

variable (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point) (hs : List Hit)

private def selected : Target → Bool
  | .flag _ => false
  | .data i => (atData i).any (fun p => decide ((F,p) ∈ hs))

private def soloGate (e : Target) : Post := ⟨clean, ⟨selected F atData hs e, false⟩⟩

/-- Only an addressed data partner can receive an X error, after its CNOT. -/
def solo (es : List Target) : Run es :=
  ⟨clean, es.map (soloGate F atData hs), by simp, fun _ => clean, fun _ => false, false⟩

private theorem passive (es : List Target) (a : Pauli) (s : Target → Pauli)
    (ha : a.z = false) (ht : ∀ t, (s t).z = false) :
    ∀ t, (propagate false es (es.map (soloGate F atData hs)) a s t).z = false := by
  induction es generalizing a s with
  | nil => exact ht
  | cons e es ih =>
    rw [List.map_cons, propagate]
    apply ih
    · simp [cnot, Pauli.plus, soloGate, clean, ha]
    · intro t
      by_cases h : e = t <;> simp [h, cnot, Pauli.plus, soloGate, ha, ht]

private theorem record (es : List Target) :
    let gs := es.map (soloGate F atData hs)
    let ts := (addresses F atData es).filter fun u => decide (u ∈ hs)
    hits F atData false es gs = ts ∧ (gs.map Post.charge).sum = (ts.length : Int) := by
  induction es with
  | nil => exact ⟨rfl, rfl⟩
  | cons e es ih =>
    dsimp only at ih ⊢
    rw [List.map_cons, List.map_cons, List.sum_cons, ih.2]
    cases e with
    | flag f =>
      rw [hits, ih.1]
      simp [addresses, Post.charge, Pauli.nonzero, soloGate, selected, clean, bit]
    | data i =>
      rw [hits, ih.1]
      cases h : atData i with
      | none => simp [addresses, h, soloGate, selected, Post.charge, Pauli.nonzero, clean, bit]
      | some p =>
        by_cases hmem : (F,p) ∈ hs <;>
          simp [addresses, h, hmem, soloGate, selected, Post.charge, Pauli.nonzero,
                Pauli.get, clean, bit, Int.add_comm]

theorem solo_spec (es : List Target) :
    let r := solo F atData hs es
    let ts := (addresses F atData es).filter fun u => decide (u ∈ hs)
    r.quiet false ∧ r.spare ∧ r.data false = zeroMask ∧
    hits F atData false es r.gates = ts ∧ r.weight = (ts.length : Int) := by
  have z (t : Target) :
      ((solo F atData hs es).output false (fun _ => clean) t).get false = false := by
    exact passive F atData hs es clean ((solo F atData hs es).initial (fun _ => clean))
      rfl (fun u => by cases u <;> rfl) t
  obtain ⟨hh, hw⟩ := record F atData hs es
  refine ⟨?_, ⟨rfl, rfl⟩, ?_, hh, ?_⟩
  · intro f
    rw [Run.observed, z]
    rfl
  · simp only [Run.data, z]
    rfl
  · simp only [Run.weight, solo, hw]
    simp [clean, Pauli.nonzero, bit]

#print axioms solo_spec
end TwoFlag.Chain.Clifford
