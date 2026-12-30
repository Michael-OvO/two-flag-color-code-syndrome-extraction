import CompactParity

namespace TwoFlag.Chain.Examples

/-- n internal positions remain. Wait for k zeros before another switch. -/
private def indexPatterns : Nat → Nat → List (List Bool)
  | 0, _ => [[]]
  | n+1, k => (indexPatterns n (k-1)).map (false :: ·) ++
      if k = 0 then (indexPatterns n 2).map (true :: ·) else []

/-- Increasing zero-based indices of switches, with the given start offset. -/
def switchIndex : Nat → List Bool → List Nat
  | _, [] => []
  | q, false :: xs => switchIndex (q+1) xs
  | q, true :: xs => q :: switchIndex (q+1) xs

private theorem indexRange (xs : List Bool) (q i : Nat) (hi : i ∈ switchIndex q xs) :
    q ≤ i ∧ i < q + xs.length := by
  induction xs generalizing q with
  | nil => simp [switchIndex] at hi
  | cons b xs ih =>
    rw [List.length_cons]
    cases b
    · have := ih (q+1) hi
      constructor <;> omega
    · rw [switchIndex, List.mem_cons] at hi
      rcases hi with rfl | ht
      · constructor <;> omega
      · have := ih (q+1) ht
        constructor <;> omega

private theorem memSpaced (n k q : Nat) (xs : List Bool) :
    xs ∈ indexPatterns n k ↔ xs.length = n ∧
      (∀ i ∈ switchIndex q xs, q+k ≤ i) ∧
      (switchIndex q xs).Pairwise (fun i j => i+3 ≤ j) := by
  induction n generalizing xs k q with
  | zero =>
    cases xs with
    | nil => exact ⟨fun _ => ⟨rfl, (fun _ h => False.elim (List.not_mem_nil h)), List.Pairwise.nil⟩, fun _ => by simp [indexPatterns]⟩
    | cons b xs =>
      exact ⟨fun h => by simp [indexPatterns] at h, fun h => by cases h.1⟩
  | succ n ih =>
    cases xs with
    | nil =>
      have none : [] ∉ indexPatterns (n+1) k := by
        by_cases h : k = 0 <;> simp [indexPatterns, h]
      exact ⟨fun h => False.elim (none h), fun h => by cases h.1⟩
    | cons b xs =>
      cases b
      · have step : false :: xs ∈ indexPatterns (n+1) k ↔ xs ∈ indexPatterns n (k-1) := by
          by_cases h : k = 0 <;> simp [indexPatterns, h]
        rw [step, ih (k-1) (q+1), switchIndex, List.length_cons, Nat.succ.injEq]
        constructor
        · rintro ⟨hn, hr, hp⟩
          exact ⟨hn, fun i hi => by have := hr i hi; omega, hp⟩
        · rintro ⟨hn, hr, hp⟩
          refine ⟨hn, ?_, hp⟩
          intro i hi
          have := hr i hi
          have := indexRange xs (q+1) i hi
          omega
      · have step : true :: xs ∈ indexPatterns (n+1) k ↔ k = 0 ∧ xs ∈ indexPatterns n 2 := by
          by_cases h : k = 0 <;> simp [indexPatterns, h]
        rw [step, ih 2 (q+1), switchIndex, List.length_cons, Nat.succ.injEq,
            List.pairwise_cons]
        constructor
        · rintro ⟨rfl, hn, hr, hp⟩
          refine ⟨hn, ?_, hr, hp⟩
          intro i hi
          rcases List.mem_cons.mp hi with rfl | ht
          · omega
          · have := hr i ht
            omega
        · rintro ⟨hn, hr, he, hp⟩
          have := hr q (by simp)
          exact ⟨by omega, hn, he, hp⟩

private theorem indexEnd (xs : List Bool) (q : Nat) (b : Bool) :
    switchIndex q (xs ++ [b]) = switchIndex q xs ++ (if b then [q+xs.length] else []) := by
  induction xs generalizing q with
  | nil => cases b <;> simp [switchIndex]
  | cons c xs ih =>
    have e : q+1+xs.length = q+(xs.length+1) := by omega
    cases c <;> simp only [switchIndex, ih, List.length_cons, List.cons_append, e]

/-- These are exactly the strings with no deletable endpoint and no pair
of selected locations separated by at most two events. -/
theorem mem_shortlist_iff (bs : List Bool) :
    bs ∈ shortlist ↔ bs.length = 12 ∧
      (∀ i ∈ switchIndex 0 bs, 2 ≤ i ∧ i ≤ 10) ∧
      (switchIndex 0 bs).Pairwise (fun i j => i+3 ≤ j) := by
  have seq : shortlist = (indexPatterns 11 2).map (· ++ [false]) := by decide +kernel
  rw [seq, List.mem_map]
  constructor
  · rintro ⟨xs, hx, rfl⟩
    obtain ⟨hw, hr, hp⟩ := (memSpaced 11 2 0 xs).mp hx
    simp only [List.length_append, List.length_cons, List.length_nil, hw, indexEnd,
      Bool.false_eq_true, if_false, List.append_nil]
    refine ⟨trivial, ?_, hp⟩
    intro i hi
    have := indexRange xs 0 i hi
    exact ⟨hr i hi, by omega⟩
  · rintro ⟨hw, hr, hp⟩
    cases h : bs.reverse with
    | nil => have := congrArg List.length h; simp [hw] at this
    | cons b xs =>
      have equation : bs = xs.reverse ++ [b] := by
        rw [← List.reverse_reverse bs, h, List.reverse_cons]
      have len : xs.reverse.length = 11 := by
        rw [equation, List.length_append, List.length_cons, List.length_nil] at hw
        omega
      rw [equation, indexEnd] at hr hp
      cases b
      · simp only [Bool.false_eq_true, if_false, List.append_nil] at hr hp
        exact ⟨xs.reverse, (memSpaced 11 2 0 _).mpr ⟨len, fun i hi => (hr i hi).1, hp⟩, equation.symm⟩
      · have := hr 11 (by simp [len])
        omega

/-- On the 41 irreducible selections, the trail parity agrees with
the parity of the switch-index sum minus the switch count. -/
theorem oddTrail_index {bs : List Bool} (h : bs ∈ shortlist) :
    oddTrail bs = decide ((((switchIndex 0 bs).sum : Int) - (switchIndex 0 bs).length) % 2 = 1) := by
  have test : shortlist.all (fun xs => oddTrail xs ==
      decide ((((switchIndex 0 xs).sum : Int) - (switchIndex 0 xs).length) % 2 = 1)) = true := by
    decide +kernel
  exact eq_of_beq (List.all_eq_true.mp test bs h)

theorem mem_final21_iff (bs : List Bool) :
    bs ∈ final21 ↔ bs.length = 12 ∧
      (∀ i ∈ switchIndex 0 bs, 2 ≤ i ∧ i ≤ 10) ∧
      (switchIndex 0 bs).Pairwise (fun i j => i+3 ≤ j) ∧
      (((switchIndex 0 bs).sum : Int) - (switchIndex 0 bs).length) % 2 = 1 := by
  rw [final21, List.mem_filter]
  constructor
  · rintro ⟨hs, ho⟩
    obtain ⟨hw, hr, hp⟩ := (mem_shortlist_iff bs).mp hs
    rw [oddTrail_index hs] at ho
    exact ⟨hw, hr, hp, of_decide_eq_true ho⟩
  · rintro ⟨hw, hr, hp, ho⟩
    have hs := (mem_shortlist_iff bs).mpr ⟨hw, hr, hp⟩
    exact ⟨hs, (oddTrail_index hs).trans (decide_eq_true ho)⟩

#print axioms mem_shortlist_iff
#print axioms mem_final21_iff
end TwoFlag.Chain.Examples
