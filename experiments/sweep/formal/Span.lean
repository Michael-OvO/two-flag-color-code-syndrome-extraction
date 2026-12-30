import Std

/-!
Binary row span in odd ambient dimension, using only the Lean standard library.

The dimension bound removes two coordinates at a time. A nonzero orthogonal
row in odd length has two unequal bits. Add that row to make those bits
equal on every remaining input, then delete the pair. Orthogonality is
unchanged. Orthogonality to the removed row forces the two deleted bits to
vanish whenever all retained bits vanish, which preserves independence.
-/

namespace BinarySpan

def bitXor (p q : Bool) : Bool := if p then !q else q
local infixl:65 " ⊹ " => bitXor

theorem bitXor_eq_xor : ∀ a b : Bool, bitXor a b = Bool.xor a b := by decide

private theorem b_assoc : ∀ a b c : Bool, (a ⊹ b) ⊹ c = a ⊹ (b ⊹ c) := by decide
private theorem b_zero : ∀ a : Bool, a ⊹ false = a := by decide
private theorem b_diag : ∀ a : Bool, (a && a) = a := by decide
private theorem b_swap : ∀ a b c d : Bool,
    a ⊹ (b ⊹ (c ⊹ d)) = (a ⊹ c) ⊹ (b ⊹ d) := by decide
private theorem b_add : ∀ a b c d e : Bool,
    ((a ⊹ b) && c) ⊹ (d ⊹ e) = ((a && c) ⊹ d) ⊹ ((b && c) ⊹ e) := by decide

abbrev Word (α : Type) := α → Bool
abbrev Coeff := Nat → Bool

variable {α : Type}

def add (x y : Word α) : Word α := fun j => x j ⊹ y j

def dot : List α → Word α → Word α → Bool
  | [], _, _ => false
  | j :: js, x, y => (x j && y j) ⊹ dot js x y

theorem dot_cons (a : α) (xs : List α) (u v : Word α) :
    dot (a :: xs) u v = Bool.xor (u a && v a) (dot xs u v) :=
  bitXor_eq_xor _ _

private theorem dot_comm (xs : List α) (u v : Word α) : dot xs u v = dot xs v u := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [dot, ih, Bool.and_comm]

private theorem dot_zero (xs : List α) (u : Word α) (h : ∀ i ∈ xs, u i = false)
    (v : Word α) : dot xs u v = false := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    rw [dot, h x (by simp), ih (fun i hi => h i (by simp [hi]))]
    rfl

private theorem dot_add (xs : List α) (u v w : Word α) :
    dot xs (add u v) w = dot xs u w ⊹ dot xs v w := by
  induction xs with
  | nil => rfl
  | cons x xs ih =>
    simp only [dot, ih]
    exact b_add (u x) (v x) (w x) _ _

private theorem dot_append (xs ys : List α) (u v : Word α) :
    dot (xs ++ ys) u v = dot xs u v ⊹ dot ys u v := by
  induction xs with
  | nil => rfl
  | cons x xs ih => simp only [List.cons_append, dot, ih, b_assoc]

private theorem dot_puncture (a b : α) (s t : List α) (u v : Word α) :
    dot (a :: (s ++ b :: t)) u v =
      ((u a && v a) ⊹ (u b && v b)) ⊹ dot (s ++ t) u v := by
  simp only [dot, dot_append]
  exact b_swap _ _ _ _

private theorem odd_constant (n : Nat) (xs : List α) (h : xs.length = 2*n+1)
    (u : Word α) (b : Bool) (hc : ∀ i ∈ xs, u i = b) : dot xs u u = b := by
  induction n generalizing xs with
  | zero =>
    match xs with
    | [] => simp at h
    | [x] => rw [dot, dot, b_zero, b_diag, hc x (by simp)]
    | _ :: _ :: _ => simp at h
  | succ n ih =>
    match xs with
    | [] => simp at h
    | [_] => simp at h; omega
    | a :: d :: tail =>
      have ht : tail.length = 2*n+1 := by
        simp only [List.length_cons] at h
        omega
      rw [dot, dot, hc a (by simp), hc d (by simp), ih tail ht (fun i hi => hc i (by simp [hi]))]
      cases b <;> rfl

def Linear (F : Coeff → Word α) : Prop := ∀ a b, F (add a b) = add (F a) (F b)

def Independent (xs : List α) (k : Nat) (F : Coeff → Word α) : Prop :=
  ∀ c, (∀ i ∈ xs, F c i = false) → ∀ j, j < k → c j = false

def Isotropic (xs : List α) (F : Coeff → Word α) : Prop :=
  ∀ c d, dot xs (F c) (F d) = false

private def push (b : Bool) (c : Coeff) : Coeff
  | 0 => b
  | i+1 => c i

private def first : Coeff := push true (fun _ => false)

private theorem push_add (p q : Bool) (c d : Coeff) :
    push (p ⊹ q) (add c d) = add (push p c) (push q d) := by
  funext j
  cases j <;> rfl

private theorem push_toggle (c : Coeff) :
    push true c = add first (push false c) := by
  funext j
  cases j <;> rfl

private def lift (F : Coeff → Word α) (a b : α) (c : Coeff) :=
  let w := F (push false c)
  push (w a ⊹ w b) c

private theorem lift_add (F : Coeff → Word α) (lin : Linear F) (a b : α) (c d : Coeff) :
    lift F a b (add c d) = add (lift F a b c) (lift F a b d) := by
  have he : push false (add c d) = add (push false c) (push false d) :=
    push_add false false c d
  unfold lift
  simp only [he, lin _ _]
  rw [← push_add]
  congr 1
  exact (by decide : ∀ p q r s : Bool, (p ⊹ q) ⊹ (r ⊹ s) = (p ⊹ r) ⊹ (q ⊹ s))
    (F (push false c) a) (F (push false d) a) (F (push false c) b) (F (push false d) b)

private theorem lift_equal (F : Coeff → Word α) (lin : Linear F) (a b : α)
    (hd : F first a ≠ F first b) (c : Coeff) :
    F (lift F a b c) a = F (lift F a b c) b := by
  let w := F (push false c)
  change F (push (w a ⊹ w b) c) a = F (push (w a ⊹ w b) c) b
  cases h : w a ⊹ w b with
  | false =>
    exact (by decide : ∀ u v : Bool, u ⊹ v = false → u = v) (w a) (w b) h
  | true =>
    rw [push_toggle, lin _ _]
    exact (by decide : ∀ u v p q : Bool, u ≠ v → p ⊹ q = true → u ⊹ p = v ⊹ q)
      (F first a) (F first b) (w a) (w b) hd h

/-- A self-orthogonal linear family in odd length 2n+1 cannot have n+1 independent inputs. -/
theorem kernel (n : Nat) (xs : List α) (hlen : xs.length = 2*n+1)
    (F : Coeff → Word α) (lin : Linear F) (iso : Isotropic xs F) :
    ∃ c, (∀ i ∈ xs, F c i = false) ∧ ∃ j, j < n+1 ∧ c j = true := by
  induction n generalizing xs F with
  | zero =>
    refine ⟨first, ?_, 0, by omega, rfl⟩
    match xs with
    | [] => simp at hlen
    | [x] =>
      have he := iso first first
      rw [dot, dot, b_zero, b_diag] at he
      simpa using he
    | _ :: _ :: _ => simp at hlen
  | succ n ih =>
    cases xs with
    | nil => simp at hlen
    | cons a rest =>
      by_cases hd : ∃ b ∈ rest, F first a ≠ F first b
      · obtain ⟨b, hb, hne⟩ := hd
        obtain ⟨s, t, hst⟩ := List.append_of_mem hb
        subst rest
        have hlen' : (s ++ t).length = 2*n+1 := by
          simp at hlen ⊢
          omega
        let G (c : Coeff) := F (lift F a b c)
        have lin' : Linear G := by
          intro c d
          unfold G
          rw [lift_add F lin, lin _ _]
        have equal (c : Coeff) : G c a = G c b := lift_equal F lin a b hne c
        have iso' : Isotropic (s ++ t) G := by
          intro c d
          have h := iso (lift F a b c) (lift F a b d)
          change dot _ (G c) (G d) = false at h
          rw [dot_puncture, equal c, equal d] at h
          rw [(by decide : ∀ p q : Bool, (p ⊹ p) ⊹ q = q)] at h
          exact h
        obtain ⟨c, hz, j, hj, hc⟩ := ih (s ++ t) hlen' G lin' iso'
        refine ⟨lift F a b c, ?_, j+1, by omega, hc⟩
        have h := iso (lift F a b c) first
        change dot _ (G c) (F first) = false at h
        rw [dot_puncture, dot_zero _ _ hz, b_zero, equal c] at h
        have hzero : G c b = false :=
          (by decide : ∀ u v p : Bool,
            u ≠ v → ((p && u) ⊹ (p && v)) = false → p = false) _ _ _ hne h
        intro i hi
        change G c i = false
        simp only [List.mem_cons, List.mem_append] at hi
        rcases hi with rfl | hi | rfl | hi
        · exact (equal c).trans hzero
        · exact hz _ (List.mem_append.mpr (Or.inl hi))
        · exact hzero
        · exact hz _ (List.mem_append.mpr (Or.inr hi))
      · have hconst : ∀ i ∈ a :: rest, F first i = F first a := by
          intro i hi
          rcases List.mem_cons.mp hi with rfl | h
          · rfl
          · exact (Decidable.byContradiction (fun hn => hd ⟨i, h, hn⟩)).symm
        have ha := (odd_constant _ _ hlen _ _ hconst).symm.trans (iso first first)
        exact ⟨first, fun i hi => (hconst i hi).trans ha, 0, by omega, rfl⟩

private def extend (F : Coeff → Word α) (n : Nat) (z : Word α) (c : Coeff) :=
  add (F c) (fun i => c n && z i)

private theorem extend_linear (F : Coeff → Word α) (lin : Linear F)
    (n : Nat) (z : Word α) : Linear (extend F n z) := by
  intro c d
  unfold extend
  rw [lin _ _]
  funext i
  exact (by decide : ∀ a b p q r : Bool, (a ⊹ b) ⊹ ((p ⊹ q) && r) =
      (a ⊹ (p && r)) ⊹ (b ⊹ (q && r))) (F c i) (F d i) (c n) (d n) (z i)

private theorem dot_extend (xs : List α) (F : Coeff → Word α) (n : Nat)
    (z v : Word α) (c : Coeff) (hf : dot xs (F c) v = false)
    (hz : dot xs z v = false) : dot xs (extend F n z c) v = false := by
  rw [extend, dot_add, hf]
  cases c n with
  | false => exact dot_zero xs _ (fun _ _ => rfl) v
  | true => exact hz

/-- Any even vector orthogonal to the image of an independent n-row code
in 2n+1 positions belongs to the image. -/
theorem even_span (n : Nat) (xs : List α) (hlen : xs.length = 2*n+1)
    (F : Coeff → Word α) (lin : Linear F) (ind : Independent xs n F)
    (iso : Isotropic xs F) (z : Word α) (even : dot xs z z = false)
    (hz : ∀ c, dot xs (F c) z = false) :
    ∃ c, ∀ i ∈ xs, z i = F c i := by
  have iso' : Isotropic xs (extend F n z) := by
    intro c d
    apply dot_extend
    · rw [dot_comm]
      exact dot_extend _ _ _ _ _ _ (iso d c) ((dot_comm _ _ _).trans (hz c))
    · rw [dot_comm]
      exact dot_extend _ _ _ _ _ _ (hz d) even
  obtain ⟨c, hc, j, hj, hbit⟩ := kernel n xs hlen _ (extend_linear F lin n z) iso'
  cases he : c n with
  | false =>
    have zero : ∀ i ∈ xs, F c i = false := by
      intro i hi
      have h := hc i hi
      change F c i ⊹ (c n && z i) = false at h
      rw [he, (by decide : ∀ q : Bool, (false && q) = false), b_zero] at h
      exact h
    have hj0 : c j = false := by
      by_cases e : j = n
      · rw [e]; exact he
      · exact ind c zero j (by omega)
    exact Bool.noConfusion (hj0.symm.trans hbit)
  | true =>
    refine ⟨c, ?_⟩
    intro i hi
    have h := hc i hi
    change F c i ⊹ (c n && z i) = false at h
    rw [he, (by decide : ∀ q : Bool, (true && q) = q)] at h
    exact (by decide : ∀ p q : Bool, p ⊹ q = false → q = p) _ _ h

/-- The XOR of exactly those rows with index j < n for which c j is true. -/
def combine (rows : Nat → Word α) : Nat → Coeff → Word α
  | 0 => fun _ _ => false
  | n+1 => extend (combine rows n) n (rows n)

/-- Outside the range of rows already accumulated, no coefficient is used. -/
theorem combine_zero (rows : Nat → Word α) (c : Coeff) (i : α) :
    combine rows 0 c i = false := rfl

theorem combine_succ (rows : Nat → Word α) (n : Nat) (c : Coeff) (i : α) :
    combine rows (n+1) c i = Bool.xor (combine rows n c i) (c n && rows n i) :=
  bitXor_eq_xor _ _

theorem combine_linear (rows : Nat → Word α) (n : Nat) : Linear (combine rows n) := by
  induction n with
  | zero => intro a b; rfl
  | succ n ih => exact extend_linear _ ih _ _

theorem combine_dot (xs : List α) (rows : Nat → Word α) (n : Nat) (u : Word α)
    (orth : ∀ j, j < n → dot xs (rows j) u = false) (c : Coeff) :
    dot xs (combine rows n c) u = false := by
  induction n with
  | zero => exact dot_zero _ _ (fun _ _ => rfl) _
  | succ n ih =>
    exact dot_extend _ _ _ _ _ _ (ih (fun j hj => orth j (by omega))) (orth n (by omega))

private theorem dot_diag (xs : List α) (u : Word α) :
    dot xs u u = dot xs u (fun _ => true) := by
  induction xs with
  | nil => rfl
  | cons a xs ih =>
    rw [dot, dot, b_diag, (by decide : ∀ p : Bool, (p && true) = p), ih]

/-- For n independent, mutually and individually orthogonal binary rows
of length 2n+1, an odd word orthogonal to all rows equals the all-ones
word XOR a subset of the rows. Coordinates are listed in xs. Only row
indices below n and the first n coefficient bits are used. -/
theorem odd_span (n : Nat) (xs : List α) (hlen : xs.length = 2*n+1)
    (rows : Nat → Word α)
    (ind : Independent xs n (combine rows n))
    (pair : ∀ i, i < n → ∀ j, j < n → dot xs (rows i) (rows j) = false)
    (y : Word α) (odd : dot xs y y = true)
    (orth : ∀ i, i < n → dot xs (rows i) y = false) :
    ∃ c : Coeff, ∀ i ∈ xs, y i = !(combine rows n c i) := by
  let one : Word α := fun _ => true
  have oo : dot xs one one = true := odd_constant n xs hlen one true (fun _ _ => rfl)
  have yo : dot xs y one = true := (dot_diag xs y).symm.trans odd
  have even : dot xs (add one y) (add one y) = false := by
    rw [dot_diag]
    change dot xs (add one y) one = false
    rw [dot_add, oo, yo]
    rfl
  have iso : Isotropic xs (combine rows n) := by
    intro c d
    apply combine_dot
    intro i hi
    rw [dot_comm]
    exact combine_dot xs rows n (rows i) (fun j hj => pair j hj i hi) d
  have hz : ∀ c, dot xs (combine rows n c) (add one y) = false := by
    intro c
    apply combine_dot
    intro i hi
    have hrow : dot xs (rows i) one = false := (dot_diag _ _).symm.trans (pair i hi i hi)
    rw [dot_comm, dot_add, dot_comm xs one, dot_comm xs y, hrow, orth i hi]
    rfl
  obtain ⟨c, hc⟩ := even_span n xs hlen _ (combine_linear rows n) ind iso (add one y) even hz
  refine ⟨c, ?_⟩
  intro i hi
  rw [← hc i hi]
  exact (by decide : ∀ p : Bool, p = !(true ⊹ p)) (y i)

end BinarySpan
