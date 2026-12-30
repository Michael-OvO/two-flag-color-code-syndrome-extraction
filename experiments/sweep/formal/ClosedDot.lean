import Raw

/-! Closure of the syndrome equations under arbitrary integer combinations. -/
namespace TwoFlag.Chain
open Sharp Sharp.Face

/-- A finite superset of faces incident to the support. Duplicates are harmless. -/
private def nearby (p : Point) : List Face :=
  [sq p.i p.j, oct p.i p.j, oct (p.i-1) p.j,
    oct p.i (p.j-1), oct (p.i-1) (p.j-1)]

private theorem dot_vanish (ys : List Point) (f : Face → Int)
    (hz : ∀ F ∈ ys.flatMap nearby, f F = 0) : dot f ys = 0 := by
  induction ys with
  | nil => rfl
  | cons p ps ih =>
    have h := ih (fun F hF => hz F (by simp [hF]))
    have hp (F : Face) (hF : F ∈ nearby p) : f F = 0 := hz F (by simp [hF])
    rw [dot,h]
    have h1 := hp (sq p.i p.j) (by simp [nearby])
    have h2 := hp (oct p.i p.j) (by simp [nearby])
    have h3 := hp (oct (p.i-1) p.j) (by simp [nearby])
    have h4 := hp (oct p.i (p.j-1)) (by simp [nearby])
    have h5 := hp (oct (p.i-1) (p.j-1)) (by simp [nearby])
    simp [value,h1,h2,h3,h4,h5]
    cases p.k <;> rfl

private def without (f : Face → Int) (F G : Face) : Int :=
  if F = G then 0 else f G

private theorem dot_decompose (ys : List Point) (f : Face → Int) (F : Face) :
    dot f ys = dot (without f F) ys + f F * dot (Sharp.unit F) ys := by
  have h (G : Face) : f G = without f F G + f F * Sharp.unit F G := by
    by_cases h : F = G <;> simp [without,Sharp.unit,h]
  have hv (p : Point) :
      value f p = value (without f F) p + f F * value (Sharp.unit F) p := by
    have h1 := h (sq p.i p.j)
    have h2 := h (oct p.i p.j)
    have h3 := h (oct (p.i-1) p.j)
    have h4 := h (oct p.i (p.j-1))
    have h5 := h (oct (p.i-1) (p.j-1))
    cases hk : p.k <;> simp [value,hk,Int.mul_add] <;> omega
  induction ys with
  | nil => simp [dot]
  | cons p ps ih =>
    rw [dot, dot, dot, Int.mul_add, hv, ih]
    omega

/-- Any test function supported on actual checks pairs evenly with a logical.
Peel off the coefficient of each face touched by the finite support. -/
theorem closedDot {L : Nat} {ys : List Sharp.Point} (h : Sharp.logical L 0 ys)
    (f : Sharp.Face → Int) (hf : ∀ F, ¬Sharp.actual L 0 F → f F = 0) :
    Sharp.dot f ys % 2 = 0 := by
  suffices ∀ fs : List Face, (∀ F ∈ ys.flatMap nearby, F ∉ fs → f F = 0) →
      dot f ys % 2 = 0 by
    exact this (ys.flatMap nearby) (fun _ hF hn => (hn hF).elim)
  intro fs
  induction fs generalizing f with
  | nil =>
    intro hz
    rw [dot_vanish ys f (fun F hF => hz F hF (by simp))]
    rfl
  | cons F fs ih =>
    intro hz
    have hrest : dot (without f F) ys % 2 = 0 := by
      apply ih
      · intro G hn
        simp [without,hf G hn]
      · intro G hG hnot
        by_cases hFG : F = G
        · simp [without,hFG]
        · have hzero := hz G hG (by simp [Ne.symm hFG,hnot])
          simp [without,hzero]
    rw [dot_decompose ys f F, Int.add_emod, hrest]
    by_cases hF : actual L 0 F
    · rw [Int.mul_emod, h.2.2.2 F hF]
      simp
    · simp [hf F hF]

end TwoFlag.Chain
