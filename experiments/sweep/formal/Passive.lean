/- Any set of physical points can be realized by distinct passive hits.
   Reordering a support does not affect the resulting set of points. -/
import Locations

namespace TwoFlag.Chain

theorem passive_realize {L : Nat} {xs : Points}
    (hd : xs.Nodup) (hp : ∀ p ∈ xs, Sharp.physical L 0 p) :
    ∃ hs : List Hit, (∀ u ∈ hs, incidence L u) ∧ hs.Nodup ∧ hs.map Prod.snd = xs := by
  induction xs with
  | nil => exact ⟨[], by simp⟩
  | cons p ps ih =>
    obtain ⟨fresh, ht⟩ := List.nodup_cons.mp hd
    obtain ⟨F, hF, hinc⟩ :=
      (Sharp.physical_iff L 0 p (Int.natCast_nonneg L)).mp (hp p (by simp))
    obtain ⟨hs, hsinc, hsd, hmap⟩ := ih ht (fun q hq => hp q (List.mem_cons_of_mem p hq))
    refine ⟨(F,p) :: hs, ?_, List.nodup_cons.mpr ⟨?_, hsd⟩, ?_⟩
    · intro u hu
      rcases List.mem_cons.mp hu with rfl | h
      · exact ⟨hF, hinc⟩
      · exact hsinc u h
    · intro h
      apply fresh
      rw [← hmap]
      exact List.mem_map.mpr ⟨(F,p), h, rfl⟩
    · rw [List.map_cons, hmap]

theorem outgoing_phys {S : Gadget} {L : Nat} {order : Layout} {h : Half S}
    (hv : Half.valid L order h) : ∀ p ∈ h.outgoing, Sharp.physical L 0 p := by
  intro p hp
  obtain ⟨u, hu, rfl⟩ := List.mem_map.mp hp
  obtain ⟨hF, hinc⟩ := hv.2.2.2.2.1 u hu
  exact ((Sharp.actual_incidence hF).mp hinc).1

private theorem toggle_perm {xs ys : Points} (hp : xs.Perm ys) (p : Sharp.Point) :
    (Sharp.toggle p xs).Perm (Sharp.toggle p ys) := by
  unfold Sharp.toggle
  by_cases h : p ∈ xs
  · rw [if_pos h, if_pos (hp.mem_iff.mp h)]
    exact hp.filter _
  · rw [if_neg h, if_neg (mt hp.mem_iff.mpr h)]
    exact hp.cons _

theorem flip_perm {xs ys : Points} (hp : xs.Perm ys) (zs : Points) :
    (flip xs zs).Perm (flip ys zs) := by
  induction zs generalizing xs ys with
  | nil => exact hp
  | cons z zs ih => exact ih (toggle_perm hp z)

theorem fold_flip_perm {xs ys : Points} (hp : xs.Perm ys) (qs : List Points) :
    (qs.foldl flip xs).Perm (qs.foldl flip ys) := by
  induction qs generalizing xs ys with
  | nil => exact hp
  | cons q qs ih => exact ih (flip_perm hp q)

theorem half_lift {S : Gadget} {L : Nat} {order : Layout} {h : Half S}
    (hv : Half.valid L order h) (xs ys : Points) (hp : xs.Perm ys) :
    (Half.result order h xs).Perm (Half.result order h ys) := by
  -- Reordering commutes with every list of flips, regardless of the traces.
  cases hv
  exact fold_flip_perm hp _

theorem flip_empty_perm {xs : Points} (hd : xs.Nodup) : (flip [] xs).Perm xs := by
  have nd := flip_nodup (ps := []) List.nodup_nil xs
  apply List.perm_iff_count.mpr
  intro p
  have hm : p ∈ flip [] xs ↔ p ∈ xs := by
    simpa using Bool.eq_iff_iff.mp (flip_bit [] hd p)
  rw [nd.count, hd.count]
  simp only [hm]

end TwoFlag.Chain
