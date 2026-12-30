import Compact
import CompactParity
import Parity

/-!
# Twenty-one fixed selections suffice

The zero selection always passes. Each other discarded selection in the
41-element list has even score minus price and a retained neighbor with
the same toggle count differing on one ancilla level. The comparison
lemma loses at most one unit, which the parity constraint recovers.
-/

namespace TwoFlag.Chain.Examples

variable {L : Nat} {S : Gadget}

private theorem initialZero (es : List Target) (t : Target) :
    Gadget.scan es (List.replicate es.length false) false t = false := by
  induction es with
  | nil => rfl
  | cons e es ih => simp [List.replicate_succ, Gadget.scan, ih]

private theorem emptyPaid (S : Gadget) (r : Nat) (last : Bool) :
    Pays (orient r (S.mask (List.replicate 12 false))) (S.toll (List.replicate 12 false)) last := by
  let F := LocalFault.clear S (List.replicate 12 false) (List.length_replicate.trans S.width.symm)
  have hn : 0 ≤ S.toll (List.replicate 12 false) := by
    have p := F.nonneg
    rw [F.price_toll] at p
    exact p
  have hz : S.mask (List.replicate 12 false) = zeroMask := by
    rw [← S.width]
    simp [Gadget.mask, initialZero, zeroMask]
  intro n _ i
  rw [hz]
  have hs : score (orient r zeroMask) n i = 0 := by
    unfold orient
    split <;> cases n <;> cases i <;> decide
  omega

/-- Apply the local Boolean test only to the 21 fixed odd-parity choices. -/
def compact21 (L : Nat) (S : Gadget) : Bool := final21.all (accept L S)

theorem compact21_sound (h : compact21 L S = true) : criterion L (kappa S) := by
  apply from_shortlist
  intro bs hb r hr
  have good (cs : List Bool) (hc : cs ∈ final21) :
      Pays (orient r (S.mask cs)) (S.toll cs) (boundary L r) :=
    accepted (List.all_eq_true.mp h cs hc) hr
  rcases split21 hb with rfl | hs | ⟨he,cs,hc,hd,hf⟩
  · exact emptyPaid S r (boundary L r)
  · exact good bs hs
  · have bw := (shortlist_width hb).trans S.width.symm
    have cw := (final21_width hc).trans S.width.symm
    exact exactSlack bw he (compare bw cw false 1 (by omega) (good cs hc))

theorem compact21_iff_criterion (hl : 1 ≤ L) : compact21 L S = true ↔ criterion L (kappa S) := by
  refine ⟨compact21_sound, fun h => List.all_eq_true.mpr ?_⟩
  intro bs hb
  exact accept_complete hl h bs ((final21_width hb).trans S.width.symm)

theorem compact21_eq_test (hl : 1 ≤ L) : compact21 L S = test L S := by
  apply Bool.eq_iff_iff.mpr
  rw [compact21_iff_criterion hl, test_iff_criterion hl]

theorem compact21_stable (hl : 3 ≤ L) : compact21 L S = compact21 3 S := by
  rw [compact21_eq_test (by omega : 1 ≤ L), compact21_eq_test (by decide : 1 ≤ 3), test_stable hl]

theorem compact21_iff_exact (hl : 1 ≤ L) :
    compact21 L S = true ↔ localCosts S L (dist L) ∧ preserves L (localCosts S L) := by
  rw [compact21_eq_test hl, test_iff_exact hl]

theorem compact21_counterexample (h : compact21 L S = false) :
    ∃ bs ∈ final21, bs.length = 12 ∧ S.toll bs ≤ 3 ∧ accept L S bs = false := by
  apply Classical.byContradiction
  intro hn
  have ok : compact21 L S = true := by
    apply List.all_eq_true.mpr
    intro bs hb
    by_cases high : 4 ≤ S.toll bs
    · simp [accept, high]
    cases he : accept L S bs with
    | true => rfl
    | false => exact (hn ⟨bs, hb, final21_width hb, by omega, he⟩).elim
  rw [h] at ok
  contradiction

end TwoFlag.Chain.Examples
