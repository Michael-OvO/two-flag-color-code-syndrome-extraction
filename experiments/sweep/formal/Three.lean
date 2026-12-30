import Raw

/-! The degenerate no-block patch and the single-point obstruction. -/
namespace TwoFlag.Chain

/-- Every physical point is touched by an actual check, at every size. -/
theorem covered {L : Nat} {p : Sharp.Point} (hp : Sharp.physical L 0 p) :
    ∃ F, Sharp.actual L 0 F ∧ Sharp.value (Sharp.unit F) p = 1 := by
  obtain ⟨F,hF,hm⟩ := (Sharp.physical_iff L 0 p (by omega)).mp hp
  refine ⟨F,hF,?_⟩
  rw [Sharp.value_is_incidence, if_pos ((Sharp.actual_incidence hF).mp hm).2]

/-- A singleton would have nonzero syndrome. Odd logicals thus contain
at least three distinct points. -/
theorem logical_three {L : Nat} {ys : List Sharp.Point} (h : Sharp.logical L 0 ys) :
    3 ≤ ys.length := by
  have hodd := h.2.2.1
  by_cases hs : 3 ≤ ys.length
  · exact hs
  exfalso
  have hlen : ys.length = 1 := by omega
  obtain ⟨p,rfl⟩ := List.length_eq_one_iff.mp hlen
  obtain ⟨F,hF,hp⟩ := covered (L := L) (h.2.1 p (by simp))
  have he := h.2.2.2 F hF
  simp [Sharp.dot,hp] at he

/-- The two hypotenuse vertices outside the square and the endpoint. -/
private def triple : List Sharp.Point :=
  [⟨0,1,.s3⟩,⟨1,0,.s2⟩,⟨0,1,.s2⟩]

private theorem zero_faces (F : Sharp.Face) (h : Sharp.actual 0 0 F) :
    F = .sq 0 0 ∨ F = .oct 0 0 ∨ F = .oct (-1) 0 := by
  cases F <;> simp [Sharp.actual] at h ⊢ <;> omega

private theorem triple_logical : Sharp.logical 0 0 triple := by
  refine ⟨by decide, by decide, by decide, ?_⟩
  intro F hF
  rcases zero_faces F hF with rfl | rfl | rfl <;> decide

/-- No octagon gadget is used at d = 3, regardless of the price table. -/
theorem distance_three (K : Prices) :
    costs K 0 (dist 0) ∧ preserves 0 (costs K 0) := by
  constructor
  · exact ⟨triple, [], triple_logical, by simp, by simp, rfl⟩
  · rintro w ⟨ps,ms,hp,hm,_,rfl⟩
    have hnil : ms = [] := by
      cases ms with
      | nil => rfl
      | cons m ms => exact (Nat.not_lt_zero _ (hm m (by simp))).elim
    rw [hnil]
    have h := logical_three (L := 0) hp
    simp [dist]
    omega

end TwoFlag.Chain
