import Std

/-!
# Periodic masks for the 40,320 permutation ranks

Each doubling writes a copy of the current word directly above itself.
Stop as soon as every rank is covered. The capped shifts and final reduction
also keep the computation bounded for digit parameters larger than the table.
-/

namespace TwoFlag.Chain.Census

private def copies : Nat → Nat → Nat → Nat
  | 0, _, x => x
  | n+1, w, x =>
    if 40320 ≤ w then x else copies n (w+w) (x ||| (x <<< w))

/-- Bit k selects the j-th value of the digit with period m*n and step m. -/
def digitWord (m n j : Nat) : Nat :=
  let x := (2 ^ min m 40320 - 1) <<< min (j*m) 40320
  copies 16 (m*n) x % 2^40320

private theorem double_bit {w x k : Nat} (hk : k < w+w)
    (hz : ∀ i, w ≤ i → x.testBit i = false) :
    (x ||| (x <<< w)).testBit k = x.testBit (k % w) := by
  rw [Nat.testBit_or, Nat.testBit_shiftLeft]
  by_cases h : k < w
  · simp [Nat.mod_eq_of_lt h, Nat.not_le.mpr h]
  · have he : w ≤ k := by omega
    rw [hz _ he, Nat.mod_eq_sub_mod he, Nat.mod_eq_of_lt (by omega : k-w < w)]
    simp [he]

private theorem copies_bit (n w x k : Nat) (hw : 0 < w) (hk : k < 40320)
    (hr : k < 2^n * w) (hz : ∀ i, w ≤ i → x.testBit i = false) :
    (copies n w x).testBit k = x.testBit (k % w) := by
  induction n generalizing w x with
  | zero =>
    simp only [Nat.pow_zero, Nat.one_mul] at hr
    rw [copies, Nat.mod_eq_of_lt hr]
  | succ n ih =>
    rw [copies]
    split
    · rw [Nat.mod_eq_of_lt (by omega : k < w)]
    · have hr' : k < 2^n * (w+w) := by
        rw [Nat.pow_succ, Nat.mul_assoc, Nat.two_mul] at hr
        exact hr
      have hz' (i : Nat) (hi : w+w ≤ i) : (x ||| (x <<< w)).testBit i = false := by
        rw [Nat.testBit_or, Nat.testBit_shiftLeft, hz i (by omega), hz (i-w) (by omega)]
        simp
      have hd : w ∣ w+w := ⟨2, by omega⟩
      rw [ih (w+w) _ (by omega) hr' hz', double_bit (Nat.mod_lt _ (by omega)) hz,
          Nat.mod_mod_of_dvd k hd]

private theorem run_bit {m j k : Nat} (hm : 0 < m) (hk : k < 40320) :
    ((2 ^ min m 40320 - 1) <<< min (j*m) 40320).testBit k = decide (k / m = j) := by
  rw [Nat.testBit_shiftLeft, Nat.testBit_two_pow_sub_one]
  apply Bool.eq_iff_iff.mpr
  simp only [Bool.and_eq_true, decide_eq_true_eq, Nat.div_eq_iff hm]
  omega

set_option exponentiation.threshold 40320 in
theorem digitWord_bit {m n j k : Nat} (hm : 0 < m) (hn : 0 < n)
    (hj : j < n) (hk : k < 40320) :
    (digitWord m n j).testBit k = decide (k / m % n = j) := by
  have hp : 0 < m*n := Nat.mul_pos hm hn
  have hr : k < 2^16 * (m*n) := by
    change k < 65536 * (m*n)
    omega
  have hend : j*m + m ≤ m*n := by
    rw [← Nat.succ_mul, Nat.mul_comm m n]
    exact Nat.mul_le_mul_right _ hj
  have hz (i : Nat) (hi : m*n ≤ i) :
      ((2 ^ min m 40320 - 1) <<< min (j*m) 40320).testBit i = false := by
    rw [Nat.testBit_shiftLeft, Nat.testBit_two_pow_sub_one]
    have hlo : ¬i - min (j*m) 40320 < min m 40320 := by omega
    simp [hlo]
  have hmod : k % (m*n) < 40320 := Nat.lt_of_le_of_lt (Nat.mod_le _ _) hk
  unfold digitWord
  rw [Nat.testBit_mod_two_pow, decide_eq_true hk, Bool.true_and, copies_bit _ _ _ _ hp hk hr hz,
      run_bit hm hmod, Nat.mod_mul_right_div_self]

set_option exponentiation.threshold 40320 in
theorem digitWord_high {m n j k : Nat} (hk : 40320 ≤ k) :
    (digitWord m n j).testBit k = false := by
  unfold digitWord
  rw [Nat.testBit_mod_two_pow, decide_eq_false (Nat.not_lt.mpr hk), Bool.false_and]

end TwoFlag.Chain.Census
