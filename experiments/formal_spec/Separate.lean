import Certified

/-! The theorem is not empty: some schedules have circuit distance 7 at `d = 7` and fail from `d = 9` on. -/
namespace Spec

/-- A schedule of the certified list for `d = 7` that is not in the list for `d = 9`. -/
def seven : Schedule := ⟨[.f false,.d 6,.d 7,.f true,.d 3,.d 4,.d 1,.f false,.d 5,.d 0,.d 2,.f true], by decide⟩

set_option maxRecDepth 100000 in
theorem seven_ok : TwoFlag.Chain.check 2 seven.gadget = true := by decide +kernel

set_option maxRecDepth 100000 in
theorem seven_bad : TwoFlag.Chain.check 3 seven.gadget = false := by decide +kernel

theorem seven_separates (order : Nat → List Qubit → List Qubit) (ho : ∀ L c, (order L c).Perm c) :
    Distance seven (order 2) 2 7 ∧ ∀ L, 3 ≤ L → ¬ Distance seven (order L) L (2*L+3) := by
  refine ⟨(decide_iff seven (ho 2) 2 (by decide)).mpr seven_ok, fun L hL h => ?_⟩
  have := (decide_iff seven (ho 3) 3 (by decide)).mp ((same_from_nine seven order ho L hL).mp h)
  rw [seven_bad] at this
  exact absurd this (by decide)

#print axioms seven_separates
end Spec
