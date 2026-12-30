import Raw
import Recovery
import ClosedDot

/-!
# Direct spin recovery from a physical logical

Turn the zero-syndrome equations of Sharp.logical into the local equations
of Recovery, including every truncated octagon. The parity of the last
site is fixed by pairing the logical with the recovered row coefficients.
-/

namespace TwoFlag.Chain
namespace SpinRecovery

open Sharp (Point Face atOct checkPoints)
open Sharp.Side Sharp.Slot Sharp.Face

variable {L : Int} {ys : List Point}

def marked (ys : List Point) (p : Point) := decide (p ∈ ys)

def parity (f : Point → Bool) : List Point → Bool
  | [] => false
  | p :: ps => f p ^^ parity f ps

private theorem parity_filter (f : Point → Bool) (ps : List Point) :
    parity f ps = false ↔ (ps.filter f).length % 2 = 0 := by
  induction ps with
  | nil => simp [parity]
  | cons p ps ih =>
    rw [parity, List.filter_cons]
    cases h : f p <;> simp only [Bool.false_xor, Bool.true_xor, Bool.false_eq_true,
      ↓reduceIte, List.length_cons] <;> cases e : parity f ps <;> simp [e] at * <;> omega

private theorem symmetric {ps qs : List Point} (hp : ps.Nodup) (hq : qs.Nodup) :
    (ps.filter (marked qs)).length = (qs.filter (marked ps)).length := by
  have h₁ : (ps.filter (marked qs)).Nodup := List.Pairwise.filter _ hp
  have h₂ : (qs.filter (marked ps)).Nodup := List.Pairwise.filter _ hq
  apply List.Perm.length_eq
  apply List.perm_iff_count.mpr
  intro a
  rw [h₁.count, h₂.count]
  simp [marked, and_comm]

private theorem distinct (L : Int) (F : Face) : (checkPoints L F).Nodup := by
  cases F with
  | sq a b => simp [checkPoints, Sharp.square]
  | oct a b =>
    have hd : Sharp.slots.Nodup := by decide
    exact List.Pairwise.map (atOct a b) (fun i j h he => h (Sharp.slot_inj a b i j he))
      (List.Pairwise.filter _ hd)

private theorem closed (h : Sharp.logical L 0 ys) (F : Face) (ha : Sharp.actual L 0 F) :
    parity (marked ys) (checkPoints L F) = false := by
  rw [parity_filter, symmetric (distinct _ _) h.1]
  exact Sharp.closed_checks h F ha

private theorem par_xor (f g : Point → Bool) (ps : List Point) :
    parity (fun p => f p ^^ g p) ps = (parity f ps ^^ parity g ps) := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    simp only [parity, ih, Bool.xor_assoc, Bool.xor_left_comm]

private theorem four : ∀ a b c d : Bool,
    (a ^^ (b ^^ (c ^^ d))) = false → Recovery.even4 a b c d := by decide

def data (ys : List Point) : Recovery.Data :=
  ⟨fun a b => marked ys ⟨a,b,s0⟩, fun a b => marked ys ⟨a,b,s1⟩,
   fun a b => marked ys ⟨a,b,s3⟩, fun a b => marked ys ⟨a,b,s2⟩⟩

def x (L : Int) (ys : List Point) (a b : Int) := Recovery.spin L (data ys) a b

def d (L : Int) (ys : List Point) (a b : Int) :=
  if 0 ≤ a ∧ 0 ≤ b ∧ a+b ≤ L then Recovery.delta L (data ys) a b else false

def phase (x d : Recovery.Grid) (p : Point) :=
  d p.i p.j ^^ x (input p).f.1 (input p).f.2 ^^ x (output p).f.1 (output p).f.2

def rest (L : Int) (ys : List Point) (p : Point) :=
  marked ys p ^^ phase (x L ys) (d L ys) p

private theorem square_parity (h : Sharp.logical L 0 ys) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hs : a+b ≤ L) :
    Recovery.even4 ((data ys).y₀ a b) ((data ys).y₁ a b)
      ((data ys).y₂ a b) ((data ys).y₃ a b) := by
  have p := closed h (sq a b) ⟨ha,hb,hs⟩
  simp only [checkPoints, Sharp.square, parity, Bool.xor_false] at p
  unfold data Recovery.even4
  rw [Bool.xor_comm (marked ys ⟨a,b,s3⟩)]
  exact four _ _ _ _ p

private theorem onSquare (h : Sharp.logical L 0 ys) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hs : a+b ≤ L) :
    rest L ys ⟨a,b,s0⟩ = false ∧ rest L ys ⟨a,b,s1⟩ = false ∧
    rest L ys ⟨a,b,s2⟩ = Recovery.t L (data ys) a b ∧
    rest L ys ⟨a,b,s3⟩ = Recovery.t L (data ys) a b := by
  have f := Recovery.shape L (data ys) a b ha hb hs (square_parity h a b ha hb hs)
  have hd : d L ys a b = Recovery.delta L (data ys) a b := if_pos ⟨ha,hb,hs⟩
  simp only [rest, phase, hd, input, output, plug, x, Bool.xor_assoc]
  simp only [Recovery.residual, Bool.xor_assoc] at f
  exact ⟨f.1,f.2.1,f.2.2.symm,by simp only [Recovery.t, Recovery.residual, Bool.xor_assoc]; rfl⟩

private theorem retained (h : Sharp.logical L 0 ys) (a b : Int)
    (ha : Sharp.actual L 0 (oct a b)) (ps : List Point) (hp : checkPoints L (oct a b) = ps)
    (hpct : parity (phase (x L ys) (d L ys)) ps = false) :
    parity (rest L ys) ps = false := by
  have e := closed h _ ha
  rw [hp] at e
  unfold rest
  rw [par_xor, e, hpct]
  rfl

private theorem full (h : Sharp.logical L 0 ys) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b < L) :
    parity (rest L ys) [atOct a b v0, atOct a b v1, atOct a b v2, atOct a b v3,
      atOct a b v4, atOct a b v5, atOct a b v6, atOct a b v7] = false := by
  apply retained h a b (.inl ⟨ha,hb,by omega⟩)
  · have na : a ≠ -1 := by omega
    have nb : b ≠ -1 := by omega
    simp [checkPoints, Sharp.slots, Sharp.kept, na, nb, hr]
  · simp [parity, phase, atOct, input, output, plug, Bool.xor_left_comm, Bool.xor_comm]

private theorem hyp (h : Sharp.logical L 0 ys) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b = L) :
    parity (rest L ys) [atOct a b v0, atOct a b v1, atOct a b v2, atOct a b v3] = false := by
  apply retained h a b (.inl ⟨ha,hb,by omega⟩)
  · have na : a ≠ -1 := by omega
    have nb : b ≠ -1 := by omega
    simp [checkPoints, Sharp.slots, Sharp.kept, na, nb, hr]
  · have h₁ : d L ys a (b+1) = false := if_neg (by omega)
    have h₂ : d L ys (a+1) b = false := if_neg (by omega)
    simp [parity, phase, atOct, input, output, plug, h₁, h₂, Bool.xor_left_comm, Bool.xor_comm]

private theorem right (h : Sharp.logical L 0 ys) (s : Int)
    (hs : 0 ≤ s) (hr : s ≤ L) (he : s % 2 = 0) :
    parity (rest L ys) [atOct (-1) s v3, atOct (-1) s v5,
      atOct (-1) s v6, atOct (-1) s v7] = false := by
  apply retained h (-1) s (.inr (.inr ⟨rfl,hs,hr,he⟩))
  · have ns : s ≠ -1 := by omega
    simp [checkPoints, Sharp.slots, Sharp.kept, ns]
  · have h₁ : x L ys (-1) (s-1) = false :=
      Recovery.virtual_zero _ _ _ _ (by unfold Recovery.actual; omega)
    have h₂ : x L ys (-1) (s+1) = false :=
      Recovery.virtual_zero _ _ _ _ (by unfold Recovery.actual; omega)
    simp [parity, phase, atOct, input, output, plug, h₁, h₂, Bool.xor_left_comm, Bool.xor_comm]

private theorem top (h : Sharp.logical L 0 ys) (s : Int)
    (hs : 0 ≤ s) (hr : s ≤ L) (he : s % 2 = 1) :
    parity (rest L ys) [atOct s (-1) v2, atOct s (-1) v4,
      atOct s (-1) v6, atOct s (-1) v7] = false := by
  apply retained h s (-1) (.inr (.inl ⟨rfl,hs,hr,by omega⟩))
  · simp [checkPoints, Sharp.slots, Sharp.kept]
  · have h₁ : x L ys (s-1) (-1) = false :=
      Recovery.virtual_zero _ _ _ _ (by unfold Recovery.actual; omega)
    have h₂ : x L ys (s+1) (-1) = false :=
      Recovery.virtual_zero _ _ _ _ (by unfold Recovery.actual; omega)
    simp [parity, phase, atOct, input, output, plug, h₁, h₂, Bool.xor_left_comm, Bool.xor_comm]

def u (L : Int) (ys : List Point) (a : Int) := rest L ys ⟨a,L-a+1,s3⟩
def v (L : Int) (ys : List Point) (a : Int) := rest L ys ⟨a+1,L-a,s2⟩
def endpoint (L : Int) (ys : List Point) :=
  if L % 2 = 0 then rest L ys ⟨0,L+1,s2⟩ else rest L ys ⟨L+1,0,s3⟩

private theorem fullReduced (h : Sharp.logical L 0 ys) (a b : Int)
    (ha : 0 ≤ a) (hb : 0 ≤ b) (hr : a+b < L) :
    Recovery.even4 (Recovery.t L (data ys) a (b+1)) (Recovery.t L (data ys) (a+1) b)
      (rest L ys ⟨a+1,b+1,s2⟩) (rest L ys ⟨a+1,b+1,s3⟩) := by
  have p := full h a b ha hb hr
  have q := onSquare h a b ha hb (by omega)
  have r := onSquare h a (b+1) ha (by omega) (by omega)
  have s := onSquare h (a+1) b (by omega) hb (by omega)
  simp only [parity, atOct, q.1, q.2.1, r.2.2.2, s.2.2.1, r.2.1, s.1,
    Bool.xor_false, Bool.false_xor] at p
  exact four _ _ _ _ p

private theorem rightReduced (h : Sharp.logical L 0 ys) (s : Int)
    (hs : 0 ≤ s) (hr : s ≤ L) (he : s % 2 = 0) :
    Recovery.even4 (Recovery.t L (data ys) 0 s) false
      (rest L ys ⟨0,s+1,s2⟩) (rest L ys ⟨0,s+1,s3⟩) := by
  have p := right h s hs hr he
  have q := onSquare h 0 s (by omega) hs (by omega)
  simp only [parity, atOct, show (-1 : Int)+1 = 0 by decide, q.2.2.1, q.1, Bool.xor_false] at p
  exact four _ _ _ _ p

private theorem topReduced (h : Sharp.logical L 0 ys) (s : Int)
    (hs : 0 ≤ s) (hr : s ≤ L) (he : s % 2 = 1) :
    Recovery.even4 (Recovery.t L (data ys) s 0) false
      (rest L ys ⟨s+1,0,s2⟩) (rest L ys ⟨s+1,0,s3⟩) := by
  have p := top h s hs hr he
  have q := onSquare h s 0 hs (by omega) (by omega)
  simp only [parity, atOct, show (-1 : Int)+1 = 0 by decide, q.2.2.2, q.2.1, Bool.xor_false] at p
  exact four _ _ _ _ p

/-- Produce all seven residual check families directly from the physical checks. -/
theorem checks (hL : 0 ≤ L) (h : Sharp.logical L 0 ys) :
    Recovery.Checks L (Recovery.t L (data ys)) (u L ys) (v L ys) (endpoint L ys) := by
  constructor
  · intro a b ha hb hr
    have p := fullReduced h a b ha hb (by omega)
    have q := onSquare h (a+1) (b+1) (by omega) (by omega) (by omega)
    rw [q.2.2.1, q.2.2.2] at p
    exact p
  · intro s hs hr he
    have p := rightReduced h s hs (by omega) he
    have q := onSquare h 0 (s+1) (by omega) (by omega) (by omega)
    rw [q.2.2.1, q.2.2.2] at p
    exact p
  · intro s hs hr he
    have p := topReduced h s hs (by omega) he
    have q := onSquare h (s+1) 0 (by omega) (by omega) (by omega)
    rw [q.2.2.1, q.2.2.2] at p
    exact p
  · intro a ha hr
    have p := hyp h a (L-a) ha (by omega) (by omega)
    have q := onSquare h a (L-a) ha (by omega) (by omega)
    simp only [parity, atOct, q.1, q.2.1, Bool.xor_false] at p
    exact four _ _ _ _ p
  · intro a ha hr
    have p := fullReduced h a (L-1-a) ha (by omega) (by omega)
    rw [show L-1-a+1 = L-a by omega] at p
    unfold v u
    rw [show L-(a+1)+1 = L-a by omega]
    exact p
  · intro he
    unfold endpoint u
    rw [if_pos he, Int.sub_zero]
    exact rightReduced h L hL (by omega) he
  · intro he
    unfold endpoint v
    rw [if_neg (by omega : L % 2 ≠ 0), Int.sub_self]
    exact topReduced h L hL (by omega) he

/-- The residual vanishes on squares and is constant everywhere else. -/
theorem rest_at (hL : 0 ≤ L) (h : Sharp.logical L 0 ys) (p : Point)
    (hp : Sharp.physical L 0 p) :
    rest L ys p = if 0 ≤ p.i ∧ 0 ≤ p.j ∧ p.i+p.j ≤ L then false else endpoint L ys := by
  have c := checks hL h
  rcases p with ⟨a,b,k⟩
  simp only [Sharp.physical] at hp
  rcases hp with ⟨ha,hb,hs | ⟨hs,⟨rfl,hk⟩ | ⟨rfl,hk⟩⟩⟩
  · have f := onSquare h a b ha hb hs
    have hg := Recovery.squares_zero c a b ha hb hs
    rw [if_pos ⟨ha,hb,hs⟩]
    cases k
    · exact f.1
    · exact f.2.1
    · exact f.2.2.1.trans hg
    · exact f.2.2.2.trans hg
  · rw [if_neg (by simp; omega)]
    by_cases hb' : 0 < b
    · have hf := (Recovery.outside_constant c a ha (by omega)).1
      unfold u at hf
      rw [show L-a+1 = b by omega] at hf
      exact hf
    · rw [show b = 0 by omega, show a = L+1 by omega, endpoint, if_neg (by omega : L % 2 ≠ 0)]
  · rw [if_neg (by simp; omega)]
    by_cases ha' : 0 < a
    · have hf := (Recovery.outside_constant c (a-1) (by omega) (by omega)).2
      unfold v at hf
      rw [show a-1+1 = a by omega, show L-(a-1) = b by omega] at hf
      exact hf
    · rw [show a = 0 by omega, show b = L+1 by omega, endpoint, if_pos (by omega : L % 2 = 0)]

private theorem zeroVirtual (L : Int) (ys : List Point) (a b : Int)
    (hv : ¬Sharp.actual L 0 (oct a b)) : x L ys a b = false := by
  apply Recovery.virtual_zero
  unfold Recovery.actual
  simp only [Sharp.actual] at hv
  omega

def coefficient (L : Int) (ys : List Point) : Face → Int
  | sq a b => (d L ys a b).toInt
  | oct a b => (x L ys a b).toInt

private theorem support (L : Int) (ys : List Point) (F : Face)
    (hv : ¬Sharp.actual L 0 F) : coefficient L ys F = 0 := by
  cases F with
  | sq a b =>
    change ¬(0 ≤ a ∧ 0 ≤ b ∧ a+b ≤ L) at hv
    simp [coefficient, d, hv]
  | oct a b => simp [coefficient, zeroVirtual L ys a b hv]

private theorem valueXor : ∀ a b c : Bool,
    (a.toInt + (b.toInt + c.toInt)) % 2 = (a ^^ b ^^ c).toInt := by decide

private theorem valuePhase (L : Int) (ys : List Point) (p : Point) :
    Sharp.value (coefficient L ys) p % 2 = (phase (x L ys) (d L ys) p).toInt := by
  rcases p with ⟨a,b,k⟩
  cases k <;> simp only [Sharp.value, coefficient, phase, input, output, plug, valueXor]

private theorem dotOdd (f : Face → Int) (ps : List Point)
    (h : ∀ p ∈ ps, Sharp.value f p % 2 = 1) :
    Sharp.dot f ps % 2 = (ps.length : Int) % 2 := by
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    have hp := h p (by simp)
    have hps := ih (fun q hq => h q (by simp [hq]))
    rw [Sharp.dot, List.length_cons]
    omega

/-- If the common outer bit vanished, the original odd logical would
    coincide with a sum of actual checks. Pairing against its own support
    would then be both even and odd. -/
theorem endpoint_true {L : Nat} (hL : 0 ≤ (L : Int)) (h : Sharp.logical L 0 ys) :
    endpoint L ys = true := by
  cases he : endpoint L ys with
  | true => rfl
  | false =>
    have hd := closedDot h (coefficient L ys) (support L ys)
    have ho := dotOdd (coefficient L ys) ys (by
      intro p hp
      have hr := rest_at hL h p (h.2.1 p hp)
      rw [valuePhase]
      rw [he] at hr
      simp [rest, marked, hp] at hr
      rw [hr]
      rfl)
    have hw := h.2.2.1
    omega

def squarePhase (L : Int) (ys : List Point) (a b : Int) : Bool :=
  if 0 ≤ a ∧ 0 ≤ b ∧ a+b ≤ L then d L ys a b else true

private theorem solveIn : ∀ p q a b : Bool, (p ^^ (q ^^ a ^^ b)) = false → p = (q ^^ a ^^ b) := by
  decide

private theorem solveOut : ∀ p a b : Bool, (p ^^ (false ^^ a ^^ b)) = true → p = (true ^^ a ^^ b) := by
  decide

theorem readSite {L : Nat} (hL : 0 ≤ (L : Int)) (h : Sharp.logical L 0 ys)
    (p : Point) (hp : Sharp.physical L 0 p) :
    marked ys p = phase (x L ys) (squarePhase L ys) p := by
  have hr := rest_at hL h p hp
  rw [endpoint_true hL h] at hr
  unfold rest phase at hr
  unfold phase squarePhase
  by_cases hs : 0 ≤ p.i ∧ 0 ≤ p.j ∧ p.i+p.j ≤ L
  · rw [if_pos hs] at hr ⊢
    exact solveIn _ _ _ _ hr
  · rw [if_neg hs] at hr ⊢
    have hd : d L ys p.i p.j = false := if_neg hs
    rw [hd] at hr
    exact solveOut _ _ _ hr

end SpinRecovery

open SpinRecovery in
/-- Every physical odd zero-syndrome support has a spin representation. -/
theorem represent {L : Nat} (hl : 1 ≤ L) {ys : List Sharp.Point} (h : Sharp.logical L 0 ys) :
    ∃ x delta : Grid, Represents L ys x delta := by
  have hL : 0 ≤ (L : Int) := Int.ofNat_le.mpr (Nat.le_trans (Nat.zero_le _) hl)
  refine ⟨fun f => x L ys f.1 f.2, fun f => squarePhase L ys f.1 f.2, ?_, ?_, ?_⟩
  · intro f hf
    exact zeroVirtual L ys f.1 f.2 hf
  · intro f hf
    exact if_neg (show ¬(0 ≤ f.1 ∧ 0 ≤ f.2 ∧ f.1+f.2 ≤ L) from hf)
  · intro p hp
    exact readSite hL h p hp

end TwoFlag.Chain
