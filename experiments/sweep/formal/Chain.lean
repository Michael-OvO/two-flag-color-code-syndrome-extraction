/-
  Lower bound for a patch in the chain coordinates of chain.tex.
  The steps connecting vertex coordinates, syndromes and this representation
  are described separately. Only the Lean standard library is used.
-/
import Std

namespace TwoFlag.Chain

def bit (x : Bool) : Int := if x then 1 else 0

theorem bit_not (x : Bool) : bit (!x) = 1 - bit x := by cases x <;> decide
theorem bit_nonneg (x : Bool) : 0 ≤ bit x := by cases x <;> decide
theorem bit_le_one (x : Bool) : bit x ≤ 1 := by cases x <;> decide
theorem bit_low {x : Bool} (h : 2 * bit x < 2) : x = false := by
  cases x <;> simp [bit] at *

-- Bits in slots j are indexed by physical slot j XOR row parity.
structure Mask where
  v0 : Bool
  v1 : Bool
  v2 : Bool
  v3 : Bool
  v4 : Bool
  v5 : Bool
  v6 : Bool
  v7 : Bool

def Mask.flip (v : Mask) : Mask :=
  ⟨!v.v0, !v.v1, !v.v2, !v.v3, !v.v4, !v.v5, !v.v6, !v.v7⟩

def Mask.weight (v : Mask) : Int :=
  bit v.v0 + bit v.v1 + bit v.v2 + bit v.v3 +
  bit v.v4 + bit v.v5 + bit v.v6 + bit v.v7

inductive Slot | zero | one | two | four | last

-- The shape contains 3 and 5, also 7 if n and 6 otherwise, and one slot
-- from the remaining five. The opposite sign scores its complement.
def extra (v : Mask) (n : Bool) : Slot → Bool
  | .zero => v.v0
  | .one  => v.v1
  | .two  => v.v2
  | .four => v.v4
  | .last => if n then v.v6 else v.v7

def score (v : Mask) (n : Bool) (i : Slot) : Int :=
  2 * (bit v.v3 + bit v.v5 + bit (if n then v.v7 else v.v6) +
       bit (extra v n i)) - v.weight

def Pays (v : Mask) (cost : Int) (lastRow : Bool) : Prop :=
  ∀ (n : Bool), (lastRow = true → n = true) → ∀ i : Slot,
    -cost ≤ score v n i ∧ score v n i ≤ cost

theorem score_flip (v : Mask) (n : Bool) (i : Slot) :
    score v.flip n i = -score v n i := by
  cases n <;> cases i <;>
    simp only [score, Mask.flip, Mask.weight, extra, bit_not, if_true,
               Bool.false_eq_true, if_false] <;> omega

-- A full face. Its southwest square value n is 1 if that square is absent.
structure Block where
  error : Mask
  spin : Bool
  lastRow : Bool
  n : Bool
  cost : Int
  edge : lastRow = true → n = true


def Block.good (f : Block) : Prop := Pays f.error f.cost f.lastRow

def Block.v (f : Block) : Mask := if f.spin then f.error.flip else f.error

theorem local_score (f : Block) (good : f.good) (i : Slot) : score f.v f.n i ≤ f.cost := by
  have h := good f.n f.edge i
  unfold Block.v
  split
  · rw [score_flip]; omega
  · exact h.2

def adjust (m x : Bool) : Bool := if m then x else !x

def signed (v : Mask) (m n : Bool) : Int :=
  bit (adjust m v.v0) - bit (adjust m v.v1) + bit v.v2 - bit v.v3 +
  bit v.v4 - bit v.v5 + bit (adjust n v.v6) - bit (adjust n v.v7)

theorem signed_score (v : Mask) (m n : Bool) :
    signed v m n = -score v n (if m then .one else .zero) := by
  cases m <;> cases n <;>
    simp only [signed, adjust, score, Mask.weight, extra, bit_not, if_true,
               Bool.false_eq_true, if_false] <;> omega

def residual (f : Block) (m : Bool) : Int := f.cost + signed f.v m f.n

theorem residual_nonneg (f : Block) (good : f.good) (m : Bool) : 0 ≤ residual f m := by
  unfold residual
  rw [signed_score]
  have := local_score f good (if m then .one else .zero)
  omega

theorem signal (f : Block) (good : f.good) (ha : adjust false f.v.v0 = true)
    (cheap : residual f false < 2) :
    f.v.v2 = false ∧ f.v.v4 = false ∧ (f.n = true → f.v.v6 = false) := by
  have h0 : f.v.v0 = false := by simpa [adjust] using ha
  have h (i : Slot) : extra f.v f.n i = false := by
    have le := local_score f good i
    have diff : score f.v f.n i =
        score f.v f.n .zero + 2 * bit (extra f.v f.n i) := by
      simp only [score, extra, h0, show bit false = 0 by rfl]
      omega
    have r : residual f false = f.cost - score f.v f.n .zero := by
      unfold residual
      rw [signed_score]
      simp [Int.sub_eq_add_neg]
    exact bit_low (by omega)
  refine ⟨h .two, h .four, ?_⟩
  intro hn
  simpa [extra, hn] using h .last

-- The unnormalized physical qubit has even-index and odd-index z bits.
-- After paying their signed difference, the remaining term is a penalty.
def penalty (e o : Bool) : Int := 2 * bit (o && !e)

theorem vertex_price (e o : Bool) :
    bit (e ^^ o) = bit e - bit o + penalty e o := by
  cases e <;> cases o <;> decide

-- Normalizing z by the row parity gives !p on the odd endpoint and a on
-- the even endpoint, or vice versa. The same penalty works in both cases.
def miss (p a : Bool) : Int := 2 * bit (!p && !a)

theorem normalized_price (p a : Bool) :
    penalty a (!p) = miss p a ∧ penalty p (!a) = miss p a := by
  cases p <;> cases a <;> decide

theorem miss_nonneg (p a : Bool) : 0 ≤ miss p a := by
  cases p <;> cases a <;> decide

theorem miss_low {p a : Bool} (hp : p = false) (h : miss p a < 2) : a = true := by
  cases a <;> simp [miss, hp, bit] at *

-- Input to a face. The two square values slide one step on each transition.
structure State where
  m : Bool
  nextM : Bool
  p : Bool
  q : Bool

def obligated (s : State) : Prop :=
  s.m = false ∧ s.p = false ∧ (s.nextM = true → s.q = false)

instance (s : State) : Decidable (obligated s) := by unfold obligated; infer_instance

def due (s : State) : Int := if obligated s then 2 else 0

theorem due_nonneg (s : State) : 0 ≤ due s := by unfold due; split <;> decide

def step (s : State) (f : Block) : State :=
  ⟨s.nextM, f.n, f.v.v4, adjust f.n f.v.v6⟩

def charge (s : State) (f : Block) : Int :=
  residual f s.m + miss s.p (adjust s.m f.v.v0) + miss s.q f.v.v2

theorem transfer (s : State) (f : Block) (good : f.good) :
    due s ≤ charge s f + due (step s f) := by
  have r := residual_nonneg f good s.m
  have p := miss_nonneg s.p (adjust s.m f.v.v0)
  have q := miss_nonneg s.q f.v.v2
  have h := due_nonneg (step s f)
  unfold charge
  by_cases hs : obligated s
  · rw [show due s = 2 by simp [due, hs]]
    by_cases hcheap : residual f s.m + miss s.p (adjust s.m f.v.v0) + miss s.q f.v.v2 < 2
    · have ha := miss_low hs.2.1 (show miss s.p (adjust s.m f.v.v0) < 2 by omega)
      have hr : residual f s.m < 2 := by omega
      rw [hs.1] at ha hr
      obtain ⟨b, u, v⟩ := signal f good ha hr
      have hnext : s.nextM = false := by
        cases hn : s.nextM
        · rfl
        · have bad := miss_low (hs.2.2 hn) (show miss s.q f.v.v2 < 2 by omega)
          simp [b] at bad
      have hsucc : obligated (step s f) := by
        refine ⟨hnext, u, ?_⟩
        intro hn
        change f.n = true at hn
        simp [step, adjust, hn, v hn]
      rw [show due (step s f) = 2 by simp [due, hsucc]]
      omega
    · omega
  · rw [show due s = 0 by simp [due, hs]]
    omega

def start (x m n : Bool) : State := ⟨m, n, x, adjust n x⟩
def initial (x m : Bool) : Int := 2 * bit x + miss x (!m)
def terminal (s : State) (x : Bool) : Int := miss s.p (adjust s.m x) + miss s.q x

theorem entry (x m n : Bool) : 2 ≤ initial x m + due (start x m n) := by
  cases x <;> cases m <;> cases n <;> decide

theorem exit_bound (s : State) (x : Bool) (hn : s.nextM = true) :
    due s ≤ terminal s x := by
  obtain ⟨m, n, p, q⟩ := s
  change n = true at hn
  subst n
  cases m <;> cases p <;> cases q <;> cases x <;> decide

def run (s : State) (fs : List Block) (x : Bool) : Int :=
  match fs with
  | [] => terminal s x
  | f :: rest => charge s f + run (step s f) rest x

theorem chain_tail (fs : List Block) (s : State) (x : Bool)
    (good : ∀ f ∈ fs, Block.good f)
    (endSquare : (fs.foldl step s).nextM = true) : due s ≤ run s fs x := by
  induction fs generalizing s with
  | nil => exact exit_bound s x endSquare
  | cons f tail ih =>
    have h := ih (step s f) (fun g hg => good g (List.mem_cons_of_mem _ hg)) endSquare
    have t := transfer s f (good f (by simp))
    rw [run]
    omega

structure Path where
  leg : Bool
  m : Bool
  n : Bool
  blocks : List Block
  hyp : Bool
  endSquare : (blocks.foldl step (start leg m n)).nextM = true

def Path.energy (p : Path) : Int :=
  initial p.leg p.m + run (start p.leg p.m p.n) p.blocks p.hyp

def Path.good (p : Path) : Prop := ∀ f ∈ p.blocks, Block.good f

theorem path_bound (p : Path) (good : p.good) : 2 ≤ p.energy := by
  have h := chain_tail p.blocks (start p.leg p.m p.n) p.hyp good p.endSquare
  have e := entry p.leg p.m p.n
  unfold Path.energy
  omega

-- One unit from the outer corner, one path per leg and all unused penalties.
def energy (paths : List Path) (rest : List (Bool × Bool)) : Int :=
  1 + (paths.map Path.energy).sum + (rest.map fun q => penalty q.1 q.2).sum

theorem path_sum (ps : List Path) (good : ∀ p ∈ ps, Path.good p) : 2 * (ps.length : Int) ≤ (ps.map Path.energy).sum := by
  induction ps with
  | nil => simp
  | cons p ps ih =>
    have := path_bound p (good p (by simp))
    specialize ih (fun q hq => good q (List.mem_cons_of_mem _ hq))
    simp only [List.map_cons, List.sum_cons, List.length_cons, Int.natCast_add, Int.natCast_one]
    omega

theorem all_lengths (L : Nat) (ps : List Path) (rest : List (Bool × Bool))
    (good : ∀ p ∈ ps, Path.good p)
    (legs : ps.length = L + 1) : 2 * (L : Int) + 3 ≤ energy ps rest := by
  have hn : 0 ≤ (rest.map fun q => penalty q.1 q.2).sum := by
    induction rest with
    | nil => simp
    | cons p rest ih =>
      have h := bit_nonneg (p.2 && !p.1)
      simp only [List.map_cons, List.sum_cons, penalty] at *
      omega
  have h := path_sum ps good
  unfold energy
  omega

#print axioms all_lengths
end TwoFlag.Chain
