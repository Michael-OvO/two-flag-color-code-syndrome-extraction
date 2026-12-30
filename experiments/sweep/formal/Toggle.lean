/- Symmetric differences of physical point sets. Toggle lists need not be
   duplicate-free for the length and parity bounds. -/
import Raw

namespace TwoFlag.Chain

abbrev Points := List Sharp.Point

def flip (ps qs : Points) : Points := qs.foldl (fun acc p => Sharp.toggle p acc) ps

theorem flip_cons (ps : Points) (q : Sharp.Point) (qs : Points) :
    flip ps (q :: qs) = flip (Sharp.toggle q ps) qs := rfl

private theorem toggle_nodup {ps : Points} (h : ps.Nodup) (q : Sharp.Point) :
    (Sharp.toggle q ps).Nodup := by
  unfold Sharp.toggle
  split
  · exact h.filter _
  · exact List.nodup_cons.mpr ⟨by assumption, h⟩

theorem flip_nodup {ps : Points} (h : ps.Nodup) (qs : Points) : (flip ps qs).Nodup := by
  induction qs generalizing ps with
  | nil => exact h
  | cons q qs ih => exact ih (toggle_nodup h q)

theorem flip_length (ps qs : Points) : (flip ps qs).length ≤ ps.length + qs.length := by
  induction qs generalizing ps with
  | nil => exact Nat.le_refl _
  | cons q qs ih =>
    have h : (Sharp.toggle q ps).length ≤ ps.length + 1 := by
      unfold Sharp.toggle
      split
      · exact Nat.le_succ_of_le (List.length_filter_le _ _)
      · exact Nat.le_refl _
    rw [flip_cons, List.length_cons]
    exact Nat.le_trans (ih (Sharp.toggle q ps)) (by omega)

theorem flip_bit (ps : Points) {qs : Points} (hq : qs.Nodup) (p : Sharp.Point) :
    decide (p ∈ flip ps qs) = (decide (p ∈ ps) ^^ decide (p ∈ qs)) := by
  induction qs generalizing ps with
  | nil => simp [flip]
  | cons q qs ih =>
    obtain ⟨hn, ht⟩ := List.nodup_cons.mp hq
    rw [flip_cons, ih _ ht]
    by_cases e : p = q
    · subst p
      by_cases h : q ∈ ps <;> simp [Sharp.toggle, hn, h]
    · by_cases h : q ∈ ps <;> simp [Sharp.toggle, e, h]

theorem flip_phys {L : Nat} {ps qs : Points}
    (hp : ∀ p ∈ ps, Sharp.physical L 0 p) (hq : ∀ p ∈ qs, Sharp.physical L 0 p) :
    ∀ p ∈ flip ps qs, Sharp.physical L 0 p := by
  induction qs generalizing ps with
  | nil => exact hp
  | cons q qs ih =>
    rw [flip_cons]
    apply ih _ (fun p h => hq p (List.mem_cons_of_mem _ h))
    intro p h
    unfold Sharp.toggle at h
    split at h
    · exact hp p (List.mem_filter.mp h).1
    · rcases List.mem_cons.mp h with rfl | h
      · exact hq _ (by simp)
      · exact hp p h

-- Deleting an occupied point removes one copy of each contribution.
private theorem erase_contribution {ps : Points} (hd : ps.Nodup) {q : Sharp.Point} (hq : q ∈ ps) :
    let rs := ps.filter fun p => decide (p ≠ q)
    rs.length + 1 = ps.length ∧
    ∀ f, Sharp.dot f rs + Sharp.value f q = Sharp.dot f ps := by
  dsimp only
  induction ps with
  | nil => simp at hq
  | cons p ps ih =>
    obtain ⟨hn, ht⟩ := List.nodup_cons.mp hd
    by_cases eq : p = q
    · subst p
      have htail : ps.filter (fun p => decide (p ≠ q)) = ps := by
        apply List.filter_eq_self.mpr
        intro p hp
        exact decide_eq_true (fun h => hn (h ▸ hp))
      rw [List.filter_cons, if_neg (by simp), htail, List.length_cons]
      exact ⟨rfl, fun f => Int.add_comm _ _⟩
    · have hmem : q ∈ ps := (List.mem_cons.mp hq).resolve_left (Ne.symm eq)
      obtain ⟨len, dot⟩ := ih ht hmem
      rw [List.filter_cons, if_pos (by simp [eq]), List.length_cons, List.length_cons, len]
      refine ⟨rfl, fun f => ?_⟩
      rw [Sharp.dot, Sharp.dot, Int.add_assoc, dot]

-- Parities are additive even if the same point is toggled repeatedly.
theorem flip_parity {ps : Points} (hd : ps.Nodup) (qs : Points) :
    (flip ps qs).length % 2 = (ps.length + qs.length) % 2 ∧
    ∀ f, Sharp.dot f (flip ps qs) % 2 = (Sharp.dot f ps + Sharp.dot f qs) % 2 := by
  induction qs generalizing ps with
  | nil => exact ⟨rfl, fun f => by simp [flip, Sharp.dot]⟩
  | cons q qs ih =>
    obtain ⟨len, dot⟩ := ih (toggle_nodup hd q)
    rw [flip_cons, len, List.length_cons]
    by_cases h : q ∈ ps
    · obtain ⟨hl, hw⟩ := erase_contribution hd h
      constructor
      · rw [Sharp.toggle, if_pos h]
        omega
      · intro f
        rw [dot, Sharp.toggle, if_pos h, Sharp.dot, ← hw f]
        omega
    · constructor
      · rw [Sharp.toggle, if_neg h, List.length_cons]
        omega
      · intro f
        rw [dot, Sharp.toggle, if_neg h, Sharp.dot, Sharp.dot]
        omega

theorem flip_logical {L : Nat} {ps qs : Points} (h : Sharp.logical L 0 ps) (hn : qs.Nodup)
    (hp : ∀ p ∈ qs, Sharp.physical L 0 p) (he : qs.length % 2 = 0)
    (hc : ∀ G, Sharp.actual L 0 G → Sharp.dot (Sharp.unit G) qs % 2 = 0) :
    Sharp.logical L 0 (flip ps qs) := by
  obtain ⟨hd, hphys, hodd, hcheck⟩ := h
  obtain ⟨len, dot⟩ := flip_parity hd qs
  refine ⟨flip_nodup hd qs, ?_, by omega, ?_⟩
  · intro p hmem
    by_cases h₁ : p ∈ ps
    · exact hphys p h₁
    · have hbit := flip_bit ps hn p
      apply hp p
      simpa [hmem, h₁] using hbit.symm
  intro G hG
  rw [dot, Int.add_emod, hcheck G hG, hc G hG]
  rfl

end TwoFlag.Chain
