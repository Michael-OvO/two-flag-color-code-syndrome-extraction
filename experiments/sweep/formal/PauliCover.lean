import PauliRows

/-! Passive data faults can always use four-body rows. Use the square
    in the interior, a truncated octagon on the hypotenuse, and the
    parity-selected leg at the terminal point. -/
namespace TwoFlag.Chain.Clifford

open Sharp Sharp.Face Sharp.Slot

private theorem small_cover {L : Nat} {p : Sharp.Point} (hp : physical L 0 p) :
    ∃ F, incidence L (F,p) ∧ (checkPoints L F).length = 4 := by
  suffices ∃ F, actual L 0 F ∧ p ∈ fullPoints F ∧ checkWeight L F = 4 by
    obtain ⟨F, hF, hm, hw⟩ := this
    exact ⟨F, ⟨hF, (actual_incidence hF).mpr ⟨hp, hm⟩⟩, (check_weight hF).trans hw⟩
  rcases p with ⟨i,j,k⟩
  simp only [physical] at hp
  rcases hp with ⟨hi,hj,h | ⟨h,(⟨rfl,hk⟩|⟨rfl,hk⟩)⟩⟩
  · refine ⟨sq i j, ⟨hi,hj,h⟩, ?_, rfl⟩
    cases k <;> simp [fullPoints, Sharp.square]
  · by_cases hpos : 0 < j
    · refine ⟨oct i (j-1), by simp [actual]; omega, ?_, by simp [checkWeight]; omega⟩
      exact List.mem_map.mpr ⟨v2, by decide, by simp [atOct]⟩
    · have he : j = 0 := by omega
      have hiL : i = (L : Int)+1 := by omega
      refine ⟨oct L (-1), by simp [actual]; omega, ?_, by simp [checkWeight]⟩
      exact List.mem_map.mpr ⟨v7, by decide, by simp [atOct, he, hiL]⟩
  · by_cases hpos : 0 < i
    · refine ⟨oct (i-1) j, by simp [actual]; omega, ?_, by simp [checkWeight]; omega⟩
      exact List.mem_map.mpr ⟨v3, by decide, by simp [atOct]⟩
    · have he : i = 0 := by omega
      have hjL : j = (L : Int)+1 := by omega
      refine ⟨oct (-1) L, by simp [actual]; omega, ?_, by simp [checkWeight]⟩
      exact List.mem_map.mpr ⟨v6, by decide, by simp [atOct, he, hjL]⟩

theorem small_passive {L : Nat} {xs : Points}
    (hd : xs.Nodup) (hp : ∀ p ∈ xs, Sharp.physical L 0 p) :
    ∃ hs : List Hit, (∀ u ∈ hs, incidence L u ∧ (Sharp.checkPoints L u.1).length = 4) ∧
      hs.Nodup ∧ hs.map Prod.snd = xs := by
  induction xs with
  | nil => exact ⟨[], by simp⟩
  | cons p ps ih =>
    obtain ⟨fresh, ht⟩ := List.nodup_cons.mp hd
    obtain ⟨F, hF, hw⟩ := small_cover (hp p (by simp))
    obtain ⟨hs, hsinc, hsd, hmap⟩ := ih ht (fun q hq => hp q (List.mem_cons_of_mem p hq))
    refine ⟨(F,p) :: hs, ?_, List.nodup_cons.mpr ⟨?_, hsd⟩, ?_⟩
    · intro u hu
      rcases List.mem_cons.mp hu with rfl | h
      · exact ⟨hF, hw⟩
      · exact hsinc u h
    · intro h
      apply fresh
      rw [← hmap]
      exact List.mem_map.mpr ⟨(F,p), h, rfl⟩
    · rw [List.map_cons, hmap]

end TwoFlag.Chain.Clifford
