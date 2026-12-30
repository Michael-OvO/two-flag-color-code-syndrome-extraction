import CompactCases

namespace TwoFlag.Chain.Examples

/-- Parity of the total ancilla activity minus the number of switches. -/
def oddTrail (bs : List Bool) : Bool :=
  decide ((runDist bs (List.replicate 12 false) false false - Gadget.flips bs) % 2 = 1)

def final21 : List (List Bool) := shortlist.filter oddTrail

theorem final21_size : final21.length = 21 := by decide +kernel

theorem final21_nodup : final21.Nodup := shortlist_nodup.filter _

theorem final21_width {bs : List Bool} (h : bs ∈ final21) : bs.length = 12 :=
  shortlist_width (List.mem_filter.mp h).1

private def oneAway (bs cs : List Bool) : Bool :=
  decide (runDist bs cs false false = 1 ∧ Gadget.flips cs = Gadget.flips bs)

private theorem checked :
    shortlist.all (fun bs => bs == List.replicate 12 false || oddTrail bs ||
      final21.any (oneAway bs)) = true := by decide +kernel

/-- Every nonempty even-parity candidate has an odd-parity neighbor
with the same switch count differing in exactly one ancilla level. -/
theorem covers21 {bs : List Bool} (h : bs ∈ shortlist)
    (he : (runDist bs (List.replicate 12 false) false false - Gadget.flips bs) % 2 = 0)
    (hne : bs ≠ List.replicate 12 false) :
    ∃ cs ∈ final21, runDist bs cs false false = 1 ∧ Gadget.flips cs = Gadget.flips bs := by
  have test := List.all_eq_true.mp checked bs h
  have bad : oddTrail bs = false := by rw [oddTrail, he]; rfl
  simp only [Bool.or_eq_true, beq_iff_eq] at test
  have near := test.resolve_left (fun hx => Bool.false_ne_true (bad.symm.trans (hx.resolve_left hne)))
  obtain ⟨cs, hin, hc⟩ := List.any_eq_true.mp near
  exact ⟨cs, hin, of_decide_eq_true hc⟩

theorem split21 {bs : List Bool} (h : bs ∈ shortlist) :
    bs = List.replicate 12 false ∨ bs ∈ final21 ∨
      ((runDist bs (List.replicate 12 false) false false - Gadget.flips bs) % 2 = 0 ∧
       ∃ cs ∈ final21, runDist bs cs false false = 1 ∧ Gadget.flips cs = Gadget.flips bs) := by
  by_cases hz : bs = List.replicate 12 false
  · exact Or.inl hz
  right
  by_cases he : (runDist bs (List.replicate 12 false) false false - Gadget.flips bs) % 2 = 0
  · exact Or.inr ⟨he, covers21 h he hz⟩
  · exact Or.inl (List.mem_filter.mpr ⟨h, decide_eq_true (by omega)⟩)

#print axioms split21

end TwoFlag.Chain.Examples
