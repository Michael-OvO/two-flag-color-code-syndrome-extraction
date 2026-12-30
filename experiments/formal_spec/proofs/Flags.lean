import Single
import Words

/-! At most one useful flag: from the words to the schedules. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

/-! ### From words to errors -/

def three (v : Mask) : Nat := v.v3.toNat + v.v5.toNat + v.v7.toNat
def five (v : Mask) : Nat := v.v0.toNat + v.v1.toNat + v.v2.toNat + v.v4.toNat + v.v6.toNat

/-- Too few faults for a critical pattern. -/
theorem low_score : ∀ n, n ≤ 3 → ∀ a b c d e f g h : Bool, low n (three ⟨a,b,c,d,e,f,g,h⟩) (five ⟨a,b,c,d,e,f,g,h⟩) = true →
    ∃ i ∈ [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last], ¬ (-(n : Int) ≤ TwoFlag.Chain.score ⟨a,b,c,d,e,f,g,h⟩ true i ∧
      TwoFlag.Chain.score ⟨a,b,c,d,e,f,g,h⟩ true i ≤ n) := by
  decide +kernel

theorem low_pays {n : Nat} {v : Mask} {last : Bool} (h : low n (three v) (five v) = true) : ¬ Pays v n last := by
  have hn : n ≤ 3 := by
    unfold low at h
    simp only [Bool.or_eq_true, decide_eq_true_eq] at h
    omega
  obtain ⟨a,b,c,d,e,f,g,k⟩ := v
  obtain ⟨i, _, bad⟩ := low_score n hn a b c d e f g k h
  exact fun H => bad (H true (fun _ => rfl) i)

/-- the corner with label `k` in a row -/
def lab (r k : Nat) : Nat := if r % 2 = 0 then k else if k % 2 = 0 then k+1 else k-1

/-- the letter of a coupling, if all flags but `i` are ignored -/
def letter (r i : Nat) : Step → Option Letter
  | .d k => some (if k = lab r 3 ∨ k = lab r 5 ∨ k = lab r 7 then .b else .o)
  | .f j => if j = i then some .f else none

def threeAt (r : Nat) (c : Step → Nat) : Nat := c (.d (lab r 3)) + c (.d (lab r 5)) + c (.d (lab r 7))
def fiveAt (r : Nat) (c : Step → Nat) : Nat :=
  c (.d (lab r 0)) + c (.d (lab r 1)) + c (.d (lab r 2)) + c (.d (lab r 4)) + c (.d (lab r 6))

theorem tally_letter (r i : Nat) {l : List Step} (hl : ∀ k, .d k ∈ l → k < 8) :
    tally (l.filterMap (letter r i)) = (threeAt r fun t => l.count t, fiveAt r fun t => l.count t, odd (l.count (.f i))) := by
  induction l with
  | nil => rfl
  | cons t l ih =>
    have ih := ih fun k hk => hl k (List.mem_cons_of_mem _ hk)
    cases t with
    | f j =>
      rw [List.filterMap_cons]
      by_cases e : j = i
      · subst e
        simp only [letter, if_true, tally, ih, threeAt, fiveAt, List.count_cons, odd_add]
        simp [odd]
      · simp only [letter, e, if_false, ih, threeAt, fiveAt, List.count_cons]
        simp [e]
    | d k =>
      have hk := hl k (by simp)
      have : k = 0 ∨ k = 1 ∨ k = 2 ∨ k = 3 ∨ k = 4 ∨ k = 5 ∨ k = 6 ∨ k = 7 := by omega
      have step (c : Prop) [Decidable c] (w : List Letter) : tally ((if c then .b else .o) :: w) =
          ((tally w).1 + (if c then 1 else 0), (tally w).2.1 + (if c then 0 else 1), (tally w).2.2) := by
        by_cases h : c <;> simp [h, tally]
      rw [List.filterMap_cons]
      change tally ((if k = lab r 3 ∨ k = lab r 5 ∨ k = lab r 7 then Letter.b else .o) :: l.filterMap (letter r i)) = _
      rw [step, ih]
      simp only [threeAt, fiveAt, List.count_cons]
      rcases Nat.mod_two_eq_zero_or_one r with e | e <;> rcases this with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl <;>
        simp [lab, e] <;> omega

theorem errors_at (r : Nat) (A : List Loc) :
    three (orient r (errors A)) = threeAt r (fun t => (effect A t).toNat) ∧
      five (orient r (errors A)) = fiveAt r (fun t => (effect A t).toNat) := by
  unfold orient three five threeAt fiveAt lab
  rcases Nat.mod_two_eq_zero_or_one r with e | e <;> simp only [e] <;>
    simp [errors, TwoFlag.Chain.Mask.swap] <;> omega

/-- The faults of `cuts` are suffixes that start next to a coupling to a data qubit. -/
theorem cuts_mem (r i : Nat) {l : List Step} {c : Nat × Nat × Bool} (h : c ∈ cuts (l.filterMap (letter r i))) :
    ∃ u k v st, l = u ++ .d k :: v ∧ (st = .d k :: v ∨ st = v) ∧ c = tally (st.filterMap (letter r i)) := by
  induction l with
  | nil => cases h
  | cons t l ih =>
    have next (h : c ∈ cuts (l.filterMap (letter r i))) :
        ∃ u k v st, t :: l = u ++ .d k :: v ∧ (st = .d k :: v ∨ st = v) ∧ c = tally (st.filterMap (letter r i)) := by
      obtain ⟨u, k, v, st, e, h⟩ := ih h
      exact ⟨t :: u, k, v, st, by rw [e]; rfl, h⟩
    cases t with
    | f j =>
      rw [List.filterMap_cons] at h
      by_cases e : j = i
      · simp only [letter, e, if_true, cuts] at h; exact next h
      · simp only [letter, e, if_false] at h; exact next h
    | d k =>
      have w : (Step.d k :: l).filterMap (letter r i) =
          (if k = lab r 3 ∨ k = lab r 5 ∨ k = lab r 7 then .b else .o) :: l.filterMap (letter r i) := rfl
      have c3 : cuts ((Step.d k :: l).filterMap (letter r i)) = tally ((Step.d k :: l).filterMap (letter r i)) ::
          tally (l.filterMap (letter r i)) :: cuts (l.filterMap (letter r i)) := by
        rw [w]; split <;> rfl
      rw [c3, List.mem_cons, List.mem_cons] at h
      rcases h with h | h | h
      · exact ⟨[], k, l, _, rfl, .inl rfl, h⟩
      · exact ⟨[], k, l, _, rfl, .inr rfl, h⟩
      · exact next h

theorem count_flag (S : Schedule) (j : Nat) : S.steps.count (.f j) = if j < S.flags then 2 else 0 := by
  have zero : ([0,1,2,3,4,5,6,7].map Step.d).count (.f j) = 0 := List.count_eq_zero.mpr (by simp)
  have one : ((List.range S.flags).map Step.f).count (.f j) = if j < S.flags then 1 else 0 := by
    have nd : ((List.range S.flags).map Step.f).Nodup := List.nodup_range.map _ fun a b ne e => ne (by cases e; rfl)
    rw [nd.count]
    simp
  rw [S.complete.count_eq, List.count_append, zero, List.map_append, List.count_append, one]
  split <;> rfl

theorem count_corner (S : Schedule) {j : Nat} (hj : j < 8) : S.steps.count (.d j) = 1 := by
  have zero : ((List.range S.flags ++ List.range S.flags).map Step.f).count (.d j) = 0 := List.count_eq_zero.mpr (by simp)
  rw [S.complete.count_eq, List.count_append, zero]
  rcases j with _|_|_|_|_|_|_|_|j <;> first | decide | omega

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

/-- **No schedule with at most one useful flag** passes, on any row. -/
theorem useless_flags {S : Schedule} (i : Nat) (h : ∀ j, j < S.flags → j ≠ i → S.opens j = false) (r : Nat) (last : Bool) :
    ¬ Passes S r last := by
  have corners {st : List Step} (hs : st <:+ S.steps) : ∀ k, .d k ∈ st → k < 8 := fun k hk => steps_corner S (hs.subset hk)
  have lt (k : Nat) (hk : k < 8) : lab r k < 8 := by unfold lab; split <;> (try split) <;> omega
  -- the word of the schedule fails
  have bad : fails (S.steps.filterMap (letter r i)) = true := by
    let w := S.steps.filterMap (letter r i)
    have t := tally_letter r i (corners (List.suffix_refl _))
    have num : ∀ w : List Letter, (tally w).1 = w.count .b ∧ (tally w).2.1 = w.count .o := by
      intro w
      induction w with
      | nil => exact ⟨rfl, rfl⟩
      | cons x w ih => cases x <;> simp [tally, ih]
    have cb : w.count .b = 3 := by
      rw [← (num w).1, t]
      simp only [threeAt, count_corner S (lt _ (by decide : 3 < 8)), count_corner S (lt _ (by decide : 5 < 8)),
        count_corner S (lt _ (by decide : 7 < 8))]
    have co : w.count .o = 5 := by
      rw [← (num w).2, t]
      simp only [fiveAt, count_corner S (lt _ (by decide : 0 < 8)), count_corner S (lt _ (by decide : 1 < 8)),
        count_corner S (lt _ (by decide : 2 < 8)), count_corner S (lt _ (by decide : 4 < 8)), count_corner S (lt _ (by decide : 6 < 8))]
    have cf : w.count .f = S.steps.count (.f i) := by
      have : ∀ l : List Step, (l.filterMap (letter r i)).count .f = l.count (.f i) := by
        intro l
        induction l with
        | nil => rfl
        | cons t l ih =>
          rw [List.filterMap_cons]
          cases t with
          | d k => simp only [letter]; split <;> simp [ih]
          | f j =>
            by_cases e : j = i
            · simp [letter, e, ih]
            · simp [letter, e, ih]
      exact this _
    have len : ∀ w : List Letter, w.length = w.count .b + w.count .o + w.count .f := by
      intro w
      induction w with
      | nil => rfl
      | cons x w ih => cases x <;> simp [ih] <;> omega
    have m := mem_words w
    rw [len w, cb, co, cf, count_flag] at m
    split at m
    · exact one_flag_fails w m
    · exact no_flag_fails w m
  -- the suffixes that belong to it
  have get (c) (hc : c ∈ cuts (S.steps.filterMap (letter r i))) : ∃ st, st <:+ S.steps ∧ (∀ j, j ≠ i → odd (st.count (.f j)) = false) ∧
      c = (threeAt r fun t => st.count t, fiveAt r fun t => st.count t, odd (st.count (.f i))) := by
    obtain ⟨u, k, v, st, e, hst, hc⟩ := cuts_mem r i hc
    have sv : v <:+ S.steps := ⟨u ++ [.d k], by rw [e]; simp⟩
    have quiet (j : Nat) (hj : j ≠ i) : odd (v.count (.f j)) = false := by
      by_cases lt : j < S.flags
      · exact closed_flag (h j lt hj) e
      · have : v.count (.f j) = 0 := List.count_eq_zero.mpr fun m => lt ((steps_flag S).mp (sv.subset m))
        rw [this]; rfl
    have sst : st <:+ S.steps := by
      rcases hst with rfl | rfl
      · exact ⟨u, e.symm⟩
      · exact sv
    refine ⟨st, sst, fun j hj => ?_, by rw [hc, tally_letter r i (corners sst)]⟩
    rcases hst with rfl | rfl
    · rw [List.count_cons]; simpa using quiet j hj
    · exact quiet j hj
  -- faults and perhaps a flag
  have finish (A : List Loc) (on : ∀ k ∈ A, k.On S) (q : ∀ j, j ≠ i → effect A (.f j) = false)
      (hf : effect A (.f i) = true → i < S.flags)
      (hl : low (A.length + (effect A (.f i)).toNat) (threeAt r fun t => (effect A t).toNat) (fiveAt r fun t => (effect A t).toNat) = true) :
      ¬ Passes S r last := by
    intro H
    cases e : effect A (.f i) with
    | false =>
      have := H A on fun j => by by_cases t : j = i; exact t ▸ e; exact q j t
      rw [e, ← (errors_at r A).1, ← (errors_at r A).2] at hl
      exact low_pays hl this
    | true =>
      have cons (t : Step) : effect (.flag i :: A) t = (decide (t = .f i) ^^ effect A t) := by
        simp [effect, Loc.hits]
      have same : errors (.flag i :: A) = errors A := by simp [errors, cons]
      have := H (.flag i :: A) (by
          intro k hk
          rcases List.mem_cons.mp hk with rfl | hk
          · exact hf e
          · exact on k hk) fun j => by
        rw [cons]
        by_cases t : j = i
        · subst t; simp [e]
        · simp [t, q j t]
      rw [same] at this
      rw [e, ← (errors_at r A).1, ← (errors_at r A).2] at hl
      exact low_pays hl this
  have small {st : List Step} (hs : st <:+ S.steps) {k : Nat} (hk : k < 8) : st.count (.d k) ≤ 1 := by
    have := hs.sublist.count_le (.d k)
    rwa [count_corner S hk] at this
  have odd' {n : Nat} (h : n ≤ 1) : (odd n).toNat = n := by
    have : n = 0 ∨ n = 1 := by omega
    rcases this with rfl | rfl <;> rfl
  have flag {st : List Step} (hs : st <:+ S.steps) (h : odd (st.count (.f i)) = true) : i < S.flags := by
    refine (steps_flag S).mp (hs.subset (List.count_pos_iff.mp ?_))
    cases e : st.count (.f i) with
    | zero => rw [e] at h; cases h
    | succ => omega
  unfold fails at bad
  simp only [Bool.or_eq_true, List.any_eq_true, Bool.and_eq_true, decide_eq_true_eq] at bad
  rcases bad with ⟨c, hc, bad⟩ | ⟨c, hc, c', hc', ⟨le1, le2⟩, bad⟩
  · obtain ⟨st, hs, quiet, rfl⟩ := get c hc
    have eff (t : Step) : effect [.ancilla st] t = odd (st.count t) := by simp [effect, Loc.hits]
    refine finish [.ancilla st] (by intro k hk; simp only [List.mem_singleton] at hk; subst hk; exact hs)
      (fun j hj => by rw [eff]; exact quiet j hj) (fun h => flag hs (by rwa [eff] at h)) ?_
    simp only [eff, threeAt, fiveAt, odd' (small hs (lt _ (by decide : 0 < 8))), odd' (small hs (lt _ (by decide : 1 < 8))),
      odd' (small hs (lt _ (by decide : 2 < 8))), odd' (small hs (lt _ (by decide : 3 < 8))), odd' (small hs (lt _ (by decide : 4 < 8))),
      odd' (small hs (lt _ (by decide : 5 < 8))), odd' (small hs (lt _ (by decide : 6 < 8))), odd' (small hs (lt _ (by decide : 7 < 8)))]
    exact bad
  · obtain ⟨st, hs, quiet, rfl⟩ := get c hc
    obtain ⟨st', hs', quiet', rfl⟩ := get c' hc'
    have eff (t : Step) : effect [.ancilla st, .ancilla st'] t = (odd (st.count t) ^^ odd (st'.count t)) := by simp [effect, Loc.hits]
    have le : ∀ k, k < 8 → st'.count (.d (lab r k)) ≤ st.count (.d (lab r k)) := by
      rcases List.suffix_or_suffix_of_suffix hs hs' with s | s
      · have m (t : Step) := s.sublist.count_le t
        simp only [threeAt, fiveAt] at le1 le2
        have m0 := m (.d (lab r 0)); have m1 := m (.d (lab r 1)); have m2 := m (.d (lab r 2)); have m3 := m (.d (lab r 3))
        have m4 := m (.d (lab r 4)); have m5 := m (.d (lab r 5)); have m6 := m (.d (lab r 6)); have m7 := m (.d (lab r 7))
        intro k hk
        have : k = 0 ∨ k = 1 ∨ k = 2 ∨ k = 3 ∨ k = 4 ∨ k = 5 ∨ k = 6 ∨ k = 7 := by omega
        rcases this with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl <;> omega
      · exact fun k _ => s.sublist.count_le _
    have diff (k : Nat) (hk : k < 8) : (odd (st.count (.d (lab r k))) ^^ odd (st'.count (.d (lab r k)))).toNat =
        st.count (.d (lab r k)) - st'.count (.d (lab r k)) := by
      have a := le k hk
      have b := small hs (lt k hk)
      have : (st.count (.d (lab r k)) = 0 ∧ st'.count (.d (lab r k)) = 0) ∨ (st.count (.d (lab r k)) = 1 ∧ st'.count (.d (lab r k)) = 0) ∨
          (st.count (.d (lab r k)) = 1 ∧ st'.count (.d (lab r k)) = 1) := by omega
      rcases this with ⟨x, y⟩ | ⟨x, y⟩ | ⟨x, y⟩ <;> rw [x, y] <;> rfl
    refine finish [.ancilla st, .ancilla st'] (by
        intro k hk
        simp only [List.mem_cons, List.not_mem_nil, or_false] at hk
        rcases hk with rfl | rfl
        · exact hs
        · exact hs')
      (fun j hj => by rw [eff, quiet j hj, quiet' j hj]; rfl) (fun h => ?_) ?_
    · rw [eff] at h
      cases e : odd (st.count (.f i)) with
      | true => exact flag hs e
      | false => rw [e, Bool.false_xor] at h; exact flag hs' h
    · have l0 := le 0 (by decide); have l1 := le 1 (by decide); have l2 := le 2 (by decide); have l3 := le 3 (by decide)
      have l4 := le 4 (by decide); have l5 := le 5 (by decide); have l6 := le 6 (by decide); have l7 := le 7 (by decide)
      have e1 : threeAt r (fun t => (effect [.ancilla st, .ancilla st'] t).toNat) =
          threeAt r (fun t => st.count t) - threeAt r (fun t => st'.count t) := by
        simp only [threeAt, eff, diff 3 (by decide), diff 5 (by decide), diff 7 (by decide)]; omega
      have e2 : fiveAt r (fun t => (effect [.ancilla st, .ancilla st'] t).toNat) =
          fiveAt r (fun t => st.count t) - fiveAt r (fun t => st'.count t) := by
        simp only [fiveAt, eff, diff 0 (by decide), diff 1 (by decide), diff 2 (by decide), diff 4 (by decide), diff 6 (by decide)]; omega
      rw [e1, e2, eff]
      exact bad

end Spec
