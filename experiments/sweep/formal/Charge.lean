/-
  Shared fault accounting. An active hit and a passive hit on the same
  data CNOT share a location. Either projected cost is bounded by the
  total even when different data CNOTs hit the same physical point.
-/
import Locations

namespace TwoFlag.Chain

private theorem size_subset {α : Type} [DecidableEq α] {ps qs : List α}
    (hn : ps.Nodup) (hs : ps ⊆ qs) : ps.length ≤ qs.length := by
  induction ps generalizing qs with
  | nil => simp
  | cons p ps ih =>
    obtain ⟨fresh, hn⟩ := List.nodup_cons.mp hn
    have mem : p ∈ qs := hs (by simp)
    have pos := List.length_pos_of_mem mem
    have ht : ps ⊆ qs.erase p := by
      intro q hq
      have hne : q ≠ p := fun he => fresh (he ▸ hq)
      exact (List.mem_erase_of_ne hne).mpr (hs (List.mem_cons_of_mem _ hq))
    have h := ih hn ht
    rw [List.length_erase_of_mem mem] at h
    rw [List.length_cons]
    omega

/-- Append precisely the unpaid locations. This list contains every hit.
The paid list itself need not be duplicate-free. -/
private theorem paid_bound {α : Type} [DecidableEq α] (paid hits : List α)
    (hd : hits.Nodup) (extra : α → Bool) (includeAll : ∀ p, p ∉ paid → extra p = true) :
    (hits.length : Int) ≤ (paid.length : Int) + ((hits.filter extra).length : Int) := by
  have sub : hits ⊆ paid ++ hits.filter extra := by
    intro p hp
    by_cases mem : p ∈ paid
    · exact List.mem_append.mpr (.inl mem)
    · exact List.mem_append.mpr (.inr (List.mem_filter.mpr ⟨hp, includeAll p mem⟩))
  have bound := size_subset hd sub
  rw [List.length_append] at bound
  omega

private theorem gates_paid (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    {es : List Target} {gs : List Gate} (len : gs.length = es.length) :
    ((occupied F atData es gs).length : Int) ≤ (gs.map gateScore).sum := by
  induction es generalizing gs with
  | nil =>
    cases gs with
    | nil => exact Int.le_refl _
    | cons => simp at len
  | cons e es ih =>
    cases gs with
    | nil => simp at len
    | cons g gs =>
      have ht := ih (gs := gs) (by simpa using len)
      have hg := bit_nonneg (g.anc || g.tgt)
      rw [List.map_cons, List.sum_cons, gateScore]
      cases e with
      | flag _ => simp only [occupied]; omega
      | data i =>
        cases hx : atData i with
        | none => simp only [occupied, hx]; omega
        | some p =>
          cases h : g.anc || g.tgt <;> simp [occupied, hx, h, bit] <;> omega

theorem occupied_bound (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    {es : List Target} (T : Active es) :
    ((occupied F atData es T.gates).length : Int) ≤ T.amount := by
  have h := gates_paid F atData T.width
  have prep := bit_nonneg T.prep
  have r0 := bit_nonneg (T.ready false)
  have r1 := bit_nonneg (T.ready true)
  have m0 := bit_nonneg (T.readout false)
  have m1 := bit_nonneg (T.readout true)
  unfold Active.amount
  omega

private theorem flat_paid {α : Type} (hits : α → List Hit) (price : α → Int)
    (bound : ∀ t, ((hits t).length : Int) ≤ price t) (ts : List α) :
    ((ts.flatMap hits).length : Int) ≤ (ts.map price).sum := by
  induction ts with
  | nil => exact Int.le_refl _
  | cons t ts ih =>
    rw [List.flatMap_cons, List.length_append, Int.natCast_add, List.map_cons, List.sum_cons]
    exact Int.add_le_add (bound t) ih

theorem charged_bound {S : Gadget} (order : Layout) (h : Half S) :
    ((Half.charged order h).length : Int) ≤ h.activeCost := by
  rw [Half.charged, List.length_append, Int.natCast_add, Half.activeCost]
  apply Int.add_le_add
  · exact flat_paid longHits (fun t => t.run.amount)
      (fun t => occupied_bound _ _ t.run) h.large
  · exact flat_paid (shortHits order) (fun t => t.run.amount)
      (fun t => occupied_bound _ _ t.run) h.small

theorem half_active {S : Gadget} (order : Layout) (h : Half S) :
    h.activeCost ≤ Half.weight order h := by
  unfold Half.weight
  omega

theorem half_passive {S : Gadget} (order : Layout) (h : Half S) (hd : h.passive.Nodup) :
    (h.outgoing.length : Int) ≤ Half.weight order h := by
  rw [Half.outgoing, List.length_map, Half.weight]
  refine Int.le_trans ?_ (Int.add_le_add (charged_bound order h) (Int.le_refl _))
  exact paid_bound _ _ hd _ (fun _ hp => decide_eq_true hp)

theorem start_bound {xs zs : Points} (hd : zs.Nodup) :
    (xs.length : Int) ≤ startCost xs zs ∧ (zs.length : Int) ≤ startCost xs zs :=
  ⟨by unfold startCost; omega, paid_bound xs zs hd _ (fun _ hp => decide_eq_true hp)⟩

end TwoFlag.Chain
