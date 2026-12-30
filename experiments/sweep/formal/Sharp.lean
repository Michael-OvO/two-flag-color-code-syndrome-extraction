import Std

/-!
A kernel-checked construction of the logicals in the sharpness appendix.
Coordinates use the square of the infinite tiling and one of its four
distinct slots. A square can be absent as a check yet carry a qubit.
Lengths, indices and all parity tests use exact integers.
-/

namespace Sharp

inductive Side where
  | s0 | s1 | s2 | s3
  deriving DecidableEq, Repr
open Side

structure Point where
  i : Int
  j : Int
  k : Side
  deriving DecidableEq, Repr

inductive Face where
  | oct (i j : Int)
  | sq (i j : Int)
  deriving DecidableEq, Repr
open Face

def xy (p : Point) : Int × Int :=
  let d : Int × Int := match p.k with
    | s0 => (5,2) | s1 => (2,5) | s2 => (8,5) | s3 => (5,8)
  (d.1 - 10 * p.i, d.2 - 10 * p.j)

theorem xy_injective (p q : Point) (h : xy p = xy q) : p = q := by
  rcases p with ⟨i,j,k⟩
  rcases q with ⟨a,b,r⟩
  cases k <;> cases r <;> simp [xy] at * <;> omega

/-- All points of the complete squares, two per hypotenuse check
outside those squares and a single terminal-leg point. Orientation
0 means the standard patch and 1 means its reflection. -/
def physical (L e : Int) (p : Point) : Prop :=
  0 ≤ p.i ∧ 0 ≤ p.j ∧ (p.i + p.j ≤ L ∨
    (p.i + p.j = L+1 ∧ ((p.k = s3 ∧ (0 < p.j ∨ L % 2 ≠ e)) ∨
                         (p.k = s2 ∧ (0 < p.i ∨ L % 2 = e)))))

instance (L e : Int) (p : Point) : Decidable (physical L e p) := by
  unfold physical
  infer_instance

def actual (L e : Int) : Face → Prop
  | sq i j => 0 ≤ i ∧ 0 ≤ j ∧ i+j ≤ L
  | oct i j => (0 ≤ i ∧ 0 ≤ j ∧ i+j ≤ L) ∨
    (j = -1 ∧ 0 ≤ i ∧ i ≤ L ∧ i % 2 ≠ e) ∨
    (i = -1 ∧ 0 ≤ j ∧ j ≤ L ∧ j % 2 = e)

inductive Slot where
  | v0 | v1 | v2 | v3 | v4 | v5 | v6 | v7
  deriving DecidableEq, Repr
open Slot

def atOct (a b : Int) : Slot → Point
  | v0 => ⟨a,b,s0⟩
  | v1 => ⟨a,b,s1⟩
  | v2 => ⟨a,b+1,s3⟩
  | v3 => ⟨a+1,b,s2⟩
  | v4 => ⟨a,b+1,s1⟩
  | v5 => ⟨a+1,b,s0⟩
  | v6 => ⟨a+1,b+1,s2⟩
  | v7 => ⟨a+1,b+1,s3⟩

def offset : Slot → Int × Int
  | v0 => (5,2) | v1 => (2,5) | v2 => (5,-2) | v3 => (-2,5)
  | v4 => (2,-5) | v5 => (-5,2) | v6 => (-2,-5) | v7 => (-5,-2)

theorem oct_coordinates (a b : Int) (r : Slot) :
    xy (atOct a b r) = ((offset r).1 - 10*a, (offset r).2 - 10*b) := by
  cases r <;> simp [xy, atOct, offset] <;> omega

/-- Sanity check the exact truncations on every actual octagon. -/
def kept (L a b : Int) (r : Slot) : Prop :=
  if b = -1 then r = v2 ∨ r = v4 ∨ r = v6 ∨ r = v7
  else if a = -1 then r = v3 ∨ r = v5 ∨ r = v6 ∨ r = v7
  else a+b < L ∨ r = v0 ∨ r = v1 ∨ r = v2 ∨ r = v3

theorem truncation {L e a b : Int} (h : actual L e (oct a b)) (r : Slot) :
    physical L e (atOct a b r) ↔ kept L a b r := by
  simp only [actual] at h
  by_cases hb : b = -1 <;> by_cases ha : a = -1 <;>
    cases r <;> simp [kept, physical, atOct, ha, hb] <;> omega

/-- Pairing with arbitrary integer test functions lets us certify all
infinitely many face parities by linear arithmetic. -/
def value (f : Face → Int) (p : Point) : Int :=
  f (sq p.i p.j) + match p.k with
    | s0 => f (oct p.i p.j) + f (oct (p.i-1) p.j)
    | s1 => f (oct p.i p.j) + f (oct p.i (p.j-1))
    | s2 => f (oct (p.i-1) p.j) + f (oct (p.i-1) (p.j-1))
    | s3 => f (oct p.i (p.j-1)) + f (oct (p.i-1) (p.j-1))

def dot (f : Face → Int) : List Point → Int
  | [] => 0
  | p :: ps => value f p + dot f ps

def openings (ps : List Point) (α γ u v : Int) : Prop :=
  ∀ f : Face → Int, dot f ps % 2 =
    (f (oct α (-1)) + f (oct (-1) γ) + f (sq u v)) % 2

def unit (F G : Face) : Int := if F = G then 1 else 0

def logical (L e : Int) (ps : List Point) : Prop :=
  ps.Nodup ∧ (∀ p ∈ ps, physical L e p) ∧ ps.length % 2 = 1 ∧
    ∀ F, actual L e F → dot (unit F) ps % 2 = 0

abbrev Mask := Slot → Bool

def meets (ps : List Point) (a b : Int) (m : Mask) : Prop :=
  ∀ r, atOct a b r ∈ ps ↔ m r = true

structure Witness (L e a b : Int) (m : Mask) where
  ps : List Point
  α : Int
  γ : Int
  u : Int
  v : Int
  distinct : ps.Nodup
  phys : ∀ p ∈ ps, physical L e p
  weight : (ps.length : Int) = 2*L+3
  hit : meets ps a b m
  odd : openings ps α γ u v
  anchor : 0 ≤ a ∧ 0 ≤ b ∧ a+b < L
  bounds : 0 ≤ e ∧ e ≤ 1 ∧ -1 ≤ α ∧ α ≤ L ∧ -1 ≤ γ ∧ γ ≤ L ∧
    α % 2 = e ∧ γ % 2 = 1-e ∧ 0 ≤ u ∧ 0 ≤ v ∧ u+v = L+1

variable {L e a b : Int} {m : Mask}

/-! Connect the dual pairing to explicit incidence-row supports. -/

def slots : List Slot := [v0,v1,v2,v3,v4,v5,v6,v7]

instance (L a b : Int) (r : Slot) : Decidable (kept L a b r) := by
  unfold kept
  split <;> first | infer_instance | split <;> infer_instance

def square (a b : Int) : List Point :=
  [⟨a,b,s0⟩,⟨a,b,s1⟩,⟨a,b,s2⟩,⟨a,b,s3⟩]

def fullPoints : Face → List Point
  | sq a b => square a b
  | oct a b => slots.map (atOct a b)

def checkPoints (L : Int) : Face → List Point
  | sq a b => square a b
  | oct a b => (slots.filter (fun r => decide (kept L a b r))).map (atOct a b)

theorem actual_incidence {F : Face} {p : Point} (hF : actual L e F) :
    p ∈ checkPoints L F ↔ physical L e p ∧ p ∈ fullPoints F := by
  cases F with
  | sq i j =>
    simp only [actual] at hF
    simp [checkPoints, fullPoints, square]
    intro h
    rcases h with rfl|rfl|rfl|rfl <;> simp [physical] <;> omega
  | oct i j =>
    simp only [checkPoints,fullPoints,List.mem_map,List.mem_filter,decide_eq_true_eq]
    constructor
    · rintro ⟨r,⟨hr,hk⟩,rfl⟩
      exact ⟨(truncation hF r).mpr hk,r,hr,rfl⟩
    · rintro ⟨hp,r,hr,rfl⟩
      exact ⟨r,⟨hr,(truncation hF r).mp hp⟩,rfl⟩

theorem physical_iff (L e : Int) (p : Point) (hL : 0 ≤ L) :
    physical L e p ↔ ∃ F, actual L e F ∧ p ∈ checkPoints L F := by
  constructor
  · intro hp
    suffices ∃ F, actual L e F ∧ p ∈ fullPoints F by
      obtain ⟨F,hF,h⟩ := this
      exact ⟨F,hF,(actual_incidence hF).mpr ⟨hp,h⟩⟩
    rcases p with ⟨i,j,k⟩
    simp only [physical] at hp
    rcases hp with ⟨hi,hj,h | ⟨h,(⟨rfl,hk⟩|⟨rfl,hk⟩)⟩⟩
    · refine ⟨sq i j,⟨hi,hj,h⟩,?_⟩
      cases k <;> simp [fullPoints,square]
    · by_cases hpos : 0 < j
      · refine ⟨oct i (j-1),by simp [actual]; omega,?_⟩
        exact List.mem_map.mpr ⟨v2,by decide,by simp [atOct]⟩
      · have he : j = 0 := by omega
        have hiL : i = L+1 := by omega
        refine ⟨oct L (-1),by simp [actual]; omega,?_⟩
        exact List.mem_map.mpr ⟨v7,by decide,by simp [atOct,he,hiL]⟩
    · by_cases hpos : 0 < i
      · refine ⟨oct (i-1) j,by simp [actual]; omega,?_⟩
        exact List.mem_map.mpr ⟨v3,by decide,by simp [atOct]⟩
      · have he : i = 0 := by omega
        have hjL : j = L+1 := by omega
        refine ⟨oct (-1) L,by simp [actual]; omega,?_⟩
        exact List.mem_map.mpr ⟨v6,by decide,by simp [atOct,he,hjL]⟩
  · rintro ⟨F,hF,hp⟩
    exact ((actual_incidence hF).mp hp).1

theorem value_is_incidence (F : Face) (p : Point) :
    value (unit F) p = if p ∈ fullPoints F then 1 else 0 := by
  rcases p with ⟨i,j,k⟩
  cases F <;> cases k <;>
    simp [unit, value, fullPoints, square, slots, atOct] <;> grind

def intersection (L : Int) (F : Face) (ps : List Point) : List Point :=
  ps.filter (fun p => decide (p ∈ checkPoints L F))

theorem dot_is_intersection {F : Face} {ps : List Point} (hF : actual L e F)
    (hp : ∀ p ∈ ps, physical L e p) :
    dot (unit F) ps = ((intersection L F ps).length : Int) := by
  unfold intersection
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    have hx := hp p (by simp)
    have h := ih (fun q hq => hp q (by simp [hq]))
    rw [dot, value_is_incidence, h, List.filter_cons]
    have he : p ∈ checkPoints L F ↔ p ∈ fullPoints F := by
      rw [actual_incidence hF, and_iff_right hx]
    by_cases hmem : p ∈ fullPoints F <;> simp [he,hmem] <;> omega

theorem closed_checks {ps : List Point} (hp : logical L e ps)
    (F : Face) (hF : actual L e F) :
    (intersection L F ps).length % 2 = 0 := by
  have h := hp.2.2.2 F hF
  rw [dot_is_intersection hF hp.2.1] at h
  omega

theorem Witness.logical (w : Witness L e a b m) : logical L e w.ps := by
  refine ⟨w.distinct, w.phys, ?_, ?_⟩
  · have := w.weight
    omega
  intro F h
  have hw := w.bounds
  have ha : F ≠ oct w.α (-1) := by
    intro he
    rw [he] at h
    simp [actual] at h
    omega
  have hb : F ≠ oct (-1) w.γ := by
    intro he
    rw [he] at h
    simp [actual] at h
    omega
  have hs : F ≠ sq w.u w.v := by
    intro he
    rw [he] at h
    simp [actual] at h
    omega
  rw [w.odd (unit F)]
  simp [unit, ha, hb, hs]

private theorem map_dot (P : Point → Point) (F : Face → Face)
    (h : ∀ (p : Point) (f : Face → Int), value f (P p) = value (f ∘ F) p)
    (ps : List Point) (f : Face → Int) :
    dot f (ps.map P) = dot (f ∘ F) ps := by
  induction ps with
  | nil => rfl
  | cons x xs ih => simp [dot, h, ih]

private theorem map_mem {α β : Type} {P : α → β} (inj : ∀ p q, P p = P q → p = q)
    (ps : List α) (p : α) : P p ∈ ps.map P ↔ p ∈ ps := by
  constructor
  · intro h
    obtain ⟨q,hq,he⟩ := List.mem_map.mp h
    rwa [← inj q p he]
  · intro h
    exact List.mem_map.mpr ⟨p,h,rfl⟩

private theorem map_distinct {P : Point → Point}
    (inj : ∀ p q, P p = P q → p = q) {ps : List Point} (h : ps.Nodup) :
    (ps.map P).Nodup := by
  induction ps with
  | nil => exact List.nodup_nil
  | cons x xs ih =>
    rw [List.nodup_cons] at h
    rw [List.map_cons, List.nodup_cons, map_mem inj]
    exact ⟨h.1, ih h.2⟩

def mirrorP (p : Point) : Point :=
  ⟨p.j, p.i, match p.k with
    | s0 => s1 | s1 => s0 | s2 => s3 | s3 => s2⟩

def mirrorF : Face → Face
  | oct i j => oct j i
  | sq i j => sq j i

def rho : Slot → Slot
  | v0 => v1 | v1 => v0 | v2 => v3 | v3 => v2
  | v4 => v5 | v5 => v4 | v6 => v7 | v7 => v6

def reflected (x : Mask) : Mask := fun r => x (rho r)

theorem reflected_twice (x : Mask) : reflected (reflected x) = x := by
  funext r
  cases r <;> rfl

theorem mirror_coordinate (p : Point) : xy (mirrorP p) = ((xy p).2, (xy p).1) := by
  rcases p with ⟨_,_,k⟩
  cases k <;> rfl

private theorem mirror_inj (p q : Point) (h : mirrorP p = mirrorP q) : p = q := by
  have invol (x : Point) : mirrorP (mirrorP x) = x := by
    rcases x with ⟨_,_,k⟩
    cases k <;> rfl
  simpa only [invol] using congrArg mirrorP h

private theorem mirror_val (p : Point) (f : Face → Int) :
    value f (mirrorP p) = value (f ∘ mirrorF) p := by
  rcases p with ⟨i,j,k⟩
  cases k <;> simp [value, mirrorP, mirrorF] <;> omega

def Witness.reflect (w : Witness L e a b m) :
    Witness L (1-e) b a (reflected m) := by
  have hw := w.bounds
  have ha := w.anchor
  refine ⟨w.ps.map mirrorP, w.γ, w.α, w.v, w.u,
    map_distinct mirror_inj w.distinct, ?_, ?_, ?_, ?_, by omega, by omega⟩
  · intro p hp
    obtain ⟨⟨i,j,k⟩,hq,rfl⟩ := List.mem_map.mp hp
    have h := w.phys _ hq
    cases k <;> simp [physical, mirrorP] at h ⊢ <;> omega
  · simpa only [List.length_map] using w.weight
  · intro r
    have he : atOct b a r = mirrorP (atOct a b (rho r)) := by cases r <;> rfl
    rw [he, map_mem mirror_inj]
    exact w.hit (rho r)
  · intro f
    rw [map_dot mirrorP mirrorF mirror_val]
    have hx := w.odd (f ∘ mirrorF)
    simp only [Function.comp_apply, mirrorF] at hx
    omega

def shiftP (p : Point) : Point := ⟨p.i+1,p.j,p.k⟩
def shiftF : Face → Face
  | oct i j => oct (i+1) j
  | sq i j => sq (i+1) j

private theorem shift_inj (p q : Point) (h : shiftP p = shiftP q) : p = q := by
  rcases p with ⟨i,j,k⟩
  rcases q with ⟨a,b,r⟩
  simp [shiftP] at h
  simp [h]

private theorem shift_val (p : Point) (f : Face → Int) :
    value f (shiftP p) = value (f ∘ shiftF) p := by
  rcases p with ⟨i,j,k⟩
  cases k <;> simp [value, shiftP, shiftF]

/-- Translate one step along the first coordinate, then add slots
6,7 of Bγ. This includes γ = -1. -/
def Witness.first (w : Witness L e a b m) :
    Witness (L+1) (1-e) (a+1) b m := by
  have hw := w.bounds
  have ha := w.anchor
  let x : Point := ⟨0,w.γ+1,s2⟩
  let y : Point := ⟨0,w.γ+1,s3⟩
  have hx (p : Point) (hp : p ∈ w.ps.map shiftP) : 0 < p.i := by
    obtain ⟨q,hq,rfl⟩ := List.mem_map.mp hp
    have h := (w.phys q hq).1
    simp only [shiftP]
    omega
  refine ⟨x :: y :: w.ps.map shiftP, w.α+1, w.γ+1, w.u+1, w.v,
    ?_, ?_, ?_, ?_, ?_, by omega, by omega⟩
  · have h1 : x ∉ w.ps.map shiftP := fun h => (by exact (by decide : ¬ (0 : Int) < 0) (hx x h))
    have h2 : y ∉ w.ps.map shiftP := fun h => (by exact (by decide : ¬ (0 : Int) < 0) (hx y h))
    have h3 : x ≠ y := by simp [x,y]
    simp [h3, h1, h2, map_distinct shift_inj w.distinct]
  · intro p hp
    simp only [List.mem_cons] at hp
    rcases hp with rfl | rfl | hp
    · simp [x,physical]
      omega
    · simp [y,physical]
      omega
    · obtain ⟨q,hq,rfl⟩ := List.mem_map.mp hp
      have h := w.phys q hq
      simp only [physical, shiftP] at h ⊢
      by_cases hs : q.k = s2 <;> by_cases ht : q.k = s3 <;> simp [hs,ht] at h ⊢ <;> omega
  · have h := w.weight
    simp only [List.length_cons, List.length_map]
    omega
  · intro r
    have he : atOct (a+1) b r = shiftP (atOct a b r) := by cases r <;> rfl
    have hi : 0 < (shiftP (atOct a b r)).i := by
      cases r <;> simp [atOct,shiftP] <;> omega
    have h1 : shiftP (atOct a b r) ≠ x := by
      intro h
      rw [h] at hi
      simp [x] at hi
    have h2 : shiftP (atOct a b r) ≠ y := by
      intro h
      rw [h] at hi
      simp [y] at hi
    rw [he, List.mem_cons, List.mem_cons, map_mem shift_inj]
    simp only [h1,h2,false_or]
    exact w.hit r
  · intro f
    rw [dot, dot, map_dot shiftP shiftF shift_val]
    have h := w.odd (f ∘ shiftF)
    simp [Function.comp_apply, shiftF] at h
    simp [value, x,y]
    omega

def Witness.second (w : Witness L e a b m) :
    Witness (L+1) (1-e) a (b+1) m := by
  have h : 1-(1-(1-e)) = 1-e := by omega
  simpa only [h, reflected_twice] using w.reflect.first.reflect

/-- Hypotenuse growth. Only used before reflection and translation.
The new square's second index remains strictly positive. -/
def Witness.hyp (w : Witness L e a b m) (hv : 0 < w.v) :
    Witness (L+1) e a b m := by
  have hw := w.bounds
  have ha := w.anchor
  let x : Point := ⟨w.u,w.v,s1⟩
  let y : Point := ⟨w.u+1,w.v,s2⟩
  have h1 : ¬physical L e x := by simp [physical,x]; omega
  have h2 : ¬physical L e y := by simp [physical,y]; omega
  have h3 : x ≠ y := by simp [x,y]
  refine ⟨x :: y :: w.ps, w.α, w.γ, w.u+1, w.v,
    ?_, ?_, ?_, ?_, ?_, by omega, by omega⟩
  · have hx : x ∉ w.ps := fun h => h1 (w.phys x h)
    have hy : y ∉ w.ps := fun h => h2 (w.phys y h)
    simp [h3,hx,hy,w.distinct]
  · intro p hp
    simp only [List.mem_cons] at hp
    rcases hp with rfl | rfl | hp
    · simp [physical,x]
      omega
    · simp [physical,y]
      omega
    · have h := w.phys _ hp
      unfold physical at h ⊢
      omega
  · have h := w.weight
    simp only [List.length_cons]
    omega
  · intro r
    have hr : physical L e (atOct a b r) := by
      cases r <;> simp [physical,atOct] <;> omega
    have hx : atOct a b r ≠ x := fun h => h1 (h ▸ hr)
    have hy : atOct a b r ≠ y := fun h => h2 (h ▸ hr)
    simpa only [List.mem_cons,hx,hy,false_or] using w.hit r
  · intro f
    have h := w.odd f
    simp [dot, value, x,y]
    omega

/-- Maintain the open hypotenuse square in the admissible direction
until all the required hypotenuse growth has been performed. -/
def Ready (L : Int) (m : Mask) : Prop := ∃ w : Witness L 0 0 0 m, 0 < w.v

theorem Ready.grow {n : Nat} (h : Ready L m) : Ready (L+n) m := by
  induction n with
  | zero => simpa using h
  | succ n ih =>
    obtain ⟨w,hv⟩ := ih
    have he : L + (↑(n+1) : Int) = L + n + 1 := by omega
    rw [he]
    exact ⟨w.hyp hv, hv⟩

/-! Nine seeds. Check both the mask and its complement directly, so
a separate assertion about toggling an anchor check is unnecessary. -/

inductive Seed where
  | m17 | m47 | m53 | m55 | m56 | m69 | m6a | m6c | m78
  deriving DecidableEq, Repr
open Seed

structure Row where
  l : Int
  code : Nat
  γ : Int
  u : Int
  v : Int
  extra : List Point

def row : Seed → Row
  | m17 => ⟨1,0x17, 1,0,2,[⟨0,2,s3⟩]⟩
  | m47 => ⟨1,0x47, 1,1,1,[⟨0,1,s0⟩]⟩
  | m53 => ⟨1,0x53, 1,1,1,[⟨0,1,s2⟩]⟩
  | m55 => ⟨1,0x55,-1,1,1,[⟨0,0,s3⟩]⟩
  | m56 => ⟨1,0x56,-1,1,1,[⟨0,0,s2⟩]⟩
  | m69 => ⟨2,0x69,-1,1,2,[⟨1,1,s1⟩,⟨1,2,s3⟩,⟨0,0,s2⟩]⟩
  | m6a => ⟨2,0x6a,-1,1,2,[⟨1,1,s1⟩,⟨1,2,s3⟩,⟨0,0,s3⟩]⟩
  | m6c => ⟨2,0x6c, 1,1,2,[⟨1,1,s1⟩,⟨1,2,s3⟩,⟨0,1,s2⟩]⟩
  | m78 => ⟨2,0x78, 1,1,2,[⟨1,1,s1⟩,⟨1,2,s3⟩,⟨0,1,s0⟩]⟩

theorem extra_coordinates (s : Seed) : ((row s).extra.map xy) =
    match s with
    | m17 => [(5,-12)]
    | m47 => [(5,-8)]
    | m53 => [(8,-5)]
    | m55 => [(5,8)]
    | m56 => [(8,5)]
    | m69 => [(-8,-5),(-5,-12),(8,5)]
    | m6a => [(-8,-5),(-5,-12),(5,8)]
    | m6c => [(-8,-5),(-5,-12),(8,-5)]
    | m78 => [(-8,-5),(-5,-12),(5,-8)] := by
  cases s <;> rfl

def bit (n : Nat) : Mask
  | v0 => n.testBit 0 | v1 => n.testBit 1
  | v2 => n.testBit 2 | v3 => n.testBit 3
  | v4 => n.testBit 4 | v5 => n.testBit 5
  | v6 => n.testBit 6 | v7 => n.testBit 7

def polarity (n : Nat) (c : Bool) : Nat := if c then 255 - n else n

def seedPoints (s : Seed) (c : Bool) : List Point :=
  ((slots.filter (bit (polarity (row s).code c))).map (atOct 0 0)) ++ (row s).extra

set_option maxHeartbeats 3000000 in
theorem seed_openings (s : Seed) (c : Bool) :
    openings (seedPoints s c) 0 (row s).γ (row s).u (row s).v := by
  intro f
  cases s <;> cases c <;>
    simp +ground [seedPoints,slots,bit,polarity,row,atOct,dot,value] <;> omega

set_option maxHeartbeats 3000000 in
theorem seed_ready (s : Seed) (c : Bool) :
    Ready (row s).l (bit (polarity (row s).code c)) := by
  refine ⟨⟨seedPoints s c,0,(row s).γ,(row s).u,(row s).v,
    ?_, ?_, ?_, ?_, seed_openings s c, ?_, ?_⟩, ?_⟩
  · cases s <;> cases c <;> decide
  · cases s <;> cases c <;> decide
  · cases s <;> cases c <;> decide
  · intro r
    cases s <;> cases c <;> cases r <;> decide
  · cases s <;> decide
  · cases s <;> decide
  · change 0 < (row s).v
    cases s <;> decide

/-- The five four-subsets of {0,1,2,4,6} and, when extended, those
of {0,1,2,4,7}. In each case clear one bit of the five-bit word. -/
def bases (extended : Bool) : List Nat :=
  [0,1,2,4,6].map (fun i => 0x57 - 2^i) ++
    if extended then [0,1,2,4,7].map (fun i => 0x97 - 2^i) else []

def allSeeds : List Seed := [m17,m47,m53,m55,m56,m69,m6a,m6c,m78]

def depth (extended : Bool) : Int := if extended then 2 else 1

set_option maxHeartbeats 3000000 in
theorem coverage (ext : Bool) :
    ∀ n ∈ bases ext, ∀ c : Bool, ∃ s ∈ allSeeds, ∃ t : Bool,
      (row s).l ≤ depth ext ∧ polarity n c = polarity (row s).code t := by
  cases ext <;> decide

set_option maxHeartbeats 3000000 in
theorem coverage_reverse (ext : Bool) :
    ∀ s ∈ allSeeds, (row s).l ≤ depth ext → ∀ t : Bool,
      ∃ n ∈ bases ext, ∃ c : Bool, polarity n c = polarity (row s).code t := by
  cases ext <;> decide

def allowed (L a b : Int) (m : Mask) : Prop :=
  ∃ n ∈ bases (decide (1 < L-a-b)), ∃ c : Bool,
    m = if (a+b) % 2 = 0 then bit (polarity n c)
        else reflected (bit (polarity n c))

theorem ready_base {n : Nat} {d : Int} (hd : 1 ≤ d)
    (hn : n ∈ bases (decide (1 < d))) (c : Bool) :
    Ready d (bit (polarity n c)) := by
  obtain ⟨s,_,t,hs,hc⟩ := coverage _ n hn c
  have hdepth : depth (decide (1 < d)) ≤ d := by
    by_cases h : 1 < d <;> simp [depth,h] <;> omega
  have he : (row s).l + ((d-(row s).l).toNat : Int) = d := by omega
  rw [hc]
  exact he ▸ (seed_ready s t).grow (n := (d-(row s).l).toNat)

theorem transport (w : Witness L e 0 0 m) (i j : Nat) :
    Nonempty (Witness (L+i+j) ((e+i+j)%2) i j m) := by
  have hw := w.bounds
  induction j with
  | zero =>
    simp
    induction i with
    | zero =>
      have he : e % 2 = e := by omega
      simpa [he] using (show Nonempty (Witness L e 0 0 m) from ⟨w⟩)
    | succ i ih =>
      obtain ⟨u⟩ := ih
      have h1 : L + (i : Int) + 1 = L + (↑(i+1) : Int) := by omega
      have h2 : 1 - (e + (i : Int)) % 2 = (e + (↑(i+1) : Int)) % 2 := by omega
      have h3 : (i : Int) + 1 = (↑(i+1) : Int) := by omega
      refine ⟨?_⟩
      simpa only [h1,h2,h3] using u.first
  | succ j ih =>
    obtain ⟨u⟩ := ih
    have h1 : L+i+(j : Int)+1 = L+i+(↑(j+1) : Int) := by omega
    have h2 : 1 - (e+i+(j : Int))%2 = (e+i+(↑(j+1) : Int))%2 := by omega
    have h3 : (j : Int)+1 = (↑(j+1) : Int) := by omega
    refine ⟨?_⟩
    simpa only [h1,h2,h3] using u.second

theorem assembled (ha : 0 ≤ a) (hb : 0 ≤ b) (hl : a+b < L)
    (hm : allowed L a b m) : Nonempty (Witness L 0 a b m) := by
  obtain ⟨n,hn,c,hm⟩ := hm
  obtain ⟨w,_⟩ := ready_base (d := L-a-b) (by omega) hn c
  have h1 : L-a-b+a+b = L := by omega
  have h2 : (a.toNat : Int) = a := by omega
  have h3 : (b.toNat : Int) = b := by omega
  rw [hm]
  split
  next h =>
    have h4 : (0+a+b)%2 = 0 := by omega
    simpa only [h2,h3,h1,h4] using transport w a.toNat b.toNat
  next h =>
    have h4 : (1-0+a+b)%2 = 0 := by omega
    simpa only [h2,h3,h1,h4] using transport w.reflect a.toNat b.toNat

/-- Sharpness in every block of every patch, in the square-slot encoding.
The witness has distinct physical points, all actual checks closed,
odd weight exactly 2L+3, and precisely the requested local mask. -/
theorem sharp (ha : 0 ≤ a) (hb : 0 ≤ b) (hl : a+b < L)
    (hm : allowed L a b m) :
    ∃ ps, logical L 0 ps ∧ (ps.length : Int) = 2*L+3 ∧ meets ps a b m := by
  obtain ⟨w⟩ := assembled ha hb hl hm
  exact ⟨w.ps, w.logical, w.weight, w.hit⟩

/-! Explicit symmetric difference and its weight. -/

theorem slot_inj (a b : Int) (r s : Slot) (h : atOct a b r = atOct a b s) :
    r = s := by
  cases r <;> cases s <;> simp [atOct] at h ⊢ <;> omega

def toggle (x : Point) (ps : List Point) : List Point :=
  if x ∈ ps then ps.filter (fun p => decide (p ≠ x)) else x :: ps

def toggleAll (a b : Int) : List Slot → List Point → List Point
  | [], ps => ps
  | r :: rs, ps => toggleAll a b rs (toggle (atOct a b r) ps)

private theorem toggle_mem (x p : Point) (ps : List Point) :
    p ∈ toggle x ps ↔ (p ∈ ps ∧ p ≠ x) ∨ (p ∉ ps ∧ p = x) := by
  by_cases h : x ∈ ps <;> by_cases h' : p = x <;> simp [toggle,h,h']

private theorem toggle_distinct {ps : List Point} (h : ps.Nodup) (x : Point) :
    (toggle x ps).Nodup := by
  unfold toggle
  split
  · exact h.filter _
  · exact List.nodup_cons.mpr ⟨by assumption,h⟩

private theorem toggle_length {ps : List Point} (h : ps.Nodup) {x : Point} (hx : x ∈ ps) :
    (ps.filter (fun p => decide (p ≠ x))).length + 1 = ps.length := by
  induction ps with
  | nil => simp at hx
  | cons p ps ih =>
    obtain ⟨hp,h⟩ := List.nodup_cons.mp h
    by_cases he : p = x
    · subst p
      have heq : ps.filter (fun q => decide (q ≠ x)) = ps := by
        apply List.filter_eq_self.mpr
        intro q hq
        simp only [decide_eq_true_eq]
        intro he
        exact hp (he ▸ hq)
      rw [List.filter_cons, if_neg (by simp), heq, List.length_cons]
    · have hx' : x ∈ ps := by
        rcases List.mem_cons.mp hx with he'|hm
        · exact (he he'.symm).elim
        · exact hm
      rw [List.filter_cons, if_pos (by simp [he]), List.length_cons, List.length_cons, ih h hx']

private theorem toggleAll_mem (a b : Int) (rs : List Slot) (ps : List Point)
    (hd : rs.Nodup) (p : Point) :
    p ∈ toggleAll a b rs ps ↔
      (p ∈ ps ∧ p ∉ rs.map (atOct a b)) ∨ (p ∉ ps ∧ p ∈ rs.map (atOct a b)) := by
  induction rs generalizing ps with
  | nil => simp [toggleAll]
  | cons r rs ih =>
    obtain ⟨hr,hd⟩ := List.nodup_cons.mp hd
    rw [toggleAll, ih _ hd, toggle_mem, List.map_cons, List.mem_cons]
    by_cases he : p = atOct a b r
    · subst p
      rw [map_mem (slot_inj a b)]
      simp [hr]
    · simp [he]

private theorem toggleAll_length (a b : Int) (rs : List Slot) (ps : List Point)
    (hd : rs.Nodup) (hp : ps.Nodup) (hy : ∀ r ∈ rs, atOct a b r ∈ ps ↔ m r = true) :
    (toggleAll a b rs ps).Nodup ∧
    ((toggleAll a b rs ps).length : Int) =
      ps.length + (rs.length : Int) - 2*((rs.filter m).length : Int) := by
  induction rs generalizing ps with
  | nil => simp [toggleAll,hp]
  | cons r rs ih =>
    obtain ⟨hr,hd⟩ := List.nodup_cons.mp hd
    have hy' (s : Slot) (hs : s ∈ rs) :
        atOct a b s ∈ toggle (atOct a b r) ps ↔ m s = true := by
      have he : atOct a b s ≠ atOct a b r := fun h => hr ((slot_inj a b s r h) ▸ hs)
      simpa [toggle_mem,he] using
        hy s (List.mem_cons.mpr (.inr hs))
    have hm := hy r (by simp)
    obtain ⟨hn, hw⟩ := ih _ hd (toggle_distinct hp _) hy'
    rw [toggleAll]
    refine ⟨hn, ?_⟩
    by_cases h : m r = true
    · have hx := hm.mpr h
      have hlen := toggle_length hp hx
      simp [toggle, hx,h] at hw ⊢
      simp only [ne_eq, decide_not] at hlen
      omega
    · have hx := mt hm.mp h
      simp [toggle, hx,h] at hw ⊢
      omega

def score (m E : Mask) : Int :=
  2*(((slots.filter E).filter m).length : Int) - ((slots.filter E).length : Int)

def xorBlock (a b : Int) (ps : List Point) (E : Mask) : List Point :=
  toggleAll a b (slots.filter E) ps

theorem xorBlock_mem (a b : Int) (ps : List Point) (E : Mask) (p : Point) :
    p ∈ xorBlock a b ps E ↔
      (p ∈ ps ∧ p ∉ (slots.filter E).map (atOct a b)) ∨
      (p ∉ ps ∧ p ∈ (slots.filter E).map (atOct a b)) :=
  toggleAll_mem a b _ ps ((by decide : slots.Nodup).filter _) p

theorem sharp_cost (ha : 0 ≤ a) (hb : 0 ≤ b) (hl : a+b < L)
    (hm : allowed L a b m) (E : Mask) :
    ∃ ps, logical L 0 ps ∧ (ps.length : Int) = 2*L+3 ∧ meets ps a b m ∧
      (xorBlock a b ps E).Nodup ∧
      ((xorBlock a b ps E).length : Int) = 2*L+3 - score m E := by
  obtain ⟨ps,hps,hw,hy⟩ := sharp ha hb hl hm
  obtain ⟨hn,hx⟩ := toggleAll_length a b (slots.filter E) ps
    ((by decide : slots.Nodup).filter _) hps.1 (m := m) (fun r _ => hy r)
  refine ⟨ps,hps,hw,hy,hn,?_⟩
  unfold xorBlock score
  omega

/-- Select a maximizing shape without assuming that a maximum exists. -/
def orient (a b : Int) (n : Nat) (c : Bool) : Mask :=
  if (a+b)%2 = 0 then bit (polarity n c) else reflected (bit (polarity n c))

def choices (L a b : Int) : List Mask :=
  (bases (decide (1 < L-a-b))).flatMap
    (fun n => [orient a b n false, orient a b n true])

theorem mem_choices : m ∈ choices L a b ↔ allowed L a b m := by
  simp only [choices, List.mem_flatMap, List.mem_cons, List.not_mem_nil, or_false]
  constructor
  · rintro ⟨n,hn,h | h⟩
    · exact ⟨n,hn,false,h⟩
    · exact ⟨n,hn,true,h⟩
  · rintro ⟨n,hn,c,h⟩
    cases c
    · exact ⟨n,hn,.inl h⟩
    · exact ⟨n,hn,.inr h⟩

def best (E x : Mask) : List Mask → Mask
  | [] => x
  | y :: ys =>
    let z := best E x ys
    if score y E ≤ score z E then z else y

theorem best_spec (E x : Mask) (xs : List Mask) :
    best E x xs ∈ x :: xs ∧ ∀ m ∈ x :: xs, score m E ≤ score (best E x xs) E := by
  induction xs with
  | nil => simp [best]
  | cons y ys ih =>
    obtain ⟨hin,hmax⟩ := ih
    simp only [best]
    split
    next h =>
      constructor
      · rcases List.mem_cons.mp hin with he | ht
        · exact List.mem_cons.mpr (.inl he)
        · exact List.mem_cons.mpr (.inr (List.mem_cons.mpr (.inr ht)))
      · intro m hm
        simp only [List.mem_cons] at hm
        rcases hm with rfl | rfl | ht
        · exact hmax _ (by simp)
        · exact h
        · exact hmax _ (by simp [ht])
    next h =>
      refine ⟨by simp, ?_⟩
      intro m hm
      have hl : score (best E x ys) E ≤ score y E := by omega
      simp only [List.mem_cons] at hm
      rcases hm with he | he | ht
      · exact Int.le_trans (hmax m (by simp [he])) hl
      · simp [he]
      · exact Int.le_trans (hmax m (by simp [ht])) hl

def maximizer (L a b : Int) (E : Mask) : Mask :=
  best E (orient a b 0x56 false) (choices L a b)

def toll (L a b : Int) (E : Mask) : Int := score (maximizer L a b E) E

theorem toll_spec (L a b : Int) (E : Mask) :
    allowed L a b (maximizer L a b E) ∧
      ∀ m, allowed L a b m → score m E ≤ toll L a b E := by
  obtain ⟨hin,hmax⟩ := best_spec E (orient a b 0x56 false) (choices L a b)
  constructor
  · apply mem_choices.mp
    rcases List.mem_cons.mp hin with he | ht
    · unfold maximizer
      rw [he]
      apply mem_choices.mpr
      have hs (t : Bool) : 0x56 ∈ bases t := by cases t <;> decide
      exact ⟨0x56,hs _,false,rfl⟩
    · exact ht
  · intro m hm
    exact hmax m (List.mem_cons.mpr (.inr (mem_choices.mpr hm)))

/-- The single-block upper bound d - T_f(E). No lower bound is
assumed or established in this file. -/
theorem sharp_toll (ha : 0 ≤ a) (hb : 0 ≤ b) (hl : a+b < L) (E : Mask) :
    ∃ ps, logical L 0 ps ∧ (ps.length : Int) = 2*L+3 ∧
      (∀ F, actual L 0 F → (intersection L F ps).length % 2 = 0) ∧
      (xorBlock a b ps E).Nodup ∧
      ((xorBlock a b ps E).length : Int) = 2*L+3 - toll L a b E := by
  obtain ⟨ps,hp,hw,_,hn,hx⟩ := sharp_cost ha hb hl (toll_spec L a b E).1 E
  exact ⟨ps,hp,hw,closed_checks hp,hn,hx⟩

end Sharp

#print axioms Sharp.sharp_toll
