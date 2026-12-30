import Std

/-!
The chains of the triangular 4.8.8 patch in chain.tex.
Rows and coordinates are signed, so the leg and its predecessor need no exceptions
for chain zero. The physical range of a chain i is 0 ≤ i ≤ L, i - 1 ≤ r ≤ L.
-/
namespace ChainGeometry

abbrev Face := Int × Int

def row (p : Face) : Int := p.1 + p.2
def k (p : Face) : Int := p.2 - p.1 + (1 - row p % 2)
def label (i : Int) : Int := if i % 2 = 0 then i + 1 else -i
def index (p : Face) : Int := if 0 < k p then k p - 1 else -k p

/-- Solving the row and k equations gives a = ⌊r/2⌋ - ⌊k/2⌋. -/
def face (i r : Int) : Face :=
  let a := r / 2 - label i / 2
  (a, r - a)

def nonleg (L : Int) (p : Face) : Prop :=
  0 ≤ p.1 ∧ 0 ≤ p.2 ∧ row p ≤ L

def realLeg (L : Int) (p : Face) : Prop :=
  (p.2 = -1 ∧ 0 ≤ p.1 ∧ p.1 ≤ L ∧ p.1 % 2 = 1) ∨
  (p.1 = -1 ∧ 0 ≤ p.2 ∧ p.2 ≤ L ∧ p.2 % 2 = 0)

theorem row_face (i r : Int) : row (face i r) = r := by
  simp only [row, face]
  omega

theorem k_face (i r : Int) : k (face i r) = label i := by
  unfold k
  rw [row_face]
  simp only [face, label]
  split <;> omega

theorem index_face {i : Int} (hi : 0 ≤ i) (r : Int) : index (face i r) = i := by
  unfold index
  rw [k_face]
  by_cases he : i % 2 = 0
  · rw [label, if_pos he, if_pos (by omega)]
    omega
  · rw [label, if_neg he, if_neg (by omega)]
    omega

theorem label_index (p : Face) : label (index p) = k p := by
  have hk : k p % 2 = 1 := by unfold k row; omega
  unfold label index
  by_cases h : 0 < k p
  · rw [if_pos h, if_pos (by omega)]
    omega
  · rw [if_neg h, if_neg (by omega)]
    omega

theorem face_index (p : Face) : face (index p) (row p) = p := by
  apply Prod.ext <;> simp only [face, label_index, k, row] <;> omega

/-- Two chains never reuse a face, including leg and predecessor rows. -/
theorem face_unique {i j r s : Int} (hi : 0 ≤ i) (hj : 0 ≤ j)
    (h : face i r = face j s) : i = j ∧ r = s := by
  have h₁ := congrArg index h
  have h₂ := congrArg row h
  rw [index_face hi, index_face hj] at h₁
  rw [row_face, row_face] at h₂
  exact ⟨h₁, h₂⟩

theorem nonleg_iff {i : Int} (hi : 0 ≤ i) (L r : Int) :
    nonleg L (face i r) ↔ i ≤ r ∧ r ≤ L := by
  unfold nonleg
  rw [row_face]
  simp only [face, label]
  split <;> omega

/-- For every nonleg face the unique chain has index (if k > 0 then k-1 else -k). -/
theorem coverage {L : Int} {p : Face} (hp : nonleg L p) :
    0 ≤ index p ∧ index p ≤ row p ∧ row p ≤ L ∧ face (index p) (row p) = p := by
  have hi : 0 ≤ index p := by unfold index; split <;> omega
  have h := (nonleg_iff hi L (row p)).mp (by rw [face_index]; exact hp)
  exact ⟨hi, h.1, h.2, face_index p⟩

theorem first (i : Int) :
    face i i = if i % 2 = 0 then (0, i) else (i, 0) := by
  by_cases he : i % 2 = 0 <;> apply Prod.ext <;> simp [face, label, he] <;> omega

theorem last {i L : Int} (hi : 0 ≤ i) (hL : i ≤ L) :
    nonleg L (face i L) ∧ row (face i L) = L :=
  ⟨(nonleg_iff hi L L).mpr ⟨hL, Int.le_refl _⟩, row_face _ _⟩

theorem leg (i : Int) :
    face i (i - 1) = if i % 2 = 0 then (-1, i) else (i, -1) := by
  by_cases he : i % 2 = 0 <;> apply Prod.ext <;> simp [face, label, he] <;> omega

theorem leg_iff (L i : Int) : realLeg L (face i (i - 1)) ↔ 0 ≤ i ∧ i ≤ L := by
  rw [leg]
  split <;> simp [realLeg] <;> omega

theorem leg_coverage {L : Int} {p : Face} (hp : realLeg L p) :
    0 ≤ index p ∧ index p ≤ L ∧ face (index p) (index p - 1) = p := by
  have hr : index p - 1 = row p := by
    simp only [realLeg, index, k, row] at *
    split <;> omega
  have h : face (index p) (index p - 1) = p := by rw [hr, face_index]
  have hh := (leg_iff L (index p)).mp (by rw [h]; exact hp)
  exact ⟨hh.1, hh.2, h⟩

theorem predecessor (i : Int) :
    face i (i - 2) = if i % 2 = 0 then (-1, i - 1) else (i - 1, -1) := by
  by_cases he : i % 2 = 0 <;> apply Prod.ext <;> simp [face, label, he] <;> omega

theorem predecessor_virtual (L i : Int) :
    ¬realLeg L (face i (i - 2)) ∧ ¬nonleg L (face i (i - 2)) := by
  rw [predecessor]
  split <;> simp only [realLeg, nonleg] <;> omega

/-- Also covers the virtual predecessor to leg and leg to first nonleg steps. -/
theorem step (i r : Int) : face i (r + 1) =
    if r % 2 = 0 then ((face i r).1, (face i r).2 + 1)
    else ((face i r).1 + 1, (face i r).2) := by
  split <;> apply Prod.ext <;> simp only [face] <;> omega

theorem two_steps (i r : Int) :
    face i (r + 2) = ((face i r).1 + 1, (face i r).2 + 1) := by
  apply Prod.ext <;> simp only [face] <;> omega

/-- The southwest square of the last face before row L is outside the patch.
    At each earlier source it is the northeast square two rows later. -/
theorem southwest {L i r : Int} (hi : 0 ≤ i) (hr : i - 2 ≤ r) :
    nonleg L ((face i r).1 + 1, (face i r).2 + 1) ↔ r + 2 ≤ L := by
  rw [← two_steps, nonleg_iff hi]
  omega

/- The two qubits on each step, in the order of the incidence table.
   For the predecessor edge only the second qubit is selected. -/
def offset : Nat → Face
  | 0 => (5, 2) | 1 => (2, 5) | 2 => (5, -2) | 3 => (-2, 5)
  | 4 => (2, -5) | 5 => (-5, 2) | 6 => (-2, -5) | 7 => (-5, -2)
  | _ => (0, 0)

def site (p : Face) (m : Nat) : Face :=
  ((offset m).1 - 10 * p.1, (offset m).2 - 10 * p.2)

def outgoing (r : Int) (second : Bool) : Nat :=
  if r % 2 = 0 then (if second then 6 else 4) else (if second then 7 else 5)

def incoming (r : Int) (second : Bool) : Nat :=
  if r % 2 = 0 then (if second then 3 else 1) else (if second then 2 else 0)

def qubit (i r : Int) (second : Bool) : Face :=
  site (face i (r + 1)) (incoming r second)

def selected (L i r : Int) (second : Bool) : Prop :=
  0 ≤ i ∧ i ≤ L ∧ i - 2 ≤ r ∧ r < L ∧ (r = i - 2 → second = true)

theorem shared (i r : Int) (second : Bool) :
    qubit i r second = site (face i r) (outgoing r second) := by
  unfold qubit
  rw [step]
  cases second <;> by_cases he : r % 2 = 0 <;>
    simp [incoming, outgoing, site, offset, he] <;> omega

/-- A selected qubit is present on the destination face. Either it belongs to
    a nonleg slot 0..3 or it is a retained leg slot 2 (top) or 3 (right). -/
theorem physical {L i r : Int} {second : Bool} (h : selected L i r second) :
    (nonleg L (face i (r+1)) ∧ incoming r second < 4) ∨
    (realLeg L (face i (r+1)) ∧
      ((face i (r+1) = (i,-1) ∧ incoming r second = 2) ∨
       (face i (r+1) = (-1,i) ∧ incoming r second = 3))) := by
  obtain ⟨hi, hL, h₁, h₂, hs⟩ := h
  by_cases hp : r = i - 2
  · right
    rw [hs hp, show r+1 = i-1 by omega, leg_iff, leg]
    have hr : r % 2 = i % 2 := by omega
    by_cases he : i % 2 = 0 <;> simp [incoming, hr, he] <;> omega
  · left
    rw [nonleg_iff hi]
    cases second <;> by_cases he : r % 2 = 0 <;> simp [incoming, he] <;> omega

/-- The source is a full octagon, a leg retaining exactly the needed outgoing
    pair, or the virtual predecessor contributing only the second qubit. -/
theorem source {L i r : Int} {second : Bool} (h : selected L i r second) :
    nonleg (L - 1) (face i r) ∨
    (realLeg L (face i r) ∧
      ((face i r = (i,-1) ∧ (outgoing r second = 4 ∨ outgoing r second = 6)) ∨
       (face i r = (-1,i) ∧ (outgoing r second = 5 ∨ outgoing r second = 7)))) ∨
    (r = i - 2 ∧ second = true) := by
  obtain ⟨hi, hL, h₁, h₂, hs⟩ := h
  by_cases hp : r = i - 2
  · exact .inr (.inr ⟨hp, hs hp⟩)
  by_cases hl : r = i - 1
  · right; left
    rw [hl, leg_iff, leg]
    cases second <;> by_cases he : i % 2 = 0 <;>
      by_cases hr : (i - 1) % 2 = 0 <;> simp [outgoing, he, hr] <;> omega
  · left
    rw [nonleg_iff hi]
    omega

/-- Each incoming slot has a different residue modulo 10 in the infinite tiling.
    Equality of qubit coordinates therefore recovers the destination and slot. -/
private theorem site_unique {p q : Face} {m n : Nat} (hm : m < 4) (hn : n < 4)
    (h : site p m = site q n) : p = q ∧ m = n := by
  rcases p with ⟨a,b⟩
  rcases q with ⟨c,d⟩
  have hm' : m = 0 ∨ m = 1 ∨ m = 2 ∨ m = 3 := by omega
  have hn' : n = 0 ∨ n = 1 ∨ n = 2 ∨ n = 3 := by omega
  rcases hm' with rfl | rfl | rfl | rfl <;>
    rcases hn' with rfl | rfl | rfl | rfl <;> simp [site, offset] at h ⊢ <;> omega

theorem qubit_unique {i j r s : Int} {u v : Bool} (hi : 0 ≤ i) (hj : 0 ≤ j)
    (h : qubit i r u = qubit j s v) : i = j ∧ r = s ∧ u = v := by
  have bound (t : Int) (w : Bool) : incoming t w < 4 := by
    unfold incoming
    split <;> split <;> omega
  obtain ⟨hp, hm⟩ := site_unique (bound r u) (bound s v) h
  obtain ⟨hij, hrs⟩ := face_unique hi hj hp
  have hr : r = s := by omega
  refine ⟨hij, hr, ?_⟩
  subst s
  cases u <;> cases v <;> by_cases he : r % 2 = 0 <;> simp [incoming, he] at hm ⊢

end ChainGeometry
