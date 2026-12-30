/-
  Triangular 4.8.8 patches with d = 2L + 3 and a single shared
  two-flag schedule. The decision is for a noisy Pauli round with
  private flags and a perfect subsequent syndrome.
-/
import PauliRound
import TimeCount

namespace TwoFlag.Chain.Clifford
open Census

/-- One fixed set of selections suffices at every size with octagons. -/
theorem test_21 (S : Gadget) {L : Nat} (o : FourOrder L) (inputs : Bool) (hL : 1 ≤ L) :
    distance S o inputs ↔ Examples.compact21 L S = true :=
  (full_iff S o inputs).trans (decide_21 S o inputs hL)

theorem stabilizes (S : Gadget) {L : Nat} (hL : 3 ≤ L)
    (o : FourOrder L) (p : FourOrder 3) (x y : Bool) :
    distance S o x ↔ distance S p y := by
  rw [full_iff, full_iff, stable_from_nine S hL o p]

theorem profiles_at (L : Nat) (o : FourOrder L) (inputs : Bool) :
    distance Examples.allD o inputs ∧
    (distance Examples.fiveOnly o inputs ↔ L ≤ 1) ∧
    (distance Examples.sevenOnly o inputs ↔ L ≤ 2) := by
  simp only [full_iff]
  exact explicit_schedules L o inputs

def universal (S : Gadget) : Prop :=
  ∀ (L : Nat) (o : FourOrder L) (inputs : Bool), distance S o inputs

theorem all_iff (S : Gadget) : universal S ↔ Examples.compact21 3 S = true := by
  simp only [universal, full_iff, universal_21]

theorem counterexample {S : Gadget} {L : Nat} (o : FourOrder L) (inputs : Bool)
    (hL : 1 ≤ L) (h : Examples.compact21 L S = false) :
    ∃ w, faultCosts S L o.order inputs w ∧ w < dist L := by
  obtain ⟨u,hu,lt⟩ := rejected o inputs hL h
  obtain ⟨v,hv,le⟩ := project_round hu
  exact ⟨v,realize_faults o inputs hv,Int.lt_of_le_of_lt le lt⟩

/-- Canonical flag names, with both directions of time listed. -/
theorem universal_schedules :
    ∃ ss : List Gadget, ss.Nodup ∧ ss.length = 14592 ∧
      ∀ S : Gadget, S ∈ ss ↔ Examples.admissible S = true ∧ universal S := by
  simp only [universal,full_iff]
  exact universal_count

/-- Exactly one representative per time-reversal pair. -/
theorem universal_classes :
    ∃ ss : List Gadget, ss.Nodup ∧ ss.length = 7296 ∧
      ∀ S : Gadget, (Examples.admissible S = true ∧ universal S) ↔
        ∃ T ∈ ss, S = T ∨ S = rev T := by
  simp only [universal,full_iff]
  exact universal_orbits

#print axioms universal_schedules
#print axioms universal_classes
end TwoFlag.Chain.Clifford
