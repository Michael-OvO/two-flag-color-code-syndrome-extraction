import Std

/-!
# Solving for spins by two row recurrences

All coordinates follow chain.tex. This proves the constructive core in
reconstruct.md. Inputs are square parity of the original vector and the
octagon parities after adding the recovered check rows. The geometric
fact that check-row additions preserve syndrome and total parity is
separate. There is no dimension or independence assumption.
-/

namespace TwoFlag.Recovery

abbrev Grid := Int → Int → Bool

/-- Original values on the four square vertices in UV, UW, WZ, VZ order. -/
structure Data where
  y₀ : Grid
  y₁ : Grid
  y₂ : Grid
  y₃ : Grid

abbrev even4 (a b c d : Bool) : Prop := Bool.xor a b = Bool.xor c d

def gap (y : Data) (a b : Int) : Bool := Bool.xor (y.y₀ a b) (y.y₁ a b)

/-- Starting with zero on B_s, follow the first i squares in row s. -/
def walkXor (g : Grid) (s : Int) : Nat → Bool
  | 0 => false
  | i+1 => Bool.xor (walkXor g s i) (g i (s - i))

/-- Normalize the entire row with its value at the virtual endpoint. -/
def line (g : Grid) (s : Int) (i : Nat) : Bool :=
  Bool.xor (if s % 2 = 0 then walkXor g s (s + 1).toNat else false) (walkXor g s i)

def base (g : Grid) (a b : Int) : Bool := line g (a + b + 1) (a + 1).toNat

private theorem xorTwo : ∀ a : Bool, Bool.xor a a = false := by decide

private theorem xorStep : ∀ a p q : Bool,
    Bool.xor (Bool.xor a p) (Bool.xor a (Bool.xor p q)) = q := by decide

theorem line_step (g : Grid) (s : Int) (i : Nat) :
    Bool.xor (line g s i) (line g s (i+1)) = g i (s - i) := by
  unfold line
  rw [show walkXor g s (i+1) = Bool.xor (walkXor g s i) (g i (s-i)) by rfl]
  exact xorStep _ _ _

theorem adjacent (g : Grid) {a : Int} (ha : 0 ≤ a) (b : Int) :
    Bool.xor (base g (a-1) b) (base g a (b-1)) = g a b := by
  unfold base
  rw [show a-1+b+1 = a+b by omega, show a-1+1 = a by omega,
      show a+(b-1)+1 = a+b by omega, show (a+1).toNat = a.toNat+1 by omega,
      line_step, show (a.toNat : Int) = a by omega, show a+b-a = b by omega]

theorem virtual_top (g : Grid) (s : Int) (h : s % 2 = 0) :
    base g s (-1) = false := by
  unfold base
  rw [show s + -1 + 1 = s by omega]
  unfold line
  rw [if_pos h, xorTwo]

theorem virtual_right (g : Grid) (s : Int) (h : s % 2 = 1) :
    base g (-1) s = false := by
  unfold base
  rw [show -1 + s + 1 = s by omega]
  unfold line
  rw [if_neg (by omega : s % 2 ≠ 0)]
  rfl

/-- The last octagon row is set using y₁, y₂ and the diagonal predecessor. -/
def spin (L : Int) (y : Data) (a b : Int) : Bool :=
  if 0 ≤ a ∧ 0 ≤ b ∧ a+b = L then
    Bool.xor (base (gap y) (a-1) (b-1)) (Bool.xor (y.y₁ a b) (y.y₂ a b))
  else if -1 ≤ a ∧ -1 ≤ b ∧ a+b < L then base (gap y) a b else false

def actual (L a b : Int) : Prop :=
  (0 ≤ a ∧ 0 ≤ b ∧ a+b ≤ L) ∨
  (b = -1 ∧ 0 ≤ a ∧ a ≤ L ∧ a % 2 = 1) ∨
  (a = -1 ∧ 0 ≤ b ∧ b ≤ L ∧ b % 2 = 0)

theorem virtual_zero (L : Int) (y : Data) (a b : Int) (h : ¬actual L a b) :
    spin L y a b = false := by
  unfold actual at h
  unfold spin
  split
  · exfalso
    omega
  · split
    · by_cases ha : a = -1
      · subst a
        exact virtual_right _ _ (by omega)
      · have hb : b = -1 := by omega
        subst b
        exact virtual_top _ _ (by omega)
    · rfl

private theorem before (L : Int) (y : Data) (a b : Int)
    (ha : -1 ≤ a) (hb : -1 ≤ b) (hr : a+b < L) :
    spin L y a b = base (gap y) a b := by
  unfold spin
  rw [if_neg (by omega), if_pos ⟨ha, hb, hr⟩]

def delta (L : Int) (y : Data) (a b : Int) : Bool :=
  Bool.xor (y.y₀ a b) (Bool.xor (spin L y a b) (spin L y (a-1) b))

/-- Residual of a single square site after the indicated check additions. -/
def residual (p u v s : Bool) : Bool := Bool.xor (Bool.xor p s) (Bool.xor u v)

def t (L : Int) (y : Data) (a b : Int) : Bool :=
  residual (y.y₂ a b) (spin L y a (b-1)) (spin L y (a-1) (b-1)) (delta L y a b)

private theorem cleanFirst : ∀ p q u v w : Bool,
    Bool.xor v w = Bool.xor p q →
    let s := Bool.xor p (Bool.xor u v)
    residual p u v s = false ∧ residual q u w s = false := by decide

private theorem cleanPair : ∀ p q v w z s : Bool,
    Bool.xor v w = Bool.xor p q →
    residual p w z s = residual q v z s := by decide

private theorem cleanEnd : ∀ p q r v w z : Bool,
    Bool.xor v w = Bool.xor p q →
    let u := Bool.xor z (Bool.xor q r)
    residual r w z (Bool.xor p (Bool.xor u v)) = false := by decide

private theorem neighbors (L : Int) (y : Data) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b ≤ L) :
    Bool.xor (spin L y (a-1) b) (spin L y a (b-1)) = gap y a b := by
  rw [before L y (a-1) b (by omega) (by omega) (by omega),
      before L y a (b-1) (by omega) (by omega) (by omega)]
  exact adjacent _ ha _

/-- The four residuals are 0,0,t,t, using just the original square parity. -/
theorem shape (L : Int) (y : Data) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b ≤ L)
    (h : even4 (y.y₀ a b) (y.y₁ a b) (y.y₂ a b) (y.y₃ a b)) :
    residual (y.y₀ a b) (spin L y a b) (spin L y (a-1) b) (delta L y a b) = false ∧
    residual (y.y₁ a b) (spin L y a b) (spin L y a (b-1)) (delta L y a b) = false ∧
    t L y a b = residual (y.y₃ a b) (spin L y (a-1) b) (spin L y (a-1) (b-1)) (delta L y a b) := by
  have e := neighbors L y a b ha hb hr
  unfold gap at e
  have f := cleanFirst _ _ (spin L y a b) _ _ e
  exact ⟨f.1, f.2, cleanPair _ _ _ _ _ _ (e.trans h)⟩

/-- The choice of the hypotenuse spins makes the last row of t vanish. -/
theorem last_zero (L : Int) (y : Data) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b = L) :
    t L y a b = false := by
  have e := neighbors L y a b ha hb (by omega)
  unfold gap at e
  unfold t delta
  rw [before L y (a-1) (b-1) (by omega) (by omega) (by omega)]
  have h : spin L y a b =
      Bool.xor (base (gap y) (a-1) (b-1)) (Bool.xor (y.y₁ a b) (y.y₂ a b)) := by
    unfold spin
    rw [if_pos ⟨ha, hb, hr⟩]
  rw [h]
  exact cleanEnd _ _ _ _ _ _ e

/-- Residual octagon parities after substituting the square shape 0,0,t,t.
    Here u and v are hypotenuse slots 2 and 3, and e is the last point. -/
structure Checks (L : Int) (r : Grid) (u v : Int → Bool) (e : Bool) : Prop where
  interior : ∀ a b : Int, 0 ≤ a → 0 ≤ b → a+b ≤ L-2 →
    even4 (r a (b+1)) (r (a+1) b) (r (a+1) (b+1)) (r (a+1) (b+1))
  right : ∀ s : Int, 0 ≤ s → s < L → s % 2 = 0 →
    even4 (r 0 s) false (r 0 (s+1)) (r 0 (s+1))
  top : ∀ s : Int, 0 ≤ s → s < L → s % 2 = 1 →
    even4 (r s 0) false (r (s+1) 0) (r (s+1) 0)
  hyp : ∀ a : Int, 0 ≤ a → a ≤ L → even4 false false (u a) (v a)
  penultimate : ∀ a : Int, 0 ≤ a → a < L →
    even4 (r a (L-a)) (r (a+1) (L-1-a)) (v a) (u (a+1))
  endRight : L % 2 = 0 → even4 (r 0 L) false e (u 0)
  endTop : L % 2 = 1 → even4 (r L 0) false (v L) e

private theorem leftCancel : ∀ a b c : Bool, even4 a b c c → a = b := by decide
private theorem rightCancel : ∀ a b c : Bool, even4 c c a b → a = b := by decide

variable {L : Int} {y : Data} {u v : Int → Bool} {e : Bool}

/-- The equalities on a fixed square row propagate between the two legs. -/
private theorem tWalk (c : Checks L (t L y) u v e) (s : Int) (hs : s < L)
    (i : Nat) (hi : (i : Int) ≤ s) :
    t L y i (s-i) = t L y 0 s := by
  induction i with
  | zero => simp
  | succ i ih =>
    have h := leftCancel _ _ _ (c.interior i (s-i-1) (by omega) (by omega) (by omega))
    rw [show s-i-1+1 = s-i by omega] at h
    rw [show s - ↑(i+1 : Nat) = s-i-1 by omega,
        show (↑(i+1 : Nat) : Int) = (i : Int)+1 by omega]
    exact h.symm.trans (ih (by omega))

theorem squares_zero (c : Checks L (t L y) u v e) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b ≤ L) : t L y a b = false := by
  by_cases h : a+b = L
  · exact last_zero L y a b ha hb h
  · have f := tWalk c (a+b) (by omega) a.toNat (by omega)
    rw [show (a.toNat : Int) = a by omega, show a+b-a = b by omega] at f
    by_cases hp : (a+b) % 2 = 0
    · exact f.trans (leftCancel _ _ _ (c.right (a+b) (by omega) (by omega) hp))
    · have g := tWalk c (a+b) (by omega) (a+b).toNat (by omega)
      rw [show ((a+b).toNat : Int) = a+b by omega, show a+b-(a+b) = 0 by omega] at g
      exact f.trans (g.symm.trans (leftCancel _ _ _ (c.top (a+b) (by omega) (by omega) (by omega))))

/-- Consecutive outer pairs meet in the check on the last full row. -/
private theorem outsideWalk (c : Checks L (t L y) u v e)
    (i : Nat) (hi : (i : Int) ≤ L) : u i = u 0 := by
  induction i with
  | zero => rfl
  | succ i ih =>
    have h := c.penultimate i (by omega) (by omega)
    rw [last_zero L y i (L-i) (by omega) (by omega) (by omega),
        last_zero L y ((i : Int)+1) (L-1-i) (by omega) (by omega) (by omega)] at h
    have h₁ := rightCancel _ _ _ (c.hyp i (by omega) (by omega))
    have h₂ := rightCancel _ _ _ h
    rw [show (↑(i+1 : Nat) : Int) = (i : Int)+1 by omega]
    exact h₂.symm.trans (h₁.symm.trans (ih (by omega)))

theorem outside_constant (c : Checks L (t L y) u v e) (a : Int)
    (ha : 0 ≤ a) (hr : a ≤ L) : u a = e ∧ v a = e := by
  have f := outsideWalk c a.toNat (by omega)
  rw [show (a.toNat : Int) = a by omega] at f
  have g : u 0 = e := by
    by_cases hp : L % 2 = 0
    · have h := c.endRight hp
      rw [last_zero L y 0 L (by omega) (by omega) (by omega)] at h
      exact (rightCancel _ _ _ h).symm
    · have h := c.endTop (by omega)
      rw [last_zero L y L 0 (by omega) (by omega) (by omega)] at h
      have j := outsideWalk c L.toNat (by omega)
      rw [show (L.toNat : Int) = L by omega] at j
      exact j.symm.trans ((rightCancel _ _ _ (c.hyp L (by omega) (by omega))).trans (rightCancel _ _ _ h))
  have ha' := f.trans g
  exact ⟨ha', (rightCancel _ _ _ (c.hyp a ha hr)).symm.trans ha'⟩

/-- XOR of the endpoint with the first n pairs on the hypotenuse. -/
def outerParity (u v : Int → Bool) (e : Bool) : Nat → Bool
  | 0 => e
  | n+1 => Bool.xor (outerParity u v e n) (Bool.xor (u n) (v n))

private theorem parityStep : ∀ p b : Bool, Bool.xor p (Bool.xor b b) = p := by decide

theorem parity_endpoint (c : Checks L (t L y) u v e)
    (n : Nat) (h : (n : Int) ≤ L+1) : outerParity u v e n = e := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have he := rightCancel _ _ _ (c.hyp n (by omega) (by omega))
    rw [outerParity, he, parityStep]
    exact ih (by omega)

/-- For odd residual parity, every nonsquare bit is one.
    The statement includes the single endpoint for each parity of L. -/
theorem odd_outside (c : Checks L (t L y) u v e) (hL : 0 ≤ L)
    (odd : outerParity u v e (L+1).toNat = true) :
    e = true ∧ ∀ a : Int, 0 ≤ a → a ≤ L → u a = true ∧ v a = true := by
  have he := (parity_endpoint c (L+1).toNat (by omega)).symm.trans odd
  refine ⟨he, ?_⟩
  intro a ha hr
  have h := outside_constant c a ha hr
  exact ⟨h.1.trans he, h.2.trans he⟩

private theorem solveSite : ∀ p a b s : Bool, residual p a b s = false →
    p = Bool.xor s (Bool.xor a b) := by decide

/-- Every square-site value is the recovered square bit XOR the two
    recovered octagon bits. The complementary outer statement is odd_outside. -/
theorem square_recovered (c : Checks L (t L y) u v e) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b ≤ L)
    (h : even4 (y.y₀ a b) (y.y₁ a b) (y.y₂ a b) (y.y₃ a b)) :
    let x := spin L y
    let s := delta L y a b
    y.y₀ a b = Bool.xor s (Bool.xor (x a b) (x (a-1) b)) ∧
    y.y₁ a b = Bool.xor s (Bool.xor (x a b) (x a (b-1))) ∧
    y.y₂ a b = Bool.xor s (Bool.xor (x a (b-1)) (x (a-1) (b-1))) ∧
    y.y₃ a b = Bool.xor s (Bool.xor (x (a-1) b) (x (a-1) (b-1))) := by
  have f := shape L y a b ha hb hr h
  have g := squares_zero c a b ha hb hr
  exact ⟨solveSite _ _ _ _ f.1, solveSite _ _ _ _ f.2.1,
         solveSite _ _ _ _ g, solveSite _ _ _ _ (f.2.2.symm.trans g)⟩

end TwoFlag.Recovery
