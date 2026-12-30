import PauliCost
import PauliRows

/-! Sum the projected charges using one shared list of active locations
for both check sizes. No disjointness assumption is needed for this bound. -/
namespace TwoFlag.Chain.Clifford

private theorem regroup (a b c d : Int) : (a + b) + (c + d) = (a + c) + (b + d) := by
  omega

private theorem sum_rows {α β : Type} (project : α → β) (amount : β → Int)
    (passive : α → List Hit) (cost : α → Int) (bill : List Hit) (rs : List α)
    (bound : ∀ t ∈ rs, amount (project t) +
      (((passive t).filter fun p => decide (p ∉ bill)).length : Int) ≤ cost t) :
    ((rs.map project).map amount).sum +
      (((rs.flatMap passive).filter fun p => decide (p ∉ bill)).length : Int) ≤
      (rs.map cost).sum := by
  induction rs with
  | nil => exact Int.le_refl _
  | cons t ts ih =>
    have head := bound t (by simp)
    have tail := ih (fun u hu => bound u (List.mem_cons_of_mem _ hu))
    rw [List.map_cons,List.map_cons,List.sum_cons,List.flatMap_cons,
      List.filter_append,List.length_append,Int.natCast_add,List.map_cons,List.sum_cons]
    rw [regroup]
    exact Int.add_le_add head tail

/-- In either basis, the active and unpaid passive charges of all
projected checks fit within the weight of the original Pauli faults. -/
theorem rows_le (order : Layout) (x : Bool) {S : Gadget} (r : Rows S) :
    Half.weight order (Rows.project order x r) ≤ r.weight := by
  let bill := Half.charged order (Rows.project order x r)
  have large := sum_rows (Wide.project (S := S) x) (fun t => t.run.amount)
    (Wide.hits x) (fun t => t.run.weight) bill r.large (by
      intro t ht
      apply charge_le (.oct t.a t.b) (fun i => some (Sharp.atOct t.a t.b i)) x t.run
      intro p hp
      exact List.mem_append.mpr (.inl (List.mem_flatMap.mpr
        ⟨Wide.project x t,List.mem_map.mpr ⟨t,ht,rfl⟩,hp⟩)))
  have small := sum_rows (Small.project x) (fun t => t.run.amount)
    (Small.hits order x) (fun t => t.run.weight) bill r.small (by
      intro t ht
      apply charge_le t.face (fun i => (order t.face)[slot4 i]?) x t.run
      intro p hp
      exact List.mem_append.mpr (.inr (List.mem_flatMap.mpr
        ⟨Small.project x t,List.mem_map.mpr ⟨t,ht,rfl⟩,hp⟩)))
  simp only [Half.weight,Half.activeCost,Rows.project,Rows.hits,Rows.weight,
    List.filter_append,List.length_append,Int.natCast_add]
  rw [regroup]
  exact Int.add_le_add large small

end TwoFlag.Chain.Clifford
