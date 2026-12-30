import CensusCore
import PlacementData

namespace TwoFlag.Chain.Census

private theorem time_perm (o : Order) : (Sharp.slots.map o.time).Perm Sharp.slots := by
  have eq (i j : Vertex) : o.time i = j ↔ i = o.label j := by
    constructor
    · rintro rfl
      exact (o.lt i).symm
    · rintro rfl
      exact o.tl j
  have count (xs : List Vertex) (j : Vertex) :
      (xs.map o.time).count j = xs.count (o.label j) := by
    induction xs with
    | nil => rfl
    | cons i xs ih => simp only [List.map_cons, List.count_cons, beq_iff_eq, eq, ih]
  have once (i : Vertex) : Sharp.slots.count i = 1 := by cases i <;> decide
  exact List.perm_iff_count.mpr (fun i => by rw [count, once, once])

private theorem sum_perm {xs ys : List Int} (h : xs.Perm ys) : xs.sum = ys.sum := by
  induction h with
  | nil => rfl
  | cons _ _ ih => rw [List.sum_cons, List.sum_cons, ih]
  | swap => simp only [List.sum_cons]; omega
  | trans _ _ ih₁ ih₂ => exact ih₁.trans ih₂

private theorem weight_sum (m : Mask) :
    m.weight = (Sharp.slots.map (fun i => bit (m.atSlot i))).sum := by
  simp [Mask.weight, Sharp.slots, Mask.atSlot, Int.add_assoc]

theorem weight_relabel (o : Order) (m : Mask) : (relabel o m).weight = m.weight := by
  rw [weight_sum, weight_sum]
  have h := sum_perm ((time_perm o).map (fun i => bit (m.atSlot i)))
  simpa only [List.map_map, Function.comp_def, relabel, make_at] using h

end TwoFlag.Chain.Census
