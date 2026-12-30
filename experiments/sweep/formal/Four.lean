import Raw

namespace TwoFlag.Chain

/-- Each bit toggles the syndrome ancilla immediately before the corresponding
    event in the order D0, F, D1, D2, F, D3. Both F events use the same flag. -/
structure Four where
  d0 : Bool
  f0 : Bool
  d1 : Bool
  d2 : Bool
  f1 : Bool
  d3 : Bool
  deriving DecidableEq, Repr

namespace Four

private def firstFlag (s : Four) := s.d0 ^^ s.f0
private def firstMiddle (s : Four) := s.firstFlag ^^ s.d1
private def secondMiddle (s : Four) := s.firstMiddle ^^ s.d2
private def secondFlag (s : Four) := s.secondMiddle ^^ s.f1

private def keep (b : Bool) (q : Sharp.Point) (qs : List Sharp.Point) :=
  if b then q :: qs else qs

/-- Keep precisely the affected positions of a four-point support, in order. -/
def data (s : Four) (qs : List Sharp.Point) : List Sharp.Point :=
  match qs with
  | [a,b,c,d] =>
    keep s.d0 a (keep s.firstMiddle b (keep s.secondMiddle c
      (keep (s.secondFlag ^^ s.d3) d [])))
  | _ => []

/-- Each toggle costs one. The XOR of the two flag encounters is the
    single residual flag bit that must be cancelled. -/
def price (s : Four) : Nat :=
  s.d0.toNat + s.f0.toNat + s.d1.toNat + s.d2.toNat + s.f1.toNat + s.d3.toNat +
    (s.firstFlag ^^ s.secondFlag).toNat

private theorem keep_sub (b : Bool) (q : Sharp.Point) {xs ys : List Sharp.Point}
    (h : xs.Sublist ys) : (keep b q xs).Sublist (q :: ys) := by
  cases b
  · exact h.cons q
  · exact h.cons₂ q

theorem sub (s : Four) (qs : List Sharp.Point) : (s.data qs).Sublist qs := by
  unfold data
  split
  · exact keep_sub _ _ (keep_sub _ _ (keep_sub _ _ (keep_sub _ _ (List.nil_sublist []))))
  · exact List.nil_sublist _

private theorem keep_length (b : Bool) (q : Sharp.Point) (qs : List Sharp.Point) :
    (keep b q qs).length = qs.length + b.toNat := by
  cases b <;> rfl

theorem neutral (s : Four) {qs : List Sharp.Point} (hq : qs.length = 4) :
    (s.data qs).length ≤ s.price ∨ 4 ≤ s.price + (s.data qs).length := by
  rcases qs with _ | ⟨a, _ | ⟨b, _ | ⟨c, _ | ⟨d, t⟩⟩⟩⟩ <;> simp at hq
  subst t
  simp only [data, keep_length, List.length_nil]
  rcases s with ⟨u,v,w,x,y,z⟩
  cases u <;> cases v <;> cases w <;> cases x <;> cases y <;> cases z <;> decide

end Four
end TwoFlag.Chain
