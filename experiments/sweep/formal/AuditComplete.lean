import Examples

/-!
# A constant-size decision procedure for any shared gadget

The number of leaf evaluations is bounded by 299 for any distance.
A failed test has a counterexample with at most three pre-event toggles.
-/

namespace TwoFlag.Chain.Examples

private theorem minMax : ∀ a b c d e : Bool,
    let lo := a && b && c && d && e
    let hi := a || b || c || d || e
    (a = lo ∨ b = lo ∨ c = lo ∨ d = lo ∨ e = lo) ∧
    (a = hi ∨ b = hi ∨ c = hi ∨ d = hi ∨ e = hi) := by decide

private theorem group_complete {v : Mask} {c : Int} {n : Bool}
    (h : ∀ i, -c ≤ score v n i ∧ score v n i ≤ c) : checkGroup v c n = true := by
  have e := minMax v.v0 v.v1 v.v2 v.v4 (extra v n .last)
  have realize (b : Bool)
      (hb : v.v0 = b ∨ v.v1 = b ∨ v.v2 = b ∨ v.v4 = b ∨ extra v n .last = b) :
      ∃ i, extra v n i = b := by
    rcases hb with hz | ho | ht | hf | hl
    · exact ⟨.zero, hz⟩
    · exact ⟨.one, ho⟩
    · exact ⟨.two, ht⟩
    · exact ⟨.four, hf⟩
    · exact ⟨.last, hl⟩
  obtain ⟨i, hi⟩ := realize (lower v n) e.1
  obtain ⟨j, hj⟩ := realize (upper v n) e.2
  have a := (h i).1
  have b := (h j).2
  rw [score, hi] at a
  rw [score, hj] at b
  unfold checkGroup
  apply decide_eq_true
  omega

variable {L : Nat} {S : Gadget}

theorem accept_complete (hl : 1 ≤ L) (h : criterion L (kappa S))
    (bs : List Bool) (hw : bs.length = S.events.length) :
    accept L S bs = true := by
  let F := LocalFault.clear S bs hw
  have hk : kappa S (S.mask bs) ≤ S.toll bs := by
    have h₁ := kappa_lower F
    rw [F.price_toll] at h₁
    exact h₁
  have valid (r : Nat) (hr : r < L) (n : Bool) (hn : boundary L r = true → n = true) :
      checkGroup (orient r (S.mask bs)) (S.toll bs) n = true := by
    apply group_complete
    intro i
    have q := h r hr (orient r (S.mask bs)) n hn i
    have eq : orient r (orient r (S.mask bs)) = S.mask bs := by
      unfold orient
      split <;> rfl
    rw [eq] at q
    omega
  have row0 : checkGroup (S.mask bs) (S.toll bs) true = true :=
    valid 0 (by omega) true (fun _ => rfl)
  by_cases hc : 4 ≤ S.toll bs
  · simp [accept, hc]
  simp only [accept, if_neg hc, Bool.and_eq_true, Bool.or_eq_true, beq_iff_eq]
  refine ⟨row0, ?_⟩
  by_cases h₁ : L = 1
  · exact .inl h₁
  refine .inr ⟨⟨?_,?_⟩,?_⟩
  · exact valid 0 (by omega) false (by simp [boundary]; omega)
  · exact valid 1 (by omega) true (fun _ => rfl)
  · by_cases h₂ : L = 2
    · exact .inl h₂
    · exact .inr (valid 1 (by omega) false (by simp [boundary]; omega))

private theorem lowCounterexample {f : List Bool → Bool} (n k : Nat) (ys : List Bool)
    (h : audit f n k ys = false) :
    ∃ bs, bs.length = n + ys.length ∧ Gadget.flips bs ≤ k + Gadget.flips ys ∧ f bs = false := by
  induction n generalizing k ys with
  | zero =>
    exact ⟨ys, by simp, by omega, h⟩
  | succ n ih =>
    rw [audit] at h
    cases hz : audit f n k (false :: ys) with
    | false =>
      obtain ⟨bs, hlen, hcost, hbad⟩ := ih k (false :: ys) hz
      change Gadget.flips bs ≤ (k : Int) + ((0 : Int) + Gadget.flips ys) at hcost
      exact ⟨bs, by rw [List.length_cons] at hlen; omega, by omega, hbad⟩
    | true =>
      rw [hz, Bool.true_and] at h
      cases k with
      | zero => simp at h
      | succ k =>
        have he : audit f n k (true :: ys) = false := by simpa using h
        obtain ⟨bs, hlen, hcost, hbad⟩ := ih k (true :: ys) he
        change Gadget.flips bs ≤ (k : Int) + ((1 : Int) + Gadget.flips ys) at hcost
        exact ⟨bs, by rw [List.length_cons] at hlen; omega, by omega, hbad⟩

def test (L : Nat) (S : Gadget) : Bool := audit (accept L S) 12 3 []

theorem counterexample (h : test L S = false) :
    ∃ bs, bs.length = S.events.length ∧ Gadget.flips bs ≤ 3 ∧
      S.toll bs ≤ 3 ∧ accept L S bs = false := by
  obtain ⟨bs, hlen, hcost, hbad⟩ := lowCounterexample (f := accept L S) 12 3 [] h
  have ht : S.toll bs ≤ 3 := by
    by_cases hc : 4 ≤ S.toll bs
    · simp [accept, hc] at hbad
    · omega
  exact ⟨bs, by rw [S.width]; exact hlen, hcost, ht, hbad⟩

theorem test_iff_criterion (hl : 1 ≤ L) : test L S = true ↔ criterion L (kappa S) := by
  refine ⟨certifies, ?_⟩
  intro h
  cases hb : test L S with
  | true => rfl
  | false =>
    obtain ⟨bs, hw, _, _, bad⟩ := counterexample hb
    rw [accept_complete hl h bs hw] at bad
    contradiction

theorem test_iff_exact (hl : 1 ≤ L) :
    test L S = true ↔ localCosts S L (dist L) ∧ preserves L (localCosts S L) := by
  rw [test_iff_criterion hl, preserves_kappa, ← local_iff _ (kappa_zero S) _ hl]
  exact ⟨fun h => ⟨realize_costs (attained _ (kappa_zero S) _ hl), h⟩, And.right⟩

theorem test_stable (hl : 3 ≤ L) : test L S = test 3 S := by
  have he : accept L S = accept 3 S := by
    funext bs
    have h₁ : (L == 1) = false := by simp; omega
    have h₂ : (L == 2) = false := by simp; omega
    simp [accept, h₁, h₂]
  unfold test
  rw [he]

end TwoFlag.Chain.Examples
