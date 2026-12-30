import CensusCore

/-! Number the 8! orders by mixed-radix digits. On the time side
transpositions act on values, starting at n = 1 and ending at n = 7. -/
namespace TwoFlag.Chain.Census

def fact : Nat → Nat
  | 0 => 1
  | n+1 => fact n * (n+1)

def digit (n k : Nat) : Nat := k / fact n % (n+1)

def swapAt (a b v : Vertex) : Vertex :=
  if v = a then b else if v = b then a else v

theorem swap_twice (a b v : Vertex) : swapAt a b (swapAt a b v) = v := by
  by_cases ha : v = a <;> by_cases hb : v = b <;> simp [swapAt,ha,hb] <;> grind

def exchange (a b : Vertex) (o : Order) : Order where
  time v := swapAt a b (o.time v)
  label v := o.label (swapAt a b v)
  lt v := by simp only [swap_twice,o.lt]
  tl v := by simp only [o.tl,swap_twice]

def stage : Nat → Nat → Order
  | 0, _ => ⟨id,id,fun _ => rfl,fun _ => rfl⟩
  | n+1, k => exchange (vertex (n+1)) (vertex (digit (n+1) k)) (stage n k)

def unrank (k : Nat) : Order := stage 7 k

private theorem fact_pos (n : Nat) : 0 < fact n := by
  induction n with
  | zero => decide
  | succ n ih => exact Nat.mul_pos ih (Nat.succ_pos _)

theorem digit_le (n k : Nat) : digit n k ≤ n := Nat.le_of_lt_succ (Nat.mod_lt _ (Nat.succ_pos _))

private theorem time_inj (o : Order) {u v : Vertex} (h : o.time u = o.time v) : u = v := by
  simpa only [o.lt] using congrArg o.label h

theorem ext_time {p q : Order} (h : ∀ v, p.time v = q.time v) : p = q := by
  have ht := funext h
  have hl : p.label = q.label := by
    funext v
    apply time_inj p
    rw [p.tl,h,q.tl]
  cases p
  cases q
  simp_all

private theorem exchange_twice (a b : Vertex) (o : Order) :
    exchange a b (exchange a b o) = o := by
  apply ext_time
  intro v
  exact swap_twice a b (o.time v)

private theorem num_inj {u v : Vertex} (h : number u = number v) : u = v := by
  simpa only [vertex_number] using congrArg vertex h

/-- Stages up to n leave all larger labels untouched. -/
theorem stage_fixed (n k : Nat) (v : Vertex) (hv : n < number v) :
    (stage n k).time v = v := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have h8 := number_lt v
    have hd := digit_le (n+1) k
    have ha : v ≠ vertex (n+1) := by
      intro h
      have := congrArg number h
      rw [number_vertex (by omega)] at this
      omega
    have hb : v ≠ vertex (digit (n+1) k) := by
      intro h
      have := congrArg number h
      rw [number_vertex (by omega)] at this
      omega
    simp only [stage,exchange,ih (by omega),swapAt,if_neg ha,if_neg hb]

theorem stage_digit (n k : Nat) (hn : n+1 < 8) :
    number ((stage (n+1) k).time (vertex (n+1))) = digit (n+1) k := by
  have hv : n < number (vertex (n+1)) := by rw [number_vertex hn]; omega
  have hd := digit_le (n+1) k
  simp only [stage,exchange,stage_fixed n k _ hv,swapAt]
  exact number_vertex (by omega)

/-- Each time slot depends only on k modulo (n+1)!. -/
theorem stage_period {n i j : Nat} (h : i % fact (n+1) = j % fact (n+1)) :
    stage n i = stage n j := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [fact] at h
    have hlow := congrArg (fun x => x % fact (n+1)) h
    have htop := congrArg (fun x => x / fact (n+1)) h
    simp only [Nat.mod_mul_right_mod] at hlow
    simp only [Nat.mod_mul_right_div_self] at htop
    have hd : digit (n+1) i = digit (n+1) j := htop
    rw [stage,stage,ih hlow,hd]

private theorem expand_rank (n k : Nat) :
    k % fact (n+1) = k % fact n + fact n * digit n k := by
  rw [fact]
  have eq := Nat.mod_add_div (k % (fact n * (n+1))) (fact n)
  rw [Nat.mod_mul_right_mod,Nat.mod_mul_right_div_self] at eq
  exact eq.symm

/-- Recover each digit by reading the newest slot, then undo the
corresponding transposition to recover all lower digits. -/
private theorem stage_decode {n i j : Nat} (hn : n < 8) (h : stage n i = stage n j) :
    i % fact (n+1) = j % fact (n+1) := by
  induction n with
  | zero => simp [fact]; omega
  | succ n ih =>
    have hd : digit (n+1) i = digit (n+1) j := by
      rw [← stage_digit n i hn,← stage_digit n j hn,h]
    rw [stage,stage,hd] at h
    have he := congrArg (exchange (vertex (n+1)) (vertex (digit (n+1) j))) h
    rw [exchange_twice,exchange_twice] at he
    rw [expand_rank (n+1) i,expand_rank (n+1) j,ih (by omega) he,hd]

theorem unrank_inj {i j : Nat} (hi : i < 40320) (hj : j < 40320)
    (eq : unrank i = unrank j) : i = j := by
  have h := stage_decode (n := 7) (i := i) (j := j) (by decide) eq
  change i % 40320 = j % 40320 at h
  rwa [Nat.mod_eq_of_lt hi, Nat.mod_eq_of_lt hj] at h

private theorem image_le {n : Nat} (o : Order) (ho : ∀ v, n < number v → o.time v = v)
    (v : Vertex) (hv : number v ≤ n) : number (o.time v) ≤ n := by
  by_cases h : n < number (o.time v)
  · have he := time_inj o (ho (o.time v) h)
    rw [he]
    exact hv
  · omega

/-- For an arbitrary permutation fixing all slots above n, remove its
last transposition and recursively number what remains. -/
private theorem stage_complete (n : Nat) (hn : n < 8) (o : Order)
    (ho : ∀ v, n < number v → o.time v = v) :
    ∃ k, k < fact (n+1) ∧ stage n k = o := by
  induction n generalizing o with
  | zero =>
    refine ⟨0, fact_pos _, ext_time ?_⟩
    intro v
    change v = o.time v
    by_cases h : 0 < number v
    · exact (ho v h).symm
    · have hv := image_le o ho v (by omega)
      apply num_inj
      omega
  | succ n ih =>
    let u := vertex (n+1)
    let w := o.time u
    have hu : number u = n+1 := number_vertex hn
    have hw : number w ≤ n+1 := image_le o ho u (by omega)
    have hfix (v : Vertex) (hv : n < number v) : (exchange u w o).time v = v := by
      by_cases he : number v = n+1
      · have h := num_inj (he.trans hu.symm)
        subst v
        change swapAt u w w = u
        by_cases h : w = u <;> simp [swapAt,h]
      · have h1 : v ≠ u := fun h => he ((congrArg number h).trans hu)
        have h2 : v ≠ w := by
          intro h
          rw [h] at hv he
          omega
        simp only [exchange,ho v (by omega),swapAt,if_neg h1,if_neg h2]
    obtain ⟨k,hk,he⟩ := ih (by omega) (exchange u w o) hfix
    let t := k + fact (n+1) * number w
    have ht : t < fact (n+1+1) := by
      have h := Nat.mul_le_mul_left (fact (n+1)) (Nat.succ_le_succ hw)
      rw [Nat.mul_succ (fact (n+1)) (number w)] at h
      rw [fact]
      exact Nat.lt_of_lt_of_le (by unfold t; omega) h
    have hd : digit (n+1) t = number w := by
      unfold digit t
      rw [Nat.add_mul_div_left _ _ (fact_pos _), Nat.div_eq_of_lt hk, Nat.zero_add,
          Nat.mod_eq_of_lt (by omega)]
    have hlow : stage n t = stage n k :=
      stage_period (Nat.add_mul_mod_self_left _ _ _)
    refine ⟨t,ht,?_⟩
    rw [stage,hd,vertex_number,hlow,he]
    exact exchange_twice u w o

theorem unrank_surj (o : Order) : ∃ k, k < 40320 ∧ unrank k = o := by
  have h (v : Vertex) (hv : 7 < number v) : o.time v = v := by
    have := number_lt v
    omega
  exact stage_complete 7 (by decide) o h

end TwoFlag.Chain.Census
