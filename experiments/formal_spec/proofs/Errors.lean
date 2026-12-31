import Classify

/-! Error masks for the one-fault exclusion in `Cheap` and the addition of rounds in `Closure`. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays)

/-- One of the corners 0, 1, one of 2, 4, one of 3, 5, and none or both of 6, 7. -/
def split (v : Mask) : Bool := (v.v0 ^^ v.v1) && (v.v2 ^^ v.v4) && (v.v3 ^^ v.v5) && !(v.v6 ^^ v.v7)

def pays (v : Mask) (n : Nat) (last : Bool) : Bool :=
  [true, false].all fun m => (last && !m) || [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last].all fun i =>
    decide (-(n : Int) ≤ TwoFlag.Chain.score v m i ∧ TwoFlag.Chain.score v m i ≤ n)

theorem pays_iff (v : Mask) (n : Nat) (last : Bool) : pays v n last = true ↔ Pays v n last := by
  have bits (b : Bool) : b ∈ [true, false] := by cases b <;> simp
  have slots (i : TwoFlag.Chain.Slot) :
      i ∈ [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last] := by cases i <;> simp
  have skip : ∀ l b d : Bool, (l && !b || d) = true ↔ ((l = true → b = true) → d = true) := by decide
  simp only [pays, Pays, List.all_eq_true, bits, slots, true_implies, skip, decide_eq_true_eq]

/-- Errors that `n` faults of a gadget may leave: rows of both orientations, and `split` is excluded for one fault. -/
def fine (last : Bool) (n : Nat) (v : Mask) : Bool :=
  pays v n false && pays v.swap n last && (decide (2 ≤ n) || !split v)

theorem fine_iff (u : Mask) (n : Nat) (last : Bool) :
    fine last n u = true ↔
      (Pays u n false ∧ Pays u.swap n last) ∧ (2 ≤ n ∨ split u = false) := by
  simp only [fine, Bool.and_eq_true, Bool.or_eq_true, decide_eq_true_eq, Bool.not_eq_true', pays_iff]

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
