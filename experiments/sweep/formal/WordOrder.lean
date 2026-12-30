import Orders
import Digit

/-! Bit-parallel time slots for all 8! mixed-radix permutation ranks. -/
namespace TwoFlag.Chain.Census

private def joinBelow : Nat → (Nat → Nat) → Nat
  | 0, _ => 0
  | n+1, f => joinBelow n f ||| f n

private theorem joinBelow_bit (n : Nat) (f : Nat → Nat) (k : Nat) :
    (joinBelow n f).testBit k = true ↔ ∃ a < n, (f a).testBit k = true := by
  induction n with
  | zero => simp [joinBelow]
  | succ n ih =>
    rw [joinBelow,Nat.testBit_or,Bool.or_eq_true_iff,ih,Nat.exists_lt_succ_right]

private def allRanks : Nat := (1 <<< 40320) - 1

private theorem allRanks_bit (k : Nat) : allRanks.testBit k = decide (k < 40320) := by
  unfold allRanks
  generalize (40320 : Nat) = n
  rw [Nat.shiftLeft_eq,Nat.one_mul,Nat.testBit_two_pow_sub_one]

private def atDigit (t j : Nat) := digitWord (fact t) (t+1) j

/-- The arriving vertex t takes the digit's slot. Only slot t needs a
multiplexer. All other occupied slots simply clear the selected ranks. -/
private def stageWord : Nat → Vertex → Vertex → Nat
  | 0, i, j => if i = j then allRanks else 0
  | n+1, i, j =>
    if n+1 < number j then stageWord n i j
    else if i = vertex (n+1) then atDigit (n+1) (number j)
    else if j = vertex (n+1) then
      joinBelow (n+1) (fun a => stageWord n i (vertex a) &&& atDigit (n+1) a)
    else stageWord n i j &&& (allRanks ^^^ atDigit (n+1) (number j))

/-- Bit k records whether physical vertex i occupies time slot j at rank k. -/
def timeMap (i j : Vertex) : Nat := stageWord 7 i j

private theorem pos_fact (n : Nat) : 0 < fact n := by
  induction n with
  | zero => decide
  | succ n ih => exact Nat.mul_pos ih (Nat.succ_pos _)

private theorem atDigit_bit {t j k : Nat} (hj : j ≤ t) (hk : k < 40320) :
    (atDigit t j).testBit k = true ↔ digit t k = j := by
  rw [atDigit,digitWord_bit (pos_fact _) (Nat.succ_pos _) (Nat.lt_succ_of_le hj) hk,
      decide_eq_true_eq]
  rfl

private theorem stageWord_bit {k : Nat} (hk : k < 40320) (n : Nat) (hn : n < 8)
    (i j : Vertex) : (stageWord n i j).testBit k = true ↔ (stage n k).time i = j := by
  induction n generalizing j with
  | zero =>
    by_cases h : i = j <;> simp [stageWord,stage,h,allRanks_bit,hk]
  | succ n ih =>
    have hd := digit_le (n+1) k
    have hd8 : digit (n+1) k < 8 := by omega
    have ht := number_vertex hn
    have hv := number_vertex hd8
    have hr : n < number (vertex (n+1)) := by omega
    have prev := ih (by omega)
    rw [stageWord]
    split
    · rename_i h
      have hj : j ≠ vertex (n+1) := fun e => by have := congrArg number e; omega
      have hjd : j ≠ vertex (digit (n+1) k) := fun e => by have := congrArg number e; omega
      rw [prev,stage]
      simp only [exchange,swapAt]
      grind
    · rename_i h
      have hj : number j ≤ n+1 := by omega
      have he : (atDigit (n+1) (number j)).testBit k = true ↔
          vertex (digit (n+1) k) = j := by
        rw [atDigit_bit hj hk]
        exact ⟨fun h => by rw [h,vertex_number], fun h => by rw [← h,hv]⟩
      split
      · rename_i hi
        rw [he,hi,stage]
        simp only [exchange,stage_fixed n k _ hr,swapAt,if_true]
      · rename_i hi
        have hx : (stage n k).time i ≠ vertex (n+1) := by
          intro e
          apply hi
          have h' := congrArg (stage n k).label (e.trans (stage_fixed n k _ hr).symm)
          simpa only [Order.lt] using h'
        split
        · rename_i hjt
          rw [joinBelow_bit,hjt,stage]
          have hs : ∀ a b x : Vertex, swapAt a b x = a ↔ x = b := by
            unfold swapAt
            grind
          simp only [exchange,hs]
          constructor
          · rintro ⟨a,ha,e⟩
            rw [Nat.testBit_and,Bool.and_eq_true_iff,prev,
              atDigit_bit (Nat.le_of_lt ha) hk] at e
            rw [e.2,e.1]
          · intro e
            have ha := Nat.lt_of_le_of_ne hd (fun h => hx (e.trans (congrArg vertex h)))
            refine ⟨digit (n+1) k,ha,?_⟩
            rw [Nat.testBit_and,Bool.and_eq_true_iff,prev,atDigit_bit hd hk]
            exact ⟨e,rfl⟩
        · rename_i hjt
          rw [Nat.testBit_and,Bool.and_eq_true_iff,prev,Nat.testBit_xor,
            allRanks_bit,decide_eq_true hk,Bool.true_xor,Bool.not_eq_true',
            Bool.eq_false_iff,ne_eq,he,stage]
          simp only [exchange,swapAt,if_neg hx]
          grind

theorem timeMap_bit (i j : Vertex) {k : Nat} (hk : k < 40320) :
    (timeMap i j).testBit k = decide ((unrank k).time i = j) := by
  rw [Bool.eq_iff_iff,decide_eq_true_eq]
  exact stageWord_bit hk 7 (by decide) i j

/-- No operation in timeMap leaves bits above the final rank. -/
theorem timeMap_high (i j : Vertex) {k : Nat} (hk : 40320 ≤ k) :
    (timeMap i j).testBit k = false := by
  suffices ∀ n j, (stageWord n i j).testBit k = false from this 7 j
  intro n
  induction n with
  | zero =>
    intro j
    rw [stageWord]
    split <;> simp [allRanks_bit,Nat.not_lt_of_ge hk]
  | succ n ih =>
    intro j
    rw [stageWord]
    split
    · exact ih j
    · split
      · exact digitWord_high hk
      · split
        · rw [Bool.eq_false_iff,ne_eq,joinBelow_bit]
          simp [Nat.testBit_and,ih]
        · simp [Nat.testBit_and,ih]

end TwoFlag.Chain.Census
