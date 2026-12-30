/- Parallel population count on an integer holding all 8! order bits.
   The computation uses just shifts, bitwise AND, division and addition.
   No tactic or external program supplies a table of counts. -/
import Std

namespace TwoFlag.Chain.Census

private def radix (n : Nat) : Nat := 1 <<< n

private def merge (width w x : Nat) : Nat :=
  let mask := (radix width - 1) / (radix w + 1)
  (x &&& mask) + ((x >>> w) &&& mask)

private def lanes (d x : Nat) : Nat → Nat
  | 0 => x
  | k + 1 => merge d (radix k) (lanes d x k)

/-- Count the low 40320 bits. Four merge rounds leave 2520 packed 16-bit
    counts. Since 2^16 ≡ 1 modulo 65535, reducing the result modulo 65535
    adds all these counts. Their sum is at most 40320. -/
def population (x : Nat) : Nat :=
  lanes 40320 x 4 % (radix 16 - 1)

private theorem radix_eq (n : Nat) : radix n = 2^n := by
  rw [radix, Nat.shiftLeft_eq, Nat.one_mul]

-- In each 2w-bit lane, select the low w bits.
private def lowMask (w : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 => (2^w - 1) + 2^(2*w) * lowMask w n

private theorem square_sub (w : Nat) :
    (2^w+1) * (2^w-1) + 1 = 2^(2*w) := by
  rw [Nat.two_mul, Nat.pow_add, Nat.mul_sub, Nat.mul_one, Nat.add_mul, Nat.one_mul]
  have h := Nat.two_pow_pos w
  have g := Nat.mul_le_mul_left (2^w) h
  omega

private theorem lowMask_mul (w n : Nat) :
    (2^w+1) * lowMask w n + 1 = 2^(2*w*n) := by
  induction n with
  | zero => simp [lowMask]
  | succ n ih =>
    rw [lowMask, Nat.mul_add, Nat.mul_left_comm (2^w+1) (2^(2*w)),
        Nat.mul_succ, Nat.add_comm (2*w*n), Nat.pow_add, ← ih, Nat.mul_add, Nat.mul_one]
    have := square_sub w
    omega

private theorem lowMask_div (w n : Nat) :
    (2^(2*w*n) - 1) / (2^w+1) = lowMask w n := by
  apply Nat.div_eq_of_eq_mul_right (Nat.succ_pos _)
  rw [← lowMask_mul, Nat.add_sub_cancel]

-- Splitting off one lane commutes with bitwise masking.
private theorem lowMask_cons (w n z : Nat) :
    (z &&& lowMask w (n+1)) = z % 2^w + 2^(2*w) * ((z / 2^(2*w)) &&& lowMask w n) := by
  have h : 2^w - 1 < 2^(2*w) := by
    have hm := Nat.pow_le_pow_right (by decide : 0 < 2) (by omega : w ≤ 2*w)
    have := Nat.two_pow_pos w
    omega
  have hm := Nat.mod_add_div (z &&& lowMask w (n+1)) (2^(2*w))
  rw [Nat.and_mod_two_pow, Nat.and_div_two_pow, lowMask, Nat.add_mul_mod_self_left,
      Nat.mod_eq_of_lt h, Nat.add_mul_div_left _ _ (Nat.two_pow_pos _), Nat.div_eq_of_lt h,
      Nat.zero_add, Nat.and_two_pow_sub_one_eq_mod,
      Nat.mod_mod_of_dvd _ (Nat.pow_dvd_pow _ (by omega : w ≤ 2*w))] at hm
  exact hm.symm

private def packed (w n z : Nat) :=
  (z &&& lowMask w n) + ((z / 2^w) &&& lowMask w n)

private theorem packed_cons (w n z : Nat) :
    packed w (n+1) z = (z % 2^w + (z / 2^w) % 2^w) +
      2^(2*w) * packed w n (z / 2^(2*w)) := by
  unfold packed
  rw [lowMask_cons, lowMask_cons, Nat.div_div_eq_div_mul, Nat.div_div_eq_div_mul,
      Nat.mul_comm (2^w) (2^(2*w)), Nat.mul_add]
  omega

-- Even a full pair of lanes cannot carry into the next 2w-bit digit.
private theorem no_carry (w z : Nat) :
    z % 2^w + (z / 2^w) % 2^w < 2^(2*w) := by
  by_cases hw : w = 0
  · simp [hw, Nat.mod_one]
  rw [Nat.two_mul, Nat.pow_add]
  have := Nat.mod_lt z (Nat.two_pow_pos w)
  have := Nat.mod_lt (z / 2^w) (Nat.two_pow_pos w)
  have h := Nat.mul_le_mul_right (2^w) (Nat.one_lt_two_pow hw)
  omega

private def digit (z w i : Nat) := z / 2^(w*i) % 2^w

private theorem digit_drop (z w i t : Nat) :
    digit (z / 2^(w*t)) w i = digit z w (i+t) := by
  unfold digit
  rw [Nat.div_div_eq_div_mul, ← Nat.pow_add, Nat.mul_add, Nat.add_comm (w*t)]

private theorem digit_succ (z w i : Nat) :
    digit z w (i+1) = digit (z / 2^w) w i := by
  simpa only [Nat.mul_one] using (digit_drop z w i 1).symm

private theorem packed_digit (w n z i : Nat) (hi : i<n) :
    digit (packed w n z) (2*w) i = digit z w (2*i) + digit z w (2*i+1) := by
  induction i generalizing n z with
  | zero =>
    cases n with
    | zero => omega
    | succ n =>
      rw [packed_cons]
      simp only [digit, Nat.mul_zero, Nat.zero_add, Nat.pow_zero, Nat.div_one, Nat.mul_one,
        Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt (no_carry w z)]
  | succ i ih =>
    cases n with
    | zero => omega
    | succ n =>
      rw [digit_succ, packed_cons, Nat.add_mul_div_left _ _ (Nat.two_pow_pos _),
        Nat.div_eq_of_lt (no_carry w z), Nat.zero_add, ih n _ (by omega)]
      rw [Nat.mul_comm 2 w, digit_drop, digit_drop,
          show 2*i.succ = 2*i+2 by omega, show 2*i+2+1 = 2*i+1+2 by omega]

private def tally (x w i : Nat) :=
  ((List.range w).filter fun k => x.testBit (w*i+k)).length

private theorem tally_double (x w i : Nat) :
    tally x (2*w) i = tally x w (2*i) + tally x w (2*i+1) := by
  unfold tally
  rw [show 2*w*i=w*(2*i) by rw [Nat.mul_comm 2 w, Nat.mul_assoc]]
  rw [show w*(2*i+1)=w*(2*i)+w by rw [Nat.mul_add,Nat.mul_one]]
  rw [Nat.two_mul w, List.range_add, List.filter_append, List.length_append, List.filter_map,
      List.length_map]
  simp only [Function.comp_def, Nat.add_assoc]

private theorem digit_one (x i : Nat) :
    digit x 1 i = tally x 1 i := by
  unfold tally digit
  simp only [List.range_one, Nat.one_mul, Nat.pow_one, Nat.add_zero, List.filter_cons,
      Nat.testBit_eq_decide_div_mod_eq]
  rcases Nat.mod_two_eq_zero_or_one (x / 2^i) with h | h <;> simp [h]

private theorem lanes_spec (n x k i : Nat) (hi : i<n) :
    digit (lanes (2^k*n) x k) (2^k) i = tally x (2^k) i := by
  induction k generalizing n i with
  | zero => rw [lanes, Nat.pow_zero, digit_one]
  | succ k ih =>
    have hw : 2*2^k*n = 2^k*(2*n) := by
      rw [Nat.mul_comm 2 (2^k), Nat.mul_assoc]
    simp only [lanes, merge, radix_eq, Nat.shiftRight_eq_div_pow, Nat.pow_succ' (n:=k)]
    rw [lowMask_div]
    change digit (packed (2^k) n (lanes (2*2^k*n) x k)) (2*2^k) i = _
    rw [packed_digit _ _ _ _ hi, tally_double, hw, ih (2*n) (2*i) (by omega),
        ih (2*n) (2*i+1) (by omega)]

private theorem packed_bound (w n z : Nat) : packed w n z < 2^(2*w*n) := by
  induction n generalizing z with
  | zero => simp [packed, lowMask]
  | succ n ih =>
    rw [packed_cons, Nat.mul_succ (2*w), Nat.add_comm (2*w*n), Nat.pow_add]
    have h := Nat.mul_le_mul_left (2^(2*w)) (ih (z / 2^(2*w)))
    rw [Nat.mul_succ] at h
    have := no_carry w z
    omega

private theorem lanes_bound (n x k : Nat) :
    lanes (2^k.succ*n) x k.succ < 2^(2^k.succ*n) := by
  simp only [lanes, merge, radix_eq, Nat.shiftRight_eq_div_pow, Nat.pow_succ' (n:=k)]
  rw [lowMask_div]
  exact packed_bound (2^k) n (lanes (2*2^k*n) x k)

private theorem tally_shift (x w i : Nat) :
    tally (x / 2^w) w i = tally x w (i+1) := by
  unfold tally
  rw [Nat.mul_succ]
  simp only [Nat.testBit_div_two_pow, Nat.add_right_comm (w*i) w]

private theorem tally_peel (x w n : Nat) :
    tally x (w*n.succ) 0 = tally x w 0 + tally (x / 2^w) (w*n) 0 := by
  unfold tally
  simp only [Nat.mul_zero, Nat.zero_add]
  rw [Nat.mul_succ, Nat.add_comm (w*n), List.range_add, List.filter_append,
      List.length_append, List.filter_map, List.length_map]
  simp only [Function.comp_def, Nat.testBit_div_two_pow, Nat.add_comm]

private theorem mod_split (z w : Nat) :
    z % (2^w-1) = (z % 2^w + z / 2^w) % (2^w-1) := by
  have eq : 2^w * (z / 2^w) = z / 2^w + (2^w-1)*(z / 2^w) := by
    rw [Nat.add_comm (z / 2^w), ← Nat.succ_mul, show (2^w-1 : Nat).succ = 2^w by have := Nat.two_pow_pos w; omega]
  conv => lhs; rw [← Nat.mod_add_div z (2^w)]
  rw [eq, ← Nat.add_assoc, Nat.add_mul_mod_self_left]

private theorem horizontal (z x w n : Nat) (hz : z < 2^(w*n))
    (hf : ∀ i<n, digit z w i = tally x w i) :
    z % (2^w-1) = tally x (w*n) 0 % (2^w-1) := by
  induction n generalizing z x with
  | zero =>
    simp only [Nat.mul_zero, Nat.pow_zero] at hz
    simp [show z = 0 by omega, tally]
  | succ n ih =>
    have ht : z / 2^w < 2^(w*n) := by
      rw [Nat.div_lt_iff_lt_mul (Nat.two_pow_pos _), ← Nat.pow_add, ← Nat.mul_succ]
      exact hz
    have hs := ih (z / 2^w) (x / 2^w) ht (by
      intro i hi
      rw [tally_shift, ← digit_succ, hf (i+1) (by omega)])
    have hd := hf 0 (Nat.succ_pos _)
    simp only [digit, Nat.mul_zero, Nat.pow_zero, Nat.div_one] at hd
    rw [mod_split z w, hd, tally_peel, ← Nat.add_mod_mod, hs, Nat.add_mod_mod]

private theorem lanes_all (n x k : Nat) (h : 2^k.succ*n < 2^(2^k.succ)-1) :
    lanes (2^k.succ*n) x k.succ % (radix (2^k.succ) - 1) =
      ((List.range (2^k.succ*n)).filter fun i => x.testBit i).length := by
  rw [radix_eq, horizontal _ x _ _ (lanes_bound n x k) (lanes_spec n x k.succ)]
  unfold tally
  simp only [Nat.mul_zero, Nat.zero_add]
  apply Nat.mod_eq_of_lt
  apply Nat.lt_of_le_of_lt _ h
  simpa only [List.length_range] using
    (List.length_filter_le (fun i => x.testBit i) (List.range (2^k.succ*n)))

theorem population_eq (x : Nat) :
    population x = ((List.range 40320).filter fun k => x.testBit k).length :=
  lanes_all 2520 x 3 (by decide)

end TwoFlag.Chain.Census
