/-
  Express the bound as the weight of physical errors, with no hypotheses
  about the signs or sums of per-face costs. A physical site joins two
  octagon slots. Off-path slots may be paired in an arbitrary permutation.
-/
import Chain

namespace TwoFlag.Chain

abbrev Pair := Bool × Bool

-- A vertex lies in two octagons. Exactly one slot uses the square adjustment.
-- Here u and v already include the octagon spins and any local errors.
def agree (a b : Bool) : Int := bit (a == b)

theorem physical_weight (u v delta : Bool) :
    bit (delta ^^ u ^^ v) = agree (adjust delta u) v ∧
    bit (delta ^^ u ^^ v) = agree u (adjust delta v) := by
  cases u <;> cases v <;> cases delta <;> decide

theorem along (a b : Bool) :
    agree a b + 1 = bit a + bit b + miss a b := by
  cases a <;> cases b <;> decide

theorem across (a b : Bool) : 1 ≤ agree a b + bit a + bit b := by
  cases a <;> cases b <;> decide

def ones (bs : List Bool) : Int := (bs.map bit).sum
def weight (ps : List Pair) : Int := (ps.map fun (a,b) => agree a b).sum
def ends (ps : List Pair) : List Bool := ps.flatMap fun (a,b) => [a,b]

theorem ones_cons (a : Bool) (bs : List Bool) : ones (a :: bs) = bit a + ones bs := by
  simp [ones]

theorem ones_append (as bs : List Bool) : ones (as ++ bs) = ones as + ones bs := by
  induction as with
  | nil => simp [ones]
  | cons a tail ih =>
    rw [List.cons_append, ones_cons, ih, ones_cons, Int.add_assoc]

theorem ones_perm {as bs : List Bool} (h : as.Perm bs) : ones as = ones bs := by
  induction h with
  | nil => rfl
  | cons _ _ ih => rw [ones_cons, ones_cons, ih]
  | swap => simp only [ones_cons]; omega
  | trans _ _ ih₁ ih₂ => exact ih₁.trans ih₂

theorem weight_cons (a b : Bool) (es : List Pair) :
    weight ((a,b) :: es) = agree a b + weight es := by simp [weight]
theorem ends_cons (a b : Bool) (es : List Pair) :
    ends ((a,b) :: es) = a :: b :: ends es := by simp [ends]

theorem off_bound (es : List Pair) :
    (es.length : Int) ≤ weight es + ones (ends es) ∧ (ends es).length = 2 * es.length := by
  induction es with
  | nil => simp [ends, weight, ones]
  | cons e es ih =>
    obtain ⟨a,b⟩ := e
    have := across a b
    simp only [weight_cons, ends_cons, ones_cons, List.length_cons]
    omega

-- Group incidences by the chain supplying them. 'free' holds the
-- off-chain bits, with the constant virtual zeros supplied separately.
structure Data where
  linked : List Pair
  free : List Bool
  paid : Int

def Data.raw (d : Data) : Int := weight d.linked + d.paid
def Data.net (d : Data) : Int := d.raw + d.linked.length - ones d.free

def trace (s : State) (fs : List Block) (hyp : Bool) : Data :=
  match fs with
  | [] => ⟨[(s.p, adjust s.m hyp), (s.q, hyp)], [adjust s.m hyp, hyp], 0⟩
  | f :: tail =>
    let d := trace (step s f) tail hyp
    ⟨(s.p, adjust s.m f.v.v0) :: (s.q, f.v.v2) :: d.linked,
     adjust s.m f.v.v1 :: f.v.v3 :: f.v.v5 :: adjust f.n f.v.v7 :: d.free,
     f.cost + d.paid⟩

theorem trace_eq (s : State) (fs : List Block) (hyp : Bool) :
    (trace s fs hyp).net = bit s.p + bit s.q + run s fs hyp ∧
    (trace s fs hyp).free.length + 2 = 2 * (trace s fs hyp).linked.length := by
  induction fs generalizing s with
  | nil =>
    have hp := along s.p (adjust s.m hyp)
    have hq := along s.q hyp
    simp only [trace, Data.net, Data.raw, weight_cons, ones_cons, run,
               terminal, List.length_cons, List.length_nil]
    rw [show weight [] = 0 by rfl, show ones [] = 0 by rfl]
    exact ⟨by omega, trivial⟩
  | cons f fs ih =>
    obtain ⟨eq, len⟩ := ih (step s f)
    have hp := along s.p (adjust s.m f.v.v0)
    have hq := along s.q f.v.v2
    simp only [Data.net, Data.raw, step] at eq len
    simp only [trace, Data.net, Data.raw, weight_cons, ones_cons, run, charge,
               residual, signed, step, List.length_cons]
    omega

def Path.data (p : Path) : Data :=
  let d := trace (start p.leg p.m p.n) p.blocks p.hyp
  ⟨(!p.m, p.leg) :: d.linked, (!p.m) :: adjust p.n p.leg :: d.free, d.paid⟩

theorem regroup (p : Path) :
    p.data.net = p.energy ∧ p.data.free.length + 2 = 2 * p.data.linked.length := by
  have hm := along (!p.m) p.leg
  rw [show miss (!p.m) p.leg = miss p.leg (!p.m) by simp [miss, Bool.and_comm]] at hm
  obtain ⟨he, hl⟩ := trace_eq (start p.leg p.m p.n) p.blocks p.hyp
  simp only [Data.net, Data.raw, start] at he hl
  simp only [Path.data, Data.net, Data.raw, Path.energy, initial, start,
             weight_cons, ones_cons, List.length_cons]
  omega

def onCost (ps : List Path) : Int := (ps.map fun p => p.data.raw).sum
def loose (ps : List Path) : List Bool := ps.flatMap fun p => p.data.free
def onCount (ps : List Path) : Nat := (ps.map fun p => p.data.linked.length).sum

theorem combine (ps : List Path) (good : ∀ p ∈ ps, Path.good p) :
    2 * (ps.length : Int) ≤ onCost ps + onCount ps - ones (loose ps) ∧
    (loose ps).length + 2 * ps.length = 2 * onCount ps := by
  induction ps with
  | nil => simp [onCost, loose, onCount, ones]
  | cons p ps ih =>
    have h := path_bound p (good p (by simp))
    specialize ih (fun q hq => good q (List.mem_cons_of_mem _ hq))
    obtain ⟨e, n⟩ := regroup p
    unfold Data.net at e
    have ho : ones (p.data.free ++ loose ps) = ones p.data.free + ones (loose ps) := by
      exact ones_append _ _
    rw [show onCost (p::ps) = p.data.raw + onCost ps by simp [onCost],
        show onCount (p::ps) = p.data.linked.length + onCount ps by simp [onCount],
        show loose (p::ps) = p.data.free ++ loose ps by simp [loose],
        ho, List.length_append, List.length_cons]
    omega

theorem zero_count (n : Nat) : ones (List.replicate n false) = 0 := by
  induction n with
  | zero => rfl
  | succ n ih => rw [List.replicate_succ, ones_cons, ih]; rfl

/-- Any pairing of the unused slots works. Costs in the conclusion are
only data Hamming weights (one per agreeing pair) and local mask prices. -/
theorem physical_bound (L : Nat) (ps : List Path) (off : List Pair)
    (good : ∀ p ∈ ps, Path.good p)
    (legs : ps.length = L + 1)
    (pairing : (ends off).Perm (loose ps ++ List.replicate (2*(L+2)) false)) :
    2 * (L : Int) + 3 ≤ onCost ps + weight off := by
  obtain ⟨h, n⟩ := combine ps good
  obtain ⟨hf, nf⟩ := off_bound off
  have len := pairing.length_eq
  rw [List.length_append, List.length_replicate] at len
  have hs : ones (ends off) = ones (loose ps) := by
    rw [ones_perm pairing, ones_append, zero_count, Int.add_zero]
  omega

#print axioms physical_bound

end TwoFlag.Chain
