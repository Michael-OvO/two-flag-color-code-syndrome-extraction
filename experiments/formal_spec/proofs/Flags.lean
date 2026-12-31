import Words

/-! One useful flag cannot protect all eight cyclic triples.
The three red labels occur nine times among them. -/
set_option autoImplicit false
namespace Spec
open Cut

/-- A flag without a data coupling between its two couplings is never coupled exactly once after a data coupling. -/
theorem closed_flag {S : Schedule} {j : Nat} (h : S.opens j = false) {u v : List Step} {k : Nat} (e : S.steps = u ++ .d k :: v) :
    odd (v.count (.f j)) = false := by
  have c := count_flag S j
  rw [e, List.count_append, List.count_cons] at c
  have c : u.count (.f j) + v.count (.f j) = if j < S.flags then 2 else 0 := by simpa using c
  by_cases one : v.count (.f j) = 1
  · exfalso
    have cu : u.count (.f j) = 1 := by split at c <;> omega
    obtain ⟨u1, u2, e1, n1⟩ := List.eq_append_cons_of_mem (List.count_pos_iff.mp (by omega : 0 < u.count (.f j)))
    have n2 : .f j ∉ u2 := by
      rw [e1, List.count_append, List.count_cons_self] at cu
      exact List.count_eq_zero.mp (by omega)
    unfold Schedule.opens at h
    rw [e, e1, List.append_assoc, List.dropWhile_append_of_pos (fun a ha => by
      simp only [bne_iff_ne]; exact fun t => n1 (t ▸ ha))] at h
    simp only [List.cons_append, List.dropWhile_cons, bne_self_eq_false, Bool.false_eq_true, if_false, List.drop_succ_cons,
      List.drop_zero] at h
    rw [List.takeWhile_append_of_pos (fun a ha => by simp only [bne_iff_ne]; exact fun t => n2 (t ▸ ha)), List.any_append,
      List.takeWhile_cons] at h
    simp [Step.isData] at h
  · have : v.count (.f j) = 0 ∨ v.count (.f j) = 2 := by split at c <;> omega
    rcases this with e | e <;> rw [e] <;> rfl

/-- Ignore closed flags on both sides of any internal data coupling. -/
private theorem pair {S : Schedule} {i r n : Nat} {last : Bool} (p : Passes S r last)
    (h : ∀ j, j < S.flags → j ≠ i → S.opens j = false) (hn : 1 ≤ n ∧ n ≤ 6) :
    i < S.flags ∧ ∃ u v, Marked S i n u ∧ Marked S i (n+1) v := by
  obtain ⟨k,u,sv,w⟩ := cut_at (u := S.steps) (n := n) (by rw [full_size]; omega)
  have su := (List.suffix_cons _ _).trans sv
  have off (j : Nat) (ne : j ≠ i) : level u j = false := by
    by_cases hj : j < S.flags
    · obtain ⟨a,e⟩ := sv
      exact closed_flag (h j hj ne) e.symm
    · rw [level,List.count_eq_zero.mpr fun m => hj ((steps_flag S).mp (su.subset m))]
      rfl
  obtain ⟨lt,after,before⟩ := mark_pair p sv w hn off
  exact ⟨lt,u,.d k :: u,after,before⟩

/-- **No schedule with at most one useful flag** passes, on any row. -/
theorem useless_flags {S : Schedule} (i : Nat) (h : ∀ j, j < S.flags → j ≠ i → S.opens j = false) (r : Nat) (last : Bool) :
    ¬ Passes S r last := by
  intro p
  obtain ⟨hi,u₁,u₂,a₁,a₂⟩ := pair (n := 1) p h (by decide)
  obtain ⟨_,u₃,u₄,a₃,a₄⟩ := pair (n := 3) p h (by decide)
  obtain ⟨_,u₅,u₆,a₅,a₆⟩ := pair (n := 5) p h (by decide)
  obtain ⟨_,_,u₇,_,a₇⟩ := pair (n := 6) p h (by decide)
  have a₀ := mark_empty hi
  -- Six linear triples and two wrapping triples would each contain
  -- one red label. Summing counts all three red labels three times.
  have := (arc p a₃ a₀ (by decide)).1
  have := (arc p a₄ a₁ (by decide)).1
  have := (arc p a₅ a₂ (by decide)).1
  have := (arc p a₆ a₃ (by decide)).1
  have := (arc p a₇ a₄ (by decide)).1
  -- The last three are read via their five-element complements.
  have := (arc p a₅ a₀ (by decide)).1
  have := (arc p a₆ a₁ (by decide)).1
  have := (arc p a₇ a₂ (by decide)).1
  omega

end Spec
