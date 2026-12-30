import CSSParity

namespace TwoFlag.Chain

/-- Within the normalizer, odd support is precisely the nontrivial CSS coset. -/
theorem logical_iff_nontrivial {L : Nat} {ys : Points} :
    Sharp.logical L 0 ys ↔ closedSupport L ys ∧ ¬stabilizer L ys := by
  constructor
  · rintro ⟨nd, phys, odd, closed⟩
    have h : closedSupport L ys := ⟨nd, phys, closed⟩
    exact ⟨h, fun st => by have := (stabilizer_iff h).mp st; omega⟩
  · rintro ⟨h, ne⟩
    have := mt (stabilizer_iff h).mpr ne
    exact ⟨h.1, h.2.1, by omega, h.2.2⟩

/-- The exact disjunction in the aligned one-round fault model. -/
theorem css_failure_iff {L : Nat} {a b : Points} :
    ((Sharp.logical L 0 a ∧ closedSupport L b) ∨ (closedSupport L a ∧ Sharp.logical L 0 b)) ↔
    (closedSupport L a ∧ closedSupport L b ∧ ¬(stabilizer L a ∧ stabilizer L b)) := by
  rw [logical_iff_nontrivial, logical_iff_nontrivial]
  constructor
  · rintro (⟨⟨ha, ne⟩, hb⟩ | ⟨ha, hb, ne⟩)
    · exact ⟨ha, hb, fun h => ne h.1⟩
    · exact ⟨ha, hb, fun h => ne h.2⟩
  · rintro ⟨ha, hb, ne⟩
    by_cases st : stabilizer L a
    · exact Or.inr ⟨ha, hb, fun t => ne ⟨st,t⟩⟩
    · exact Or.inl ⟨⟨ha, st⟩, hb⟩

#print axioms css_failure_iff
end TwoFlag.Chain
