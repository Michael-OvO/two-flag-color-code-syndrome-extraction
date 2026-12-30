/- A fixed collection of columns acts by translation on supports. Applying
   it twice restores the set of points, possibly in a different order. -/
import Toggle
import Moves

namespace TwoFlag.Chain

def effect (ms : List Move) (qs : List Points) (xs : Points) : Points :=
  qs.foldl flip (ms.foldl Move.act xs)

theorem effect_valid {L : Nat} {ms : List Move} {qs : List Points} (hm : Legal L ms)
    (hp : ∀ q ∈ qs, ∀ p ∈ q, Sharp.physical L 0 p)
    {xs : Points} (hd : xs.Nodup) (hx : ∀ p ∈ xs, Sharp.physical L 0 p) :
    (effect ms qs xs).Nodup ∧ (∀ p ∈ effect ms qs xs, Sharp.physical L 0 p) := by
  have h := fold_valid hm hd hx
  unfold effect
  generalize ms.foldl Move.act xs = ys at h ⊢
  induction qs generalizing ys with
  | nil => exact h
  | cons q qs ih =>
    rw [List.foldl_cons]
    exact ih (fun r hr => hp r (List.mem_cons_of_mem q hr)) _
      ⟨flip_nodup h.1 q, flip_phys h.2 (hp q (by simp))⟩

-- The two copies of every action cancel, even when different actions
-- affect overlapping points or the same octagon occurs more than once.
private theorem move_difference (ms : List Move) (xs ys : Points) (p : Sharp.Point) :
    (decide (p ∈ ms.foldl Move.act xs) ^^ decide (p ∈ ms.foldl Move.act ys)) =
    (decide (p ∈ xs) ^^ decide (p ∈ ys)) := by
  induction ms generalizing xs ys with
  | nil => rfl
  | cons u ms ih =>
    rw [List.foldl_cons, List.foldl_cons, ih]
    by_cases ht : p ∈ (Sharp.slots.filter u.error.atSlot).map (Sharp.atOct u.a u.b) <;>
      by_cases hx : p ∈ xs <;> by_cases hy : p ∈ ys <;>
        simp [Move.act, Sharp.xorBlock_mem, ht, hx, hy]

private theorem flip_difference {qs : List Points} (hn : ∀ q ∈ qs, q.Nodup)
    (xs ys : Points) (p : Sharp.Point) :
    (decide (p ∈ qs.foldl flip xs) ^^ decide (p ∈ qs.foldl flip ys)) =
    (decide (p ∈ xs) ^^ decide (p ∈ ys)) := by
  induction qs generalizing xs ys with
  | nil => rfl
  | cons q qs ih =>
    have h := hn q (by simp)
    rw [List.foldl_cons, List.foldl_cons, ih (fun r hr => hn r (List.mem_cons_of_mem q hr)),
      flip_bit xs h, flip_bit ys h]
    exact (by decide : ∀ a b c : Bool, ((a ^^ c) ^^ (b ^^ c)) = (a ^^ b)) _ _ _

theorem effect_twice_mem (ms : List Move) {qs : List Points} (hn : ∀ q ∈ qs, q.Nodup)
    (xs : Points) (p : Sharp.Point) :
    p ∈ effect ms qs (effect ms qs xs) ↔ p ∈ xs := by
  have h : (decide (p ∈ effect ms qs (effect ms qs xs)) ^^ decide (p ∈ effect ms qs xs)) =
      (decide (p ∈ effect ms qs xs) ^^ decide (p ∈ xs)) :=
    (flip_difference hn _ _ p).trans (move_difference ms (effect ms qs xs) xs p)
  have e := (by decide : ∀ a b c : Bool, (a ^^ b) = (b ^^ c) → a = c) _ _ _ h
  simpa only [decide_eq_true_eq] using Bool.eq_iff_iff.mp e

theorem effect_twice_perm {L : Nat} {ms : List Move} {qs : List Points} (hm : Legal L ms)
    (hn : ∀ q ∈ qs, q.Nodup) (hp : ∀ q ∈ qs, ∀ p ∈ q, Sharp.physical L 0 p)
    {xs : Points} (hd : xs.Nodup) (hx : ∀ p ∈ xs, Sharp.physical L 0 p) :
    (effect ms qs (effect ms qs xs)).Perm xs := by
  obtain ⟨ha, hb⟩ := effect_valid hm hp hd hx
  have distinct := (effect_valid hm hp ha hb).1
  apply List.perm_iff_count.mpr
  intro p
  rw [distinct.count, hd.count]
  simp only [effect_twice_mem ms hn]

private theorem perm_dot {xs ys : Points} (h : xs.Perm ys) (f : Sharp.Face → Int) :
    Sharp.dot f xs = Sharp.dot f ys := by
  induction h with
  | nil => rfl
  | cons _ _ ih => rw [Sharp.dot, Sharp.dot, ih]
  | swap => simp only [Sharp.dot]; omega
  | trans _ _ h₁ h₂ => exact h₁.trans h₂

theorem logical_of_perm {L : Nat} {xs ys : Points} (h : xs.Perm ys)
    (hy : Sharp.logical L 0 ys) : Sharp.logical L 0 xs := by
  obtain ⟨hd, hp, he, hc⟩ := hy
  refine ⟨h.symm.nodup hd, fun p hmem => hp p (h.mem_iff.mp hmem), ?_, ?_⟩
  · rw [h.length_eq, he]
  · intro G hG
    rw [perm_dot h, hc G hG]

theorem inverse_effect {L : Nat} {ms : List Move} {qs : List Points}
    (hm : Legal L ms) (hn : ∀ q ∈ qs, q.Nodup)
    (hp : ∀ q ∈ qs, ∀ p ∈ q, Sharp.physical L 0 p) (n : Nat) :
    (∃ ys, Sharp.logical L 0 ys ∧ (effect ms qs ys).length = n) ↔
    (∃ xs : Points, xs.Nodup ∧ (∀ p ∈ xs, Sharp.physical L 0 p) ∧
      Sharp.logical L 0 (effect ms qs xs) ∧ xs.length = n) := by
  constructor
  · rintro ⟨ys, hy, hlen⟩
    obtain ⟨hd, hx⟩ := effect_valid hm hp hy.1 hy.2.1
    have h := effect_twice_perm hm hn hp hy.1 hy.2.1
    exact ⟨effect ms qs ys, hd, hx, logical_of_perm h hy, hlen⟩
  · rintro ⟨xs, hd, hx, hy, hlen⟩
    have h := effect_twice_perm hm hn hp hd hx
    exact ⟨effect ms qs xs, hy, h.length_eq.trans hlen⟩

end TwoFlag.Chain
