/-
  Each of the twenty-one tests is individually necessary at every odd
  distance at least five, even for flag placements with nonempty windows.
  A witness for a test fails it already at L = 1 and passes all other
  twelve-bit selections even at L = 3. The checks below use only kernel
  reduction on the concrete lists and the soundness of the 299-leaf audit.
-/
import CompactParity
import AuditComplete

namespace TwoFlag.Chain.Examples
open Sharp.Slot Target

private def dataEvent : Target → Bool
  | .data _ => true
  | .flag _ => false

/-- The first flag appearing in the schedule has label 1 (false).
Each flag has a data event strictly between its two appearances.
Gadget.layout already ensures eight distinct data events and two
occurrences of each flag. -/
def admissible (S : Gadget) : Bool :=
  let between := fun (f : Bool) =>
    let afterFirst := ((S.events.dropWhile (· != .flag f)).drop 1)
    (afterFirst.takeWhile (· != .flag f)).any dataEvent
  (S.events.dropWhile dataEvent).head? == some (.flag false) &&
    between false && between true

private def singlesOut (bs : List Bool) : Prop :=
  ∃ S : Gadget, admissible S = true ∧ accept 1 S bs = false ∧
    audit (fun b => b == bs || accept 3 S b) 12 3 [] = true

-- Zero-based switch positions 10.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w0 : singlesOut [false,false,false,false,false,false,false,false,false,false,true,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v2,.flag false,.data v3,.data v0,
    .data v4,.data v5,.flag true,.data v1,.data v6,.data v7], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 8.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w1 : singlesOut [false,false,false,false,false,false,false,false,true,false,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v0,.data v6,.data v7,.flag false,
    .data v2,.data v1,.data v3,.data v4,.flag true,.data v5], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 7-10.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w2 : singlesOut [false,false,false,false,false,false,false,true,false,false,true,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v0,.data v2,.data v3,.flag false,
    .data v4,.data v5,.data v1,.data v7,.flag true,.data v6], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 6.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w3 : singlesOut [false,false,false,false,false,false,true,false,false,false,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v6,.data v7,.flag false,.data v3,
    .data v2,.data v0,.data v5,.data v4,.flag true,.data v1], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 6-9.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w4 : singlesOut [false,false,false,false,false,false,true,false,false,true,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v6,.data v7,.data v0,.flag false,
    .data v3,.data v2,.data v5,.data v1,.flag true,.data v4], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 5-10.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w5 : singlesOut [false,false,false,false,false,true,false,false,false,false,true,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v6,.data v7,.flag false,.data v0,
    .data v2,.data v3,.data v1,.data v4,.flag true,.data v5], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 5-8.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w6 : singlesOut [false,false,false,false,false,true,false,false,true,false,false,false] := by
  refine ⟨⟨[.flag false,.data v6,.flag true,.data v2,.data v0,.data v3,
    .data v4,.data v5,.flag true,.data v1,.data v7,.flag false], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 4.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w7 : singlesOut [false,false,false,false,true,false,false,false,false,false,false,false] := by
  refine ⟨⟨[.flag false,.data v6,.flag false,.data v7,.data v0,.flag true,
    .data v2,.data v3,.data v1,.data v4,.data v5,.flag true], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 4-9.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w8 : singlesOut [false,false,false,false,true,false,false,false,false,true,false,false] := by
  refine ⟨⟨[.flag false,.data v6,.flag true,.data v3,.data v2,.data v0,
    .data v5,.data v4,.data v1,.flag false,.flag true,.data v7], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 4-7.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w9 : singlesOut [false,false,false,false,true,false,false,true,false,false,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v2,.data v0,.data v3,.data v4,
    .data v5,.flag false,.data v1,.data v6,.data v7,.flag true], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 3-10.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w10 : singlesOut [false,false,false,true,false,false,false,false,false,false,true,false] := by
  refine ⟨⟨[.flag false,.data v2,.data v3,.flag true,.data v0,.data v6,
    .data v7,.flag true,.data v4,.data v1,.flag false,.data v5], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 3-8.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w11 : singlesOut [false,false,false,true,false,false,false,false,true,false,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v3,.data v2,.data v0,.data v5,
    .data v4,.data v1,.flag false,.data v6,.flag true,.data v7], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 3-7-10.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w12 : singlesOut [false,false,false,true,false,false,false,true,false,false,true,false] := by
  refine ⟨⟨[.flag false,.data v0,.data v6,.data v7,.flag true,.data v2,
    .data v3,.flag false,.data v4,.data v1,.flag true,.data v5], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 3-6.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w13 : singlesOut [false,false,false,true,false,false,true,false,false,false,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v0,.data v6,.data v7,.data v3,
    .flag false,.data v2,.data v1,.data v5,.flag true,.data v4], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 3-6-9.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w14 : singlesOut [false,false,false,true,false,false,true,false,false,true,false,false] := by
  refine ⟨⟨[.flag false,.data v0,.data v6,.flag true,.data v7,.data v3,
    .flag false,.data v2,.data v1,.data v5,.flag true,.data v4], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 2.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w15 : singlesOut [false,false,true,false,false,false,false,false,false,false,false,false] := by
  refine ⟨⟨[.data v6,.data v7,.flag false,.flag true,.data v0,.flag false,
    .data v2,.data v3,.data v1,.data v4,.data v5,.flag true], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 2-9.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w16 : singlesOut [false,false,true,false,false,false,false,false,false,true,false,false] := by
  refine ⟨⟨[.flag false,.data v3,.flag true,.data v0,.data v6,.data v7,
    .flag true,.data v2,.data v1,.data v5,.flag false,.data v4], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 2-7.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w17 : singlesOut [false,false,true,false,false,false,false,true,false,false,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v0,.data v2,.data v3,.data v1,
    .data v4,.data v5,.flag false,.data v6,.flag true,.data v7], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 2-6-10.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w18 : singlesOut [false,false,true,false,false,false,true,false,false,false,true,false] := by
  refine ⟨⟨[.flag false,.data v2,.data v3,.flag true,.data v0,.data v5,
    .data v4,.flag false,.data v1,.data v6,.flag true,.data v7], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 2-5.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w19 : singlesOut [false,false,true,false,false,true,false,false,false,false,false,false] := by
  refine ⟨⟨[.flag false,.flag true,.data v2,.data v0,.data v6,.data v7,
    .flag false,.data v3,.data v1,.data v4,.flag true,.data v5], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

-- Zero-based switch positions 2-5-9.
set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem w20 : singlesOut [false,false,true,false,false,true,false,false,false,true,false,false] := by
  refine ⟨⟨[.flag false,.data v3,.flag true,.data v0,.data v6,.data v7,
    .flag false,.data v2,.data v5,.data v1,.flag true,.data v4], by decide⟩,
    by decide +kernel, by decide +kernel, ?_⟩
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

private theorem singlesOut_all {bs : List Bool} (h : bs ∈ final21) :
    singlesOut bs := by
  have ht : final21 = [
    [false,false,false,false,false,false,false,false,false,false,true,false],
    [false,false,false,false,false,false,false,false,true,false,false,false],
    [false,false,false,false,false,false,false,true,false,false,true,false],
    [false,false,false,false,false,false,true,false,false,false,false,false],
    [false,false,false,false,false,false,true,false,false,true,false,false],
    [false,false,false,false,false,true,false,false,false,false,true,false],
    [false,false,false,false,false,true,false,false,true,false,false,false],
    [false,false,false,false,true,false,false,false,false,false,false,false],
    [false,false,false,false,true,false,false,false,false,true,false,false],
    [false,false,false,false,true,false,false,true,false,false,false,false],
    [false,false,false,true,false,false,false,false,false,false,true,false],
    [false,false,false,true,false,false,false,false,true,false,false,false],
    [false,false,false,true,false,false,false,true,false,false,true,false],
    [false,false,false,true,false,false,true,false,false,false,false,false],
    [false,false,false,true,false,false,true,false,false,true,false,false],
    [false,false,true,false,false,false,false,false,false,false,false,false],
    [false,false,true,false,false,false,false,false,false,true,false,false],
    [false,false,true,false,false,false,false,true,false,false,false,false],
    [false,false,true,false,false,false,true,false,false,false,true,false],
    [false,false,true,false,false,true,false,false,false,false,false,false],
    [false,false,true,false,false,true,false,false,false,true,false,false]] := by decide +kernel
  rw [ht] at h
  simp only [List.mem_cons, List.not_mem_nil, or_false] at h
  rcases h with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl
  · exact w0
  · exact w1
  · exact w2
  · exact w3
  · exact w4
  · exact w5
  · exact w6
  · exact w7
  · exact w8
  · exact w9
  · exact w10
  · exact w11
  · exact w12
  · exact w13
  · exact w14
  · exact w15
  · exact w16
  · exact w17
  · exact w18
  · exact w19
  · exact w20

private theorem failAll {S : Gadget} {bs : List Bool}
    (h : accept 1 S bs = false) (L : Nat) : accept L S bs = false := by
  by_cases hc : 4 ≤ S.toll bs
  · simp [accept, hc] at h
  · simp [accept, hc] at h
    simp [accept, hc, h]

private theorem passAll {S : Gadget} {bs : List Bool}
    (h : accept 3 S bs = true) (L : Nat) : accept L S bs = true := by
  by_cases hc : 4 ≤ S.toll bs
  · simp [accept, hc]
  · simp [accept, hc] at h
    obtain ⟨a, ⟨b, c⟩, d⟩ := h
    simp [accept, hc, a, b, c, d]

private theorem flipsPerm {xs ys : List Bool} (h : xs.Perm ys) :
    Gadget.flips xs = Gadget.flips ys := by
  induction h with
  | nil => rfl
  | cons x _ ih => exact congrArg (bit x + ·) ih
  | swap x y xs =>
    change bit y + (bit x + Gadget.flips xs) = bit x + (bit y + Gadget.flips xs)
    omega
  | trans _ _ l r => exact l.trans r

private theorem passOther {S : Gadget} {bs : List Bool}
    (ha : audit (fun b => b == bs || accept 3 S b) 12 3 [] = true)
    {cs : List Bool} (hw : cs.length = 12) (hne : cs ≠ bs) :
    accept 3 S cs = true := by
  by_cases hc : 4 ≤ S.toll cs
  · simp [accept, hc]
  have low : Gadget.flips cs.reverse ≤ (3 : Nat) := by
    rw [flipsPerm (List.reverse_perm cs)]
    unfold Gadget.toll at hc
    have h₀ := bit_nonneg (S.residual cs false)
    have h₁ := bit_nonneg (S.residual cs true)
    omega
  have h := audit_sound (f := fun b => b == bs || accept 3 S b) cs.reverse []
    (by rw [List.length_reverse, hw]; exact ha) low
  rw [List.reverse_reverse, List.append_nil] at h
  simp only [Bool.or_eq_true, beq_iff_eq] at h
  exact h.resolve_left hne

/-- The same admissible schedule separates this selection from all the
other twelve-bit selections simultaneously at every size. -/
theorem indispensable21 {bs : List Bool} (hin : bs ∈ final21) :
    ∃ S : Gadget, admissible S = true ∧ ∀ L, accept L S bs = false ∧
      ∀ cs : List Bool, cs.length = 12 → cs ≠ bs → accept L S cs = true := by
  obtain ⟨S, adm, bad, ok⟩ := singlesOut_all hin
  exact ⟨S, adm, fun L => ⟨failAll bad L, fun _ hw ne => passAll (passOther ok hw ne) L⟩⟩

/-- Any fixed list of twelve-bit selections whose acceptance suffices for
the criterion on every admissible schedule must contain all twenty-one.
This implication needs neither distinctness nor completeness of the list. -/
theorem minimal21 {L : Nat} (hl : 1 ≤ L) {testset : List (List Bool)}
    (hw : ∀ bs ∈ testset, bs.length = 12)
    (ok : ∀ S : Gadget, admissible S = true →
      (∀ bs ∈ testset, accept L S bs = true) → criterion L (kappa S)) :
    final21 ⊆ testset := by
  intro bs hin
  obtain ⟨S, adm, ha⟩ := indispensable21 hin
  obtain ⟨bad, others⟩ := ha L
  apply Classical.byContradiction
  intro absent
  have pass : ∀ cs ∈ testset, accept L S cs = true := by
    intro cs hc
    exact others cs (hw cs hc) (fun eq => absent (eq ▸ hc))
  have good := accept_complete hl (ok S adm pass) bs
    ((final21_width hin).trans S.width.symm)
  exact Bool.false_ne_true (bad.symm.trans good)

private theorem subsetPerm {α : Type} [DecidableEq α] {xs ys : List α}
    (nd : xs.Nodup) (sub : xs ⊆ ys) :
    xs.length ≤ ys.length ∧ (ys.length = xs.length → ys.Perm xs) := by
  induction xs generalizing ys with
  | nil =>
    refine ⟨Nat.zero_le _, fun h => ?_⟩
    rw [List.length_eq_zero_iff.mp h]
  | cons x xs ih =>
    obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
    have hx : x ∈ ys := sub (by simp)
    have pos := List.length_pos_of_mem hx
    have ht : xs ⊆ ys.erase x := by
      intro y hy
      have hne : y ≠ x := fun e => fresh (e ▸ hy)
      exact (List.mem_erase_of_ne hne).mpr (sub (List.mem_cons_of_mem _ hy))
    obtain ⟨le, perm⟩ := ih nd ht
    have len := List.length_erase_of_mem hx
    rw [List.length_cons]
    refine ⟨by omega, fun he => ?_⟩
    exact (List.perm_cons_erase hx).trans (List.Perm.cons x (perm (by omega)))

/-- Twenty-one is a lower bound even if repeated selections are allowed.
Equality forces the test list to be a permutation of final21. -/
theorem minimum21 {L : Nat} (hl : 1 ≤ L) {testset : List (List Bool)}
    (hw : ∀ bs ∈ testset, bs.length = 12)
    (ok : ∀ S : Gadget, admissible S = true →
      (∀ bs ∈ testset, accept L S bs = true) → criterion L (kappa S)) :
    21 ≤ testset.length ∧ (testset.length = 21 → testset.Perm final21) := by
  have h := subsetPerm final21_nodup (minimal21 hl hw ok)
  rwa [final21_size] at h

end TwoFlag.Chain.Examples
