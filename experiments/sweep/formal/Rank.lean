import Std

/-!
# Triviality of binary row relations for triangular 4.8.8 patches

This is the row-independence part of the spin lemma in chain.tex.
The inputs are the square incidences and extension by zero on virtual
octagons. Only vertices on squares are needed. No assumption about
rank, kernel dimension or logical operators enters the proof.

The signed coordinates allow both kinds of legs and the virtual corner
(-1,-1). The depth L gives distance d = 2L + 3.
-/

namespace TwoFlag.Rank

abbrev Coeff := Int → Int → Bool

/-- Index range common to squares and to the octagons up to the hypotenuse. -/
def triangle (L a b : Int) : Prop := 0 ≤ a ∧ 0 ≤ b ∧ a + b ≤ L

/-- Full octagons, hypotenuse faces, odd top legs, and even right legs. -/
def actual (L a b : Int) : Prop :=
  triangle L a b ∨
  (b = -1 ∧ 0 ≤ a ∧ a ≤ L ∧ a % 2 = 1) ∨
  (a = -1 ∧ 0 ≤ b ∧ b ≤ L ∧ b % 2 = 0)

/-- Coordinates relative to the square centre convention in chain.tex. -/
def squareSite (a b u v : Int) : Prop :=
  (u + 10 * a = 5 ∧ v + 10 * b = 2) ∨
  (u + 10 * a = 2 ∧ v + 10 * b = 5) ∨
  (u + 10 * a = 5 ∧ v + 10 * b = 8) ∨
  (u + 10 * a = 8 ∧ v + 10 * b = 5)

def octagonSite (a b i u v : Int) : Prop :=
  (i = 0 ∧ u + 10 * a =  5 ∧ v + 10 * b =  2) ∨
  (i = 1 ∧ u + 10 * a =  2 ∧ v + 10 * b =  5) ∨
  (i = 2 ∧ u + 10 * a =  5 ∧ v + 10 * b = -2) ∨
  (i = 3 ∧ u + 10 * a = -2 ∧ v + 10 * b =  5) ∨
  (i = 4 ∧ u + 10 * a =  2 ∧ v + 10 * b = -5) ∨
  (i = 5 ∧ u + 10 * a = -5 ∧ v + 10 * b =  2) ∨
  (i = 6 ∧ u + 10 * a = -2 ∧ v + 10 * b = -5) ∨
  (i = 7 ∧ u + 10 * a = -5 ∧ v + 10 * b = -2)

/-- Which local indices remain after truncation of each actual face. -/
def kept (L a b i : Int) : Prop :=
  (triangle L a b ∧ (a + b < L ∨ i < 4)) ∨
  (b = -1 ∧ 0 ≤ a ∧ a ≤ L ∧ a % 2 = 1 ∧ (i = 2 ∨ i = 4 ∨ i = 6 ∨ i = 7)) ∨
  (a = -1 ∧ 0 ≤ b ∧ b ≤ L ∧ b % 2 = 0 ∧ (i = 3 ∨ i = 5 ∨ i = 6 ∨ i = 7))

/-- The vertex (u,v) belongs to a single square. Its two listed octagon
    slots contribute exactly when the corresponding octagon is actual. -/
def incidence (L a b u v a₁ b₁ i₁ a₂ b₂ i₂ : Int) : Prop :=
  ∀ c d, (squareSite c d u v ↔ c = a ∧ d = b) ∧
    ∀ i, (octagonSite c d i u v ↔
      (c = a₁ ∧ d = b₁ ∧ i = i₁) ∨ (c = a₂ ∧ d = b₂ ∧ i = i₂)) ∧
      (octagonSite c d i u v → (kept L c d i ↔ actual L c d))

private theorem paired {A B K R : Prop} (p : A ↔ B) (q : B → (K ↔ R)) :
    (A ↔ B) ∧ (A → (K ↔ R)) := ⟨p, fun h => q (p.mp h)⟩

/-- The four vertex pairs UV, UW, WZ and VZ, including boundary cases. -/
theorem square_incidence {L a b : Int} (h : triangle L a b) :
    incidence L a b (5 - 10*a) (2 - 10*b) a b 0 (a-1) b 5 ∧
    incidence L a b (2 - 10*a) (5 - 10*b) a b 1 a (b-1) 4 ∧
    incidence L a b (5 - 10*a) (8 - 10*b) a (b-1) 2 (a-1) (b-1) 7 ∧
    incidence L a b (8 - 10*a) (5 - 10*b) (a-1) b 3 (a-1) (b-1) 6 := by
  unfold triangle at h
  refine ⟨?_, ?_, ?_, ?_⟩
  all_goals
    intro c d
    constructor
    · unfold squareSite
      omega
    · intro i
      apply paired
      · constructor
        · rintro (p | p | p | p | p | p | p | p) <;> omega
        · rintro (⟨rfl, rfl, rfl⟩ | ⟨rfl, rfl, rfl⟩) <;> simp [octagonSite] <;> omega
      · rintro (⟨rfl, rfl, rfl⟩ | ⟨rfl, rfl, rfl⟩) <;> unfold kept actual triangle <;> omega

def virtualZero (L : Int) (x : Coeff) : Prop :=
  ∀ a b, ¬actual L a b → x a b = false

/-- At S(a,b) each adjacent octagon XOR equals the square coefficient.
    The cyclic order of pairs is UV, UW, WZ, VZ in the incidence list. -/
abbrev four (u v w z s : Bool) : Prop :=
  Bool.xor u v = s ∧ Bool.xor u w = s ∧ Bool.xor w z = s ∧ Bool.xor v z = s

def squareEquations (L : Int) (x square : Coeff) : Prop :=
  ∀ a b, triangle L a b →
    four (x a b) (x (a - 1) b) (x a (b - 1)) (x (a - 1) (b - 1)) (square a b)

/-- Boolean cancellation, checked over all five bits by kernel reduction. -/
theorem opposites : ∀ u v w z s : Bool, four u v w z s → v = w ∧ u = z := by
  decide

variable {L : Int} {x square : Coeff}

private theorem crossing (hs : squareEquations L x square) (a b : Int)
    (h : triangle L a b) :
    x (a - 1) b = x a (b - 1) ∧ x a b = x (a - 1) (b - 1) :=
  opposites _ _ _ _ _ (hs a b h)

/-- Walk i steps from B_s = (-1,s) across row s-1 using V = W.
    Step i uses square S(i,s-i). Step s+1 reaches A_s = (s,-1). -/
private theorem walk (hs : squareEquations L x square) (s : Int)
    (hsL : s ≤ L) (i : Nat) (hi : (i : Int) ≤ s + 1) :
    x ((i : Int) - 1) (s - i) = x (-1) s := by
  induction i with
  | zero => simp
  | succ i ih =>
    have e := (crossing hs i (s - i) (by unfold triangle; omega)).1
    rw [show (↑(i + 1 : Nat) : Int) - 1 = i by omega,
        show s - ↑(i + 1 : Nat) = s - i - 1 by omega]
    exact e.symm.trans (ih (by omega))

/-- Every incidence between the two legs belongs to this walk. -/
private theorem rowConstant (hs : squareEquations L x square) (a b : Int)
    (ha : -1 ≤ a) (hb : -1 ≤ b) (hr : a + b < L) :
    x a b = x (-1) (a + b + 1) := by
  have e := walk hs (a + b + 1) (by omega) (a + 1).toNat (by omega)
  rw [show ((a + 1).toNat : Int) - 1 = a by omega,
      show a + b + 1 - ((a + 1).toNat : Int) = b by omega] at e
  exact e

/-- A row before the hypotenuse vanishes because one endpoint is virtual.
    The statement includes the singleton corner row a+b = -2. -/
private theorem rowZero (hv : virtualZero L x) (hs : squareEquations L x square)
    (a b : Int) (ha : -1 ≤ a) (hb : -1 ≤ b) (hr : a + b < L) :
    x a b = false := by
  have e := rowConstant hs a b ha hb hr
  by_cases h : (a + b + 1) % 2 = 1
  · exact e.trans (hv _ _ (by unfold actual triangle; omega))
  · have top := rowConstant hs (a + b + 1) (-1) (by omega) (by omega) (by omega)
    rw [show a + b + 1 + -1 + 1 = a + b + 1 by omega] at top
    exact e.trans (top.symm.trans (hv _ _ (by unfold actual triangle; omega)))

/-- Any binary relation satisfying the square equations and virtual boundary
    convention has every octagon coefficient and every actual square
    coefficient zero. This holds for every depth, including L = 0. -/
theorem zero_relation (hv : virtualZero L x) (hs : squareEquations L x square) :
    (∀ a b, x a b = false) ∧
    (∀ a b, triangle L a b → square a b = false) := by
  have allOct : ∀ a b, x a b = false := by
    intro a b
    by_cases ht : triangle L a b
    · have e := (crossing hs a b ht).2
      unfold triangle at ht
      exact e.trans (rowZero hv hs (a - 1) (b - 1) (by omega) (by omega) (by omega))
    · by_cases ho : actual L a b
      · unfold actual at ho
        have legs := ho.resolve_left ht
        exact rowZero hv hs a b (by omega) (by omega) (by omega)
      · exact hv a b ho
  refine ⟨allOct, ?_⟩
  intro a b ht
  have e := (hs a b ht).1
  rw [allOct, allOct] at e
  exact e.symm

/-- Number of sites in n rows with successive lengths 1,...,n. -/
def triangular : Nat → Nat
  | 0 => 0
  | n + 1 => triangular n + (n + 1)

theorem twice_triangular (n : Nat) : 2 * triangular n = n * (n + 1) := by
  induction n with
  | zero => rfl
  | succ n ih =>
    change 2 * (triangular n + (n + 1)) = (n + 1) * (n + 1 + 1)
    rw [Nat.mul_succ (n + 1) (n + 1), Nat.succ_mul n (n + 1)]
    omega

/-- Each triangular index gives one square and one octagon.
    There is exactly one real leg per index 0 through L. -/
def rows (L : Nat) := 2 * triangular (L + 1) + (L + 1)

/-- Four disjoint sites per square, two more per hypotenuse face
    and one endpoint. This uses the incidence partition in chain.tex. -/
def qubits (L : Nat) := 4 * triangular (L + 1) + 2 * (L + 1) + 1

theorem count_identities (L : Nat) :
    qubits L = 2 * (L + 1) * (L + 2) + (2 * L + 3) ∧
    qubits L = 2 * rows L + 1 ∧ rows L = (qubits L - 1) / 2 := by
  have h : 2 * triangular (L + 1) = (L + 1) * (L + 2) := twice_triangular (L + 1)
  unfold qubits rows
  rw [Nat.mul_assoc 2 (L + 1) (L + 2)]
  omega

end TwoFlag.Rank
