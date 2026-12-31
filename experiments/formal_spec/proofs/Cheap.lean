import Words
import Valid

/-!
# A silent one-fault cut

In a schedule passing the interior test, two overlapping triples of cost
at most two must agree on the number of selected endpoints 6 and 7 if
they differ by just one data event. At a silent cut with three events on
one side and five on the other, each side gets its own flag. This makes
all three consecutive triples on the long side affordable, ruling out
the split support without enumerating placements or data permutations.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask bit orient)
open Cut

/-- A split cut leaves a triple without endpoints or its complement. -/
private theorem split_counts (v : Mask) (h : split v = true) :
    v.weight = 3 + endWeight v ∧ (endWeight v = 0 ∨ endWeight v = 2) := by
  have one : ∀ a b : Bool, (a ^^ b) = true ↔ bit a + bit b = 1 := by decide
  have same : ∀ a b : Bool, (a ^^ b) = false ↔ bit a + bit b = 0 ∨ bit a + bit b = 2 := by decide
  simp only [split,Bool.and_eq_true,Bool.not_eq_true',one,same] at h
  unfold Mask.weight endWeight
  omega

private theorem tips_le (u : List Step) : tips u ≤ size u := by
  induction u with
  | nil => exact Nat.le_refl 0
  | cons s u ih =>
    cases s with
    | f => simpa [tips,size,Step.isData] using ih
    | d k =>
      simp [tips,size,Step.isData,List.count_cons] at *
      split <;> split <;> omega

/-- The number of endpoints lost when shortening a suffix is at most
the number of data events removed. -/
private theorem between {u v : List Step} (sub : v <:+ u) :
    tips v ≤ tips u ∧ tips u + size v ≤ tips v + size u := by
  obtain ⟨w,rfl⟩ := sub
  have := tips_le w
  rw [tips_append]
  unfold size at *
  rw [List.countP_append]
  omega

/-- On a side of length five containing only one flag, the three
overlapping windows all pass the triple test. Their endpoint counts can
change by at most one at each slide, so the side cannot contain both. -/
private theorem slide {S : Schedule} {r : Nat} (p : Passes S r false)
    {u : List Step} (hu : u <:+ S.steps) (w : size u = 5)
    {i : Nat} (only : ∀ j, .f j ∈ u → j = i) :
    tips u ≠ 2 := by
  obtain ⟨a,t4,ca,w4⟩ := cut (n := 4) w
  obtain ⟨b,t3,cb,w3⟩ := cut (n := 3) w4
  obtain ⟨d,t1,cd,w1⟩ := cut_at (u := t3) (n := 1) (by omega)
  have a4 := List.suffix_cons (.d a) t4
  have a3 := (List.suffix_cons (.d b) t3).trans cb
  have a1 := List.suffix_cons (.d d) t1
  have s4 := a4.trans ca
  have mark {k n : Nat} {v : List Step} (sub : (.d k :: v) <:+ u) (len : size v = n)
      (hn : 1 ≤ n ∧ n ≤ 6) :=
    mark_pair (i := i) p (sub.trans hu) len hn fun j ne => by
      rw [level,List.count_eq_zero.mpr fun h => ne (only j (sub.subset (List.mem_cons_of_mem _ h)))]
      rfl
  obtain ⟨hi,m₄,m₅⟩ := mark ca w4 (by decide)
  obtain ⟨_,m₃,_⟩ := mark (cb.trans s4) w3 (by decide)
  obtain ⟨_,m₁,m₂⟩ := mark (cd.trans (a3.trans s4)) w1 (by decide)
  have first := (arc p m₅ m₂ (by decide)).2 rfl
  have middle := (arc p m₄ m₁ (by decide)).2 rfl
  have last := (arc p m₃ (mark_empty hi) (by decide)).2 rfl
  rw [show tips [] = 0 by rfl] at last
  -- Adjacent windows differ by one deletion and one insertion.
  have := m₅.2.1
  have := m₂.2.1
  have := between ca
  have := between a4
  have := between a3
  have := between cd
  have := between a1
  have := tips_le t1
  omega

/-- Reversing the complementary suffix exchanges the sizes three and five.
Each flag occurs twice, so it preserves silence at the cut. -/
private theorem reverse_cut {S : Schedule} {u v : List Step}
    (e : u ++ v = S.steps) (q : ∀ i, level v i = false) :
    u.reverse <:+ S.reverse.steps ∧ size u.reverse + size v = 8 ∧
    tips u.reverse + tips v = 2 ∧ ∀ i, level u.reverse i = false := by
  refine ⟨⟨v.reverse, by rw [← List.reverse_append,e]; rfl⟩,?_,?_,?_⟩
  · unfold size
    rw [List.countP_reverse,← List.countP_append,e]
    exact full_size S
  · have h : tips S.steps = 2 := by
      rw [tips,count_corner S (by decide : 6 < 8),count_corner S (by decide : 7 < 8)]
    have t : tips u.reverse = tips u := by simp [tips]
    rwa [t,← tips_append,e]
  · intro j
    have h : level S.steps j = false := by rw [level,count_flag]; split <;> rfl
    unfold level at *
    rw [← e,List.count_append,odd_add,q,Bool.xor_false] at h
    rwa [List.count_reverse]

/-- Every silent cut of size five has at most one of slots 6 and 7. -/
private theorem long_cut {S : Schedule} (flags : S.flags ≤ 2) {r : Nat} (p : Passes S r false)
    {v : List Step} (hv : v <:+ S.steps) (n : size v = 5) (q : ∀ i, level v i = false) :
    tips v ≠ 2 := by
  obtain ⟨u,e⟩ := hv
  obtain ⟨su,w,_,_⟩ := reverse_cut e q
  -- The opposite side has an active cut of width two. Its flag cannot
  -- cross the silent cut, leaving just the other flag for all five events.
  obtain ⟨a,t,ht,wt⟩ := cut (n := 2) (by omega : size u.reverse = 2+1)
  obtain ⟨i,hi,_⟩ := active_cut (passes_reverse p)
    ((List.suffix_cons (.d a) t).trans (ht.trans su)) (.inl wt)
  have mem : .f i ∈ u := List.mem_reverse.mp (ht.subset (List.mem_cons_of_mem _ hi))
  have lt := (steps_flag S).mp (by rw [← e]; exact List.mem_append.mpr (.inl mem))
  have absent : .f i ∉ v := by
    intro hv
    have c := count_flag S i
    rw [if_pos lt,← e,List.count_append] at c
    have := List.count_pos_iff.mpr mem
    have := List.count_pos_iff.mpr hv
    have bad := q i
    rw [level,show v.count (.f i) = 1 by omega] at bad
    cases bad
  have sub : v <:+ S.steps := ⟨u,e⟩
  refine slide (i := 1-i) p sub n fun j hj => ?_
  have ne : j ≠ i := fun he => absent (he ▸ hj)
  have := (steps_flag S).mp (sub.subset hj)
  omega

/-- On an interior row, one silent location cannot leave a triple
missing both slots 6 and 7, or the complement of such a triple. This
only requires the local test in that row and at most two flags. -/
theorem no_silent_triple {S : Schedule} {r : Nat} (p : Passes S r false) (flags : S.flags ≤ 2)
    {A : List Loc} (on : ∀ k ∈ A, k.On S) (quiet : ∀ j, effect A (.f j) = false)
    (short : A.length ≤ 1) :
    let v := orient r (errors A)
    ¬ ((v.weight = 3 ∧ bit v.v6 + bit v.v7 = 0) ∨ (v.weight = 5 ∧ bit v.v6 + bit v.v7 = 2)) := by
  match A, short with
  | [], _ => unfold orient; split <;> decide
  | [.flag i], _ => have := quiet i; simp [effect,Loc.hits] at this
  | [.ancilla v], _ =>
    have sub : v <:+ S.steps := on (.ancilla v) (by simp)
    have q : ∀ i, level v i = false := by simpa [effect,Loc.hits] using quiet
    obtain ⟨w,t,_⟩ := measure r (A := [.ancilla v]) sub.sublist (by simp [effect,Loc.hits])
    unfold endWeight at t
    dsimp only
    rintro (h|h)
    · obtain ⟨u,e⟩ := sub
      obtain ⟨su,size',num,qu⟩ := reverse_cut e q
      exact long_cut (S := S.reverse) flags (passes_reverse p) su (by omega) qu (by omega)
    · exact long_cut flags p sub (by omega) q (by omega)
  | _ :: _ :: _, h => simp at h

/-- The split support is one of the forbidden triples or its complement. -/
theorem no_split {S : Schedule} (p : Passes S 0 false) (flags : S.flags ≤ 2)
    {A : List Loc} (on : ∀ k ∈ A, k.On S) (quiet : ∀ j, effect A (.f j) = false)
    (short : A.length ≤ 1) : split (errors A) = false := by
  apply Bool.eq_false_iff.mpr
  intro bad
  obtain ⟨n,a⟩ := split_counts _ bad
  apply no_silent_triple p flags on quiet short
  unfold endWeight at n a
  simp only [orient,Nat.zero_mod,if_true]
  omega

/-- A silent ancilla suffix of a schedule valid at distance seven cannot
have split support. Only the interior block test at row zero is needed. -/
theorem single_fault {S : Schedule} (h : S.flags = 2) (v : S.Valid 2) {st : List Step} (hs : st <:+ S.steps)
    (quiet : ∀ i, odd (st.count (.f i)) = false) : split (errors [.ancilla st]) = false := by
  exact no_split ((valid_passes S 2).mp v 0 (by decide)) (Nat.le_of_eq h)
    (by simpa [Loc.On] using hs) (by simpa [effect,Loc.hits] using quiet) (by simp)

end Spec
