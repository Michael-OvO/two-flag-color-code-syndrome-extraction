import AuditComplete

namespace TwoFlag.Chain.Examples

/-- Hamming distance of two trails of ancilla levels, starting at u and v. -/
def runDist : List Bool → List Bool → Bool → Bool → Int
  | b :: bs, c :: cs, u, v =>
    bit ((u ^^ b) ^^ (v ^^ c)) + runDist bs cs (u ^^ b) (v ^^ c)
  | _, _, _, _ => 0

/-- n internal positions remain. Wait for k zeros before another switch. -/
private def spaced : Nat → Nat → List (List Bool)
  | 0, _ => [[]]
  | n+1, k => (spaced n (k-1)).map (false :: ·) ++
      if k = 0 then (spaced n 2).map (true :: ·) else []

/-- Positions 2 through 10 inclusive, with consecutive switches at least
three positions apart. The empty selection occurs once. -/
def shortlist : List (List Bool) :=
  (spaced 9 0).map fun xs => false :: false :: (xs ++ [false])

theorem shortlist_size : shortlist.length = 41 := by decide +kernel

theorem shortlist_width {bs : List Bool} (h : bs ∈ shortlist) : bs.length = 12 := by
  have h₀ : shortlist.all (fun xs => xs.length == 12) = true := by decide +kernel
  exact eq_of_beq (List.all_eq_true.mp h₀ bs h)

theorem shortlist_nodup : shortlist.Nodup := by decide +kernel

-- A close pair creates a run of length one or two, paid by the two
-- removed switches. The starting phase absorbs a switch at position 0
-- or 1, while a switch at the last position affects a single level.
private def trim : List Bool → List Bool
  | [] => []
  | true :: true :: xs => false :: false :: trim xs
  | true :: false :: true :: xs => false :: false :: false :: trim xs
  | b :: xs => b :: trim xs

private def project (bs : List Bool) : List Bool :=
  false :: false :: (trim ((bs.drop 2).take 9) ++ [false])

private def phase (bs : List Bool) : Bool := bs[0]?.getD false ^^ bs[1]?.getD false

private def covered (bs : List Bool) : Bool :=
  let cs := project bs
  decide (cs ∈ shortlist ∧ runDist bs cs false (phase bs) + Gadget.flips cs ≤ Gadget.flips bs)

set_option maxHeartbeats 4000000 in
private theorem allCovered : audit covered 12 3 [] = true := by decide +kernel

private theorem flipRev (xs : List Bool) : Gadget.flips xs.reverse = Gadget.flips xs := by
  have app (ys zs : List Bool) :
      Gadget.flips (ys ++ zs) = Gadget.flips ys + Gadget.flips zs := by
    induction ys with
    | nil => simp [Gadget.flips]
    | cons b ys ih =>
      change bit b + Gadget.flips (ys ++ zs) = bit b + Gadget.flips ys + Gadget.flips zs
      omega
  induction xs with
  | nil => rfl
  | cons b xs ih =>
    rw [List.reverse_cons, app, ih]
    simp [Gadget.flips, Int.add_comm]

private theorem leaf (xs ys : List Bool) (k : Nat)
    (h : audit covered xs.length k ys = true) (budget : Gadget.flips xs ≤ k) :
    covered (xs.reverse ++ ys) = true := by
  induction xs generalizing ys k with
  | nil => exact h
  | cons b xs ih =>
    rw [List.reverse_cons, List.append_assoc]
    simp only [List.length_cons, audit, Bool.and_eq_true, Bool.or_eq_true, beq_iff_eq] at h
    change bit b + Gadget.flips xs ≤ k at budget
    cases b
    · exact ih (false :: ys) k h.1 (by simp [bit] at budget; omega)
    · have nn : 0 ≤ Gadget.flips xs := by
        clear ih h budget
        induction xs with
        | nil => exact Int.le_refl _
        | cons b xs ih => exact Int.add_nonneg (bit_nonneg _) ih
      have hk : k ≠ 0 := by simp [bit] at budget; omega
      exact ih (true :: ys) (k-1) (h.2.resolve_left hk) (by simp [bit] at budget; omega)

theorem covers {bs : List Bool} (hw : bs.length = 12) (hk : Gadget.flips bs ≤ 3) :
    ∃ cs ∈ shortlist, ∃ a : Bool,
      runDist bs cs false a + Gadget.flips cs ≤ Gadget.flips bs := by
  have ok := leaf bs.reverse [] 3 (by rw [List.length_reverse, hw]; exact allCovered)
    (by rw [flipRev]; exact hk)
  rw [List.reverse_reverse, List.append_nil] at ok
  unfold covered at ok
  exact ⟨project bs, (of_decide_eq_true ok).1, phase bs, (of_decide_eq_true ok).2⟩

#print axioms covers

end TwoFlag.Chain.Examples
