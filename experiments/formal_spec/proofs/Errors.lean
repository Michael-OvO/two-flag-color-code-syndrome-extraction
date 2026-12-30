import Columns
import Census

/-! The errors that one, two or three faults of a gadget may leave, for the two finite checks in `Cheap` and `Closure`. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays)

/-- One of the corners 0, 1, one of 2, 4, one of 3, 5, and none or both of 6, 7. -/
def split (v : Mask) : Bool := (v.v0 ^^ v.v1) && (v.v2 ^^ v.v4) && (v.v3 ^^ v.v5) && !(v.v6 ^^ v.v7)

def pays (v : Mask) (n : Nat) (last : Bool) : Bool :=
  [true, false].all fun m => (last && !m) || [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last].all fun i =>
    decide (-(n : Int) ≤ TwoFlag.Chain.score v m i ∧ TwoFlag.Chain.score v m i ≤ n)

theorem pays_iff (v : Mask) (n : Nat) (last : Bool) : pays v n last = true ↔ Pays v n last := by
  simp only [pays, Pays, List.all_eq_true, Bool.or_eq_true, Bool.and_eq_true, Bool.not_eq_true', decide_eq_true_eq]
  constructor
  · intro h m hm i
    rcases h m (by cases m <;> simp) with ⟨a, b⟩ | h
    · have := hm a; rw [b] at this; cases this
    · exact h i (by cases i <;> simp)
  · intro h m _
    by_cases e : last = true ∧ m = false
    · exact .inl e
    · refine .inr fun i _ => h m (fun l => ?_) i
      cases m
      · exact absurd ⟨l, rfl⟩ e
      · rfl

/-- Errors that `n` faults of a gadget may leave: rows of both orientations, and `split` is excluded for one fault. -/
def fine (last : Bool) (n : Nat) (v : Mask) : Bool :=
  pays v n false && pays v.swap n last && (decide (2 ≤ n) || !split v)

def allMasks : List Mask :=
  let b := [false, true]
  b.flatMap fun a => b.flatMap fun c => b.flatMap fun d => b.flatMap fun e => b.flatMap fun f => b.flatMap fun g => b.flatMap fun h =>
    b.map fun i => ⟨a,c,d,e,f,g,h,i⟩

theorem mem_all (v : Mask) : v ∈ allMasks := by
  obtain ⟨a,b,c,d,e,f,g,h⟩ := v
  have m (x : Bool) : x ∈ [false, true] := by cases x <;> simp
  simp only [allMasks, List.mem_flatMap, List.mem_map]
  exact ⟨a, m a, b, m b, c, m c, d, m d, e, m e, f, m f, g, m g, h, m h, rfl⟩

def plus (u v : Mask) : Mask :=
  ⟨u.v0 ^^ v.v0, u.v1 ^^ v.v1, u.v2 ^^ v.v2, u.v3 ^^ v.v3, u.v4 ^^ v.v4, u.v5 ^^ v.v5, u.v6 ^^ v.v6, u.v7 ^^ v.v7⟩

end Spec
