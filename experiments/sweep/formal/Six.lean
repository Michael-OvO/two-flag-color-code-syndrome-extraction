import Active
import Four

/-! Equivalence of the six-event CNOT scan and the four-body toggle model. -/
namespace TwoFlag.Chain

private def keep4 (b : Bool) (q : Sharp.Point) (xs : List Sharp.Point) :=
  if b then q :: xs else xs

/-- The first four slots are the data events in their given order.
    As in Four.data, a malformed support selects no points. -/
def fourPoints (ps : List Sharp.Point) (m : Mask) : List Sharp.Point :=
  match ps with
  | [a,b,c,d] => keep4 m.v0 a (keep4 m.v1 b (keep4 m.v2 c (keep4 m.v3 d [])))
  | _ => []

private theorem keep4_sub (b : Bool) (q : Sharp.Point) {xs ys : List Sharp.Point}
    (h : xs.Sublist ys) : (keep4 b q xs).Sublist (q :: ys) := by
  cases b
  · exact h.cons q
  · exact h.cons₂ q

theorem four_sub (ps : List Sharp.Point) (m : Mask) : (fourPoints ps m).Sublist ps := by
  unfold fourPoints
  split
  · exact keep4_sub _ _ (keep4_sub _ _ (keep4_sub _ _ (keep4_sub _ _ (List.nil_sublist []))))
  · exact List.nil_sublist _

private theorem keep4_weight (b : Bool) (q : Sharp.Point) (xs : List Sharp.Point) :
    ((keep4 b q xs).length : Int) = (xs.length : Int) + bit b := by
  cases b <;> simp [keep4,bit]

theorem four_weight (ps : List Sharp.Point) (m : Mask) :
    ((fourPoints ps m).length : Int) ≤ m.weight := by
  have h (b : Bool) := bit_nonneg b
  have h₀ := h m.v0
  have h₁ := h m.v1
  have h₂ := h m.v2
  have h₃ := h m.v3
  have h₄ := h m.v4
  have h₅ := h m.v5
  have h₆ := h m.v6
  have h₇ := h m.v7
  unfold fourPoints Mask.weight
  split <;> simp only [keep4_weight,List.length_nil] <;> omega

private theorem keep4_mem (b : Bool) (p q : Sharp.Point) (xs : List Sharp.Point)
    (h : q ∉ xs) : decide (p ∈ keep4 b q xs) =
      if p = q then b else decide (p ∈ xs) := by
  by_cases he : p = q
  · subst p
    cases b <;> simp [keep4,h]
  · cases b <;> simp [keep4,he]

private theorem selected_four (a b c d : Sharp.Point) (hd : [a,b,c,d].Nodup)
    (m : Mask) (p : Sharp.Point) :
    decide (p ∈ fourPoints [a,b,c,d] m) =
      if p = a then m.v0 else if p = b then m.v1 else
      if p = c then m.v2 else if p = d then m.v3 else false := by
  simp only [List.nodup_cons] at hd
  unfold fourPoints
  rw [keep4_mem, keep4_mem, keep4_mem, keep4_mem]
  · simp
  · simp
  · exact fun h => hd.2.2.1 ((keep4_sub _ _ (List.nil_sublist [])).subset h)
  · exact fun h => hd.2.1 ((keep4_sub _ _ (keep4_sub _ _ (List.nil_sublist []))).subset h)
  · exact fun h => hd.1 ((keep4_sub _ _
      (keep4_sub _ _ (keep4_sub _ _ (List.nil_sublist [])))).subset h)

theorem four_mismatch {ps : List Sharp.Point} (hd : ps.Nodup)
    (u v : Mask) (p : Sharp.Point) :
    decide (p ∈ fourPoints ps (mismatch u v)) =
      (decide (p ∈ fourPoints ps u) ^^ decide (p ∈ fourPoints ps v)) := by
  rcases ps with _ | ⟨a, _ | ⟨b, _ | ⟨c, _ | ⟨d, _ | ⟨e,t⟩⟩⟩⟩⟩ <;>
    try rfl
  rw [selected_four _ _ _ _ hd, selected_four _ _ _ _ hd, selected_four _ _ _ _ hd]
  repeat' first | rfl | split

private theorem scan_four (a b c d e f : Bool) :
    (∀ ps, fourPoints ps (switched six [a,b,c,d,e,f]) = (Four.mk a b c d e f).data ps) ∧
    toll six [a,b,c,d,e,f] = ((Four.mk a b c d e f).price : Int) := by
  constructor
  · have h : switched six [a,b,c,d,e,f] =
        ⟨a,a ^^ b ^^ c,a ^^ b ^^ c ^^ d,a ^^ b ^^ c ^^ d ^^ e ^^ f,false,false,false,false⟩ := by
      simp [switched,six,Gadget.scan]
    intro ps
    rw [h]
    rcases ps with _ | ⟨_, _ | ⟨_, _ | ⟨_, _ | ⟨_, _ | ⟨_,_⟩⟩⟩⟩⟩ <;> rfl
  · have cast (x : Bool) : (x.toNat : Int) = bit x := by cases x <;> rfl
    change toll six [a,b,c,d,e,f] =
      ((a.toNat + b.toNat + c.toNat + d.toNat + e.toNat + f.toNat +
        ((a ^^ b) ^^ (a ^^ b ^^ c ^^ d ^^ e)).toNat : Nat) : Int)
    simp [toll,six,Gadget.scan,Gadget.flips,cast,Int.add_assoc,show bit false = 0 by rfl]

theorem six_four (bs : List Bool) (h : bs.length = six.length) :
    ∃ s : Four, (∀ ps, fourPoints ps (switched six bs) = s.data ps) ∧
      toll six bs = (s.price : Int) := by
  rcases bs with _ | ⟨a, _ | ⟨b, _ | ⟨c, _ | ⟨d, _ | ⟨e, _ | ⟨f,t⟩⟩⟩⟩⟩⟩ <;> simp [six] at h
  subst t
  exact ⟨⟨a,b,c,d,e,f⟩, scan_four a b c d e f⟩

theorem four_six (s : Four) :
    ∃ bs : List Bool, bs.length = six.length ∧
      (∀ ps, fourPoints ps (switched six bs) = s.data ps) ∧ toll six bs = (s.price : Int) := by
  rcases s with ⟨a,b,c,d,e,f⟩
  exact ⟨[a,b,c,d,e,f],rfl,scan_four a b c d e f⟩

end TwoFlag.Chain
