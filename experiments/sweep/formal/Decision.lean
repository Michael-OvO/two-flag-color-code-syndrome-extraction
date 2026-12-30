/-
  Public statements about the triangular 4.8.8 patch family.
  Distance d is parameterized as d = 2 L + 3 throughout.
-/
import Round
import Compact21
import CompactPositions

namespace TwoFlag.Chain

/-- On every real four-body row, choose a permutation of its four
physical points. The gate order is D0 F D1 D2 F D3 in that listing. -/
structure FourOrder (L : Nat) where
  order : Layout
  physical : ∀ F, Sharp.actual L 0 F → (Sharp.checkPoints L F).length = 4 →
    (order F).Perm (Sharp.checkPoints L F)

def listed (L : Nat) : FourOrder L :=
  ⟨Sharp.checkPoints L, fun _ _ _ => List.Perm.refl _⟩

/-- The exact aligned distance for a shared schedule at size L. -/
def validAt (S : Gadget) {L : Nat} (o : FourOrder L) (inputs : Bool) : Prop :=
  exactRound S L o.order inputs

/-- A fixed set of 21 tests decides the exact distance-preservation
question in the one-round model. It does not optimize an invalid schedule. -/
theorem decide_21 (S : Gadget) {L : Nat} (o : FourOrder L) (inputs : Bool) (hL : 1 ≤ L) :
    validAt S o inputs ↔ Examples.compact21 L S = true := by
  rw [validAt, round_test _ _ _ _ hL, Examples.compact21_eq_test hL]

/-- At every odd distance from nine onward the answer is exactly the
answer at nine, even for different local four-body listings. -/
theorem stable_from_nine (S : Gadget) {L : Nat} (hL : 3 ≤ L)
    (o : FourOrder L) (p : FourOrder 3) (a b : Bool) :
    validAt S o a ↔ validAt S p b := by
  rw [decide_21 S o a (by omega), decide_21 S p b (by decide), Examples.compact21_stable hL]

/-- Checking only the 21 selections at distance nine is equivalent to
preserving the distance at *every* odd size, including the no-block patch,
for every permitted four-body order and either choice of input locations. -/
theorem universal_21 (S : Gadget) :
    (∀ (L : Nat) (o : FourOrder L) (inputs : Bool), validAt S o inputs) ↔
    Examples.compact21 3 S = true := by
  constructor
  · intro h
    exact (decide_21 S (listed 3) false (by decide)).mp (h 3 _ _)
  · intro h L o inputs
    cases L with
    | zero => exact round_three S _ _
    | succ l =>
      rw [validAt, round_iff, local_iff _ (kappa_zero S) _ (by omega)]
      exact (all_distances _).mpr ((Examples.compact21_iff_criterion (by decide)).mp h)
        _ (by omega)

/-- Non-vacuity and strictness, without any external enumeration. -/
theorem explicit_schedules (L : Nat) (o : FourOrder L) (inputs : Bool) :
    validAt Examples.allD o inputs ∧
    (validAt Examples.fiveOnly o inputs ↔ L ≤ 1) ∧
    (validAt Examples.sevenOnly o inputs ↔ L ≤ 2) :=
  concrete_profiles L o.order inputs

/-- A rejected schedule has a strict sub-distance fault witness. -/
theorem rejected {S : Gadget} {L : Nat} (o : FourOrder L) (inputs : Bool)
    (hL : 1 ≤ L) (h : Examples.compact21 L S = false) :
    ∃ w, roundCosts S L o.order inputs w ∧ w < dist L := by
  have fail : ¬criterion L (kappa S) := by
    rw [← Examples.compact21_iff_criterion hL, h]; decide
  obtain ⟨_,_,_,_,_,_,bad,lt⟩ := violation _ _ fail
  exact ⟨_, realize_round inputs (gates_attain (columns_attain o.order bad)), lt⟩

#print axioms universal_21
#print axioms stable_from_nine
#print axioms explicit_schedules
end TwoFlag.Chain
