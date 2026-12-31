import Errors

/-! When the cheaper error costs at most one, complement it to weight at most
four. It is either within the ordinary Hamming budget or a special triple.
Both cases admit a score bound for every second operand, with no mask table. -/
set_option autoImplicit false
namespace Spec
open TwoFlag.Chain (Mask Pays Slot score bit extra bit_nonneg bit_le_one bit_not)

def closed (last : Bool) (n m : Nat) : Bool :=
  let A := allMasks.filter (fine last n)
  let B := allMasks.filter (fine last m)
  A.all fun u => B.all fun v => fine last (n+m) (plus u v)

namespace Closure

/-- The five scores sum to eight times the red count minus three times
the weight. Each score has the parity of the weight. Under the stated
budget each term is zero at even weight and ±1 at odd weight. -/
theorem short_core {v : Mask} {n : Nat} {l : Bool} (p : Pays v n l)
    (cost : n ≤ 1 ∨ n ≤ 2 ∧ (v.weight = 3 ∨ v.weight = 5))
    (lo : 2 ≤ v.weight) (hi : v.weight ≤ 6) (t : Bool) (ht : l = true → t = true) :
    let red := bit v.v3 + bit v.v5 + bit (if t then v.v7 else v.v6)
    (v.weight = 3 ∧ red = 1) ∨ (v.weight = 5 ∧ red = 2) := by
  have bound (i : Slot) : -(v.weight % 2) ≤ score v t i ∧ score v t i ≤ v.weight % 2 := by
    have h := p t ht i
    simp only [score] at h ⊢
    omega
  let red := bit v.v3 + bit v.v5 + bit (if t then v.v7 else v.v6)
  have sum : -5 * (v.weight % 2) ≤ 8 * red - 3 * v.weight ∧
      8 * red - 3 * v.weight ≤ 5 * (v.weight % 2) := by
    have a := bound .zero
    have b := bound .one
    have c := bound .two
    have d := bound .four
    have e := bound .last
    cases t <;>
      simp only [score, extra, if_true, Bool.false_eq_true, if_false, Mask.weight, red] at a b c d e ⊢ <;> omega
  omega

/-- At cost at most one the only light support over budget is a triple. -/
theorem triple_core {u : Mask} {n : Nat} {l : Bool} (p : Pays u n l)
    (hn : n ≤ 1) (lo : (n : Int) < u.weight) (hi : u.weight ≤ 4)
    (t : Bool) (ht : l = true → t = true) :
    n = 1 ∧ u.weight = 3 ∧ bit u.v3 + bit u.v5 + bit (if t then u.v7 else u.v6) = 1 := by
  have h := p t ht .zero
  simp only [score] at h
  have := short_core p (.inl hn) (by omega) (by omega) t ht
  omega

/-- The endpoints 6,7 and one member of the pair 0,1 (if outer) or 2,4. -/
def triple (a outer : Bool) : Mask :=
  ⟨a && outer, !a && outer, a && !outer, false, !a && !outer, false, true, true⟩

theorem swap_weight (u : Mask) : u.swap.weight = u.weight := by
  simp only [Mask.weight, Mask.swap]
  omega

theorem flip_weight (u : Mask) : u.flip.weight = 8 - u.weight := by
  simp only [Mask.weight, Mask.flip, bit_not]
  omega

theorem flip_plus (u v : Mask) : plus u.flip v = (plus u v).flip := by simp [plus, Mask.flip]

theorem pays_flip (v : Mask) (n : Nat) (l : Bool) : Pays v.flip n l ↔ Pays v n l := by
  simp only [Pays, TwoFlag.Chain.score_flip]
  constructor <;> intro p b hb i <;> have h := p b hb i <;> omega

/-- The two endpoint bits agree. If both cannot vanish, they give two
points of the triple and the remaining point is one of 0,1,2,4. -/
theorem interior_triple {u : Mask} {n : Nat} (p : Pays u n false)
    (hn : n ≤ 1) (lo : (n : Int) < u.weight) (hi : u.weight ≤ 4)
    (exc : u.weight = 3 → bit u.v3 + bit u.v5 = 1 → u.v6 = false → u.v7 = false → False) :
    n = 1 ∧ ∃ a b, u = triple a b := by
  obtain ⟨one,w,x⟩ := triple_core p hn lo hi true (by simp)
  have y := (triple_core p hn lo hi false (by simp)).2.2
  simp only [if_true, Bool.false_eq_true, if_false] at x y
  have same : ∀ a b : Bool, bit a = bit b → a = b := by decide
  have eq : u.v6 = u.v7 := same _ _ (by omega)
  have e7 : u.v7 = true := by
    cases f : u.v7 with
    | true => rfl
    | false => exact (exc w (by simpa [f,bit] using x) (eq.trans f) f).elim
  have e6 := eq.trans e7
  have empty : ∀ a b : Bool, bit a + bit b + bit true = 1 →
      a = false ∧ b = false := by decide
  rw [e7] at x
  obtain ⟨e3,e5⟩ := empty _ _ x
  have singleton : ∀ a b c d : Bool, bit a + bit b + bit c + bit d = 1 →
      ⟨a,b,c,false,d,false,true,true⟩ = triple (a || c) (a || b) := by
    simp only [triple, Mask.mk.injEq]
    decide
  refine ⟨one,u.v0 || u.v2,u.v0 || u.v1,?_⟩
  change (⟨u.v0,u.v1,u.v2,u.v3,u.v4,u.v5,u.v6,u.v7⟩ : Mask) = _
  rw [e3,e5,e6,e7]
  apply singleton
  simp only [Mask.weight,e3,e5,e6,e7,show bit true = 1 by rfl,show bit false = 0 by rfl] at w
  omega

/-- The swapped test excludes the pair 2,4. A triple missing the endpoints
would meet each other pair in one point, contradicting the split test. -/
private theorem classify {u : Mask} {n : Nat} {last : Bool} (h : fine last n u = true)
    (hn : n ≤ 1) (lo : (n : Int) < u.weight) (hi : u.weight ≤ 4) :
    n = 1 ∧ ∃ a, u = triple a true := by
  rw [fine_iff] at h
  have sw := (triple_core h.1.2 hn (by rwa [swap_weight]) (by rwa [swap_weight]) true (by simp)).2.2
  simp only [Mask.swap, if_true] at sw
  have exc (w : u.weight = 3) (c : bit u.v3 + bit u.v5 = 1)
      (x : u.v6 = false) (y : u.v7 = false) : False := by
    have eq : ∀ a b : Bool, (a ^^ b) = true ↔ bit a + bit b = 1 := by decide
    have hs : split u = true := by
      simp only [Mask.weight,x,y,show bit false = 0 by rfl] at w sw
      simp only [split, Bool.and_eq_true, eq, x,y, Bool.xor_self, Bool.not_false, and_true]
      omega
    exact Bool.noConfusion (hs.symm.trans (h.2.resolve_left (by omega)))
  obtain ⟨one,a,b,e⟩ := interior_triple h.1.1 hn lo hi exc
  refine ⟨one,a,?_⟩
  cases b
  · rw [e] at sw
    cases a <;> simp [triple,bit] at sw
  · exact e

/-- Toggling a mask changes each signed score by at most its weight. -/
theorem light_pays {u v : Mask} {n m : Nat} {l : Bool}
    (hw : u.weight ≤ (n : Int)) (p : Pays v m l) :
    Pays (plus u v) (n+m : Nat) l := by
  intro t ht i
  have h := p t ht i
  have step : ∀ a b : Bool, bit (a ^^ b) - bit b ≤ bit a ∧ bit b - bit (a ^^ b) ≤ bit a := by decide
  have h₀ := step u.v0 v.v0
  have h₁ := step u.v1 v.v1
  have h₂ := step u.v2 v.v2
  have h₃ := step u.v3 v.v3
  have h₄ := step u.v4 v.v4
  have h₅ := step u.v5 v.v5
  have h₆ := step u.v6 v.v6
  have h₇ := step u.v7 v.v7
  cases t <;> cases i <;>
    simp only [score, extra, plus, Mask.weight, Bool.false_eq_true, if_false, if_true] at h hw ⊢ <;> omega

/-- A triple reverses the endpoint choice. Its new score differs by one from
an old score or its negative. We only need the swapped output for the pair 0,1. -/
theorem triple_pays {v : Mask} {m : Nat} (p : Pays v m false)
    (a outer r last : Bool) (ok : r = true → outer = true) :
    Pays (if r then (plus (triple a outer) v).swap else plus (triple a outer) v) (1+m : Nat) last := by
  intro t _ i
  let u := if r then (plus (triple a outer) v).swap else plus (triple a outer) v
  let k : Slot := if outer then (if a ^^ r then .zero else .one)
                  else (if a then .two else .four)
  have h := p (!t) (by simp) k
  have eq : score u t i = (if r then -score v (!t) k else score v (!t) k) - 1 +
      2 * bit (extra u t i) := by
    cases r <;> cases outer <;> cases a <;> cases t <;>
      simp [score, Mask.weight, Mask.swap, extra, u, k, plus, triple, bit_not] at ok ⊢ <;> grind only
  change -((1+m : Nat) : Int) ≤ score u t i ∧ score u t i ≤ ((1+m : Nat) : Int)
  have lo := bit_nonneg (extra u t i)
  have hi := bit_le_one (extra u t i)
  split at eq <;> omega

private theorem fine_flip (u : Mask) (n : Nat) (last : Bool) :
    fine last n u.flip = true ↔ fine last n u = true := by
  have hs : split u.flip = split u := by simp [split, Mask.flip]
  rw [fine_iff, fine_iff, pays_flip, hs, show u.flip.swap = u.swap.flip by rfl, pays_flip]

theorem zero_plus {u : Mask} (hw : u.weight ≤ 0) (v : Mask) : plus u v = v := by
  have cast (b : Bool) : bit b = (b.toNat : Int) := by cases b <;> rfl
  simp [Mask.weight, cast, ← Int.natCast_add, and_assoc] at hw
  obtain ⟨h₀,h₁,h₂,h₃,h₄,h₅,h₆,h₇⟩ := hw
  simp [plus, h₀,h₁,h₂,h₃,h₄,h₅,h₆,h₇]

private theorem combine {u v : Mask} {last : Bool} {n m : Nat}
    (hu : fine last n u = true) (hv : fine last m v = true)
    (hn : n ≤ 1) (hm : n ≤ m) (hw : u.weight ≤ 4) :
    fine last (n+m) (plus u v) = true := by
  by_cases h : u.weight ≤ n
  · by_cases z : n = 0
    · subst n
      rw [Nat.zero_add, zero_plus (by simpa using h)]
      exact hv
    rw [fine_iff] at hv ⊢
    have hs : u.swap.weight ≤ n := by rwa [swap_weight]
    exact ⟨⟨light_pays h hv.1.1, light_pays (v := v.swap) (u := u.swap) hs hv.1.2⟩, .inl (by omega)⟩
  · obtain ⟨rfl, a, he⟩ := classify hu hn (by omega) hw
    rw [he, fine_iff]
    have p := ((fine_iff _ _ _).mp hv).1.1
    exact ⟨⟨triple_pays p a true false false (by simp),
      triple_pays p a true true last (by simp)⟩, .inl (by omega)⟩

/-- Only the cheaper operand needs to be reduced to weight at most four. -/
theorem combine_light {u v : Mask} {last : Bool} {n m : Nat}
    (hu : fine last n u = true) (hv : fine last m v = true)
    (hn : n ≤ 1) (hm : n ≤ m) : fine last (n+m) (plus u v) = true := by
  by_cases hw : u.weight ≤ 4
  · exact combine hu hv hn hm hw
  · have f := combine ((fine_flip _ _ _).mpr hu) hv hn hm (by rw [flip_weight]; omega)
    rwa [flip_plus, fine_flip] at f

end Closure

open Closure in
theorem closed_small : ∀ last, ∀ x ∈ [(0,0),(0,1),(0,2),(0,3),(1,1),(1,2)], closed last x.1 x.2 = true := by
  rintro last ⟨n,m⟩ h
  simp only [List.mem_cons, List.not_mem_nil, or_false, Prod.mk.injEq] at h
  simp only [closed, List.all_eq_true, List.mem_filter]
  rintro u ⟨_,hu⟩ v ⟨_,hv⟩
  exact combine_light hu hv (by omega) (by omega)

theorem plus_comm (u v : Mask) : plus u v = plus v u := by simp only [plus, Bool.xor_comm]

end Spec
