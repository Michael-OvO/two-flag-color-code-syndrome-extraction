/- Translate an eight-bit mask into its support in physical coordinates. -/
import Active
import Effect

namespace TwoFlag.Chain

def eightPoints (a b : Nat) (m : Mask) : Points :=
  (Sharp.slots.filter m.atSlot).map (Sharp.atOct a b)

theorem eight_nodup (a b : Nat) (m : Mask) : (eightPoints a b m).Nodup := by
  have h : (Sharp.slots.filter m.atSlot).Nodup := (by decide : Sharp.slots.Nodup).filter _
  exact h.map _ (fun i j ne e => ne (Sharp.slot_inj a b i j e))

private theorem slot_count (m : Mask) (rs : List Sharp.Slot) :
    ((rs.filter m.atSlot).length : Int) = (rs.map fun i => bit (m.atSlot i)).sum := by
  induction rs with
  | nil => rfl
  | cons i rs ih =>
    rw [List.filter_cons, List.map_cons, List.sum_cons, ← ih]
    cases h : m.atSlot i <;> simp [bit, Int.add_comm]

theorem eight_weight (a b : Nat) (m : Mask) : ((eightPoints a b m).length : Int) = m.weight := by
  unfold eightPoints
  rw [List.length_map, slot_count]
  simp only [Sharp.slots, List.map_cons, List.map_nil, List.sum_cons, List.sum_nil,
             Mask.atSlot, Mask.weight, Int.add_zero, Int.add_assoc]

theorem eight_phys {L a b : Nat} (h : a+b<L) (m : Mask) :
    ∀ p ∈ eightPoints a b m, Sharp.physical L 0 p := by
  intro p hp
  obtain ⟨j, _, rfl⟩ := List.mem_map.mp hp
  cases j <;> simp [Sharp.atOct, Sharp.physical] <;> omega

theorem eight_at (a b : Nat) (m : Mask) (j : Sharp.Slot) :
    decide (Sharp.atOct a b j ∈ eightPoints a b m) = m.atSlot j := by
  apply Bool.eq_iff_iff.mpr
  rw [decide_eq_true_eq, eightPoints, List.mem_map]
  constructor
  · rintro ⟨i, hi, heq⟩
    rw [← Sharp.slot_inj a b i j heq]
    exact (List.mem_filter.mp hi).2
  · intro h
    exact ⟨j, List.mem_filter.mpr ⟨by cases j <;> decide, h⟩, rfl⟩

theorem eight_mismatch (a b : Nat) (u v : Mask) (p : Sharp.Point) :
    decide (p ∈ eightPoints a b (mismatch u v)) =
      (decide (p ∈ eightPoints a b u) ^^ decide (p ∈ eightPoints a b v)) := by
  by_cases h : ∃ j, Sharp.atOct a b j = p
  · obtain ⟨j, rfl⟩ := h
    rw [eight_at, eight_at, eight_at, mismatch_at]
  · have outside (m : Mask) : p ∉ eightPoints a b m := by
      intro hp
      obtain ⟨j, _, he⟩ := List.mem_map.mp hp
      exact h ⟨j, he⟩
    simp [outside]

private theorem octagon_fold (ps : Points) (a b : Nat) (rs : List Sharp.Slot) :
    flip ps (rs.map (Sharp.atOct a b)) = Sharp.toggleAll a b rs ps := by
  induction rs generalizing ps with
  | nil => rfl
  | cons i rs ih => rw [List.map_cons, flip_cons, ih, Sharp.toggleAll]

theorem eight_move (ps : Points) (u : Move) :
    flip ps (eightPoints u.a u.b u.error) = Move.act ps u :=
  octagon_fold ps u.a u.b _

end TwoFlag.Chain
