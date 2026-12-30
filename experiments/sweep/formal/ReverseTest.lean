import Reverse
import Compact21

namespace TwoFlag.Chain.Census
open Examples

private def levels : List Bool → Bool → List Bool
  | [], _ => []
  | b :: bs, a => (a ^^ b) :: levels bs (a ^^ b)

private theorem levels_length (bs : List Bool) (a : Bool) : (levels bs a).length = bs.length := by
  induction bs generalizing a with
  | nil => rfl
  | cons b bs ih => simp [levels, ih]

-- An interior switch at i goes to 12-i. With an odd number of switches
-- every event level is also complemented.
private def mirror (bs : List Bool) := false :: bs.tail.reverse
private def phase (bs : List Bool) := decide (Gadget.flips bs % 2 = 1)

private theorem mirrored {bs : List Bool} (h : bs ∈ final21) :
    mirror bs ∈ final21 ∧ Gadget.flips bs = Gadget.flips (mirror bs) ∧
    levels bs false = (levels (mirror bs) false).reverse.map (· ^^ phase bs) := by
  have test : final21.all (fun xs => decide (mirror xs ∈ final21 ∧
      Gadget.flips xs = Gadget.flips (mirror xs) ∧
      levels xs false = (levels (mirror xs) false).reverse.map (· ^^ phase xs))) = true := by
    decide +kernel
  exact of_decide_eq_true (List.all_eq_true.mp test bs h)

private theorem read_count (es : List Target) (bs : List Bool) (a : Bool) (t : Target) :
    Gadget.scan es bs a t = decide ((es.zip (levels bs a)).count (t,true) % 2 = 1) := by
  induction es generalizing bs a with
  | nil => rfl
  | cons e es ih =>
    cases bs with
    | nil => rfl
    | cons b bs =>
      rw [Gadget.scan, levels, List.zip_cons_cons, List.count_cons, ih]
      by_cases h : e = t <;> cases a ^^ b <;>
        apply Bool.eq_iff_iff.mpr <;> simp [h] <;> omega

private theorem total_count (es : List Target) (ys : List Bool) (t : Target)
    (h : es.length = ys.length) :
    (es.zip ys).count (t,false) + (es.zip ys).count (t,true) = es.count t := by
  induction es generalizing ys with
  | nil => rfl
  | cons e es ih =>
    cases ys with
    | nil => simp at h
    | cons y ys =>
      have ht := ih ys (by simpa using h)
      by_cases he : e = t <;> cases y <;>
        simp [he] <;> omega

private theorem flags_count (es : List Target) (ys : List Bool) (t : Target)
    (b c : Bool) (h : es.length = ys.length) :
    ((es.reverse.map (swapFlag b)).zip (ys.reverse.map (· ^^ c))).count (t,true) =
      (es.zip ys).count (swapFlag b t,!c) := by
  have eq (e : Target) : swapFlag b e = t ↔ e = swapFlag b t := by
    have inv (u : Target) : swapFlag b (swapFlag b u) = u := by
      cases u with
      | data => rfl
      | flag f => cases f <;> cases b <;> rfl
    constructor
    · intro hb
      rw [← hb, inv]
    · rintro rfl
      exact inv _
  rw [List.zip_map]
  have hz : es.reverse.zip ys.reverse = (es.zip ys).reverse := (List.reverse_zipWith h).symm
  rw [hz, List.map_reverse, List.count_reverse]
  generalize es.zip ys = ps
  induction ps with
  | nil => rfl
  | cons p ps ih =>
    obtain ⟨e,y⟩ := p
    rw [List.map_cons, List.count_cons, List.count_cons, ih]
    cases y <;> cases c <;> simp [Prod.map, eq]

private theorem scan_back (b : Bool) (S : Gadget) (t : Target) {bs : List Bool}
    (hb : bs ∈ final21) :
    Gadget.scan (backward b S).events bs false t =
    (Gadget.scan S.events (mirror bs) false (swapFlag b t) ^^
      (phase bs && decide (S.events.count (swapFlag b t) % 2 = 1))) := by
  obtain ⟨hm, _, hr⟩ := mirrored hb
  have hw : S.events.length = (levels (mirror bs) false).length := by
    rw [levels_length, final21_width hm, S.width]
  have hc := total_count _ _ (swapFlag b t) hw
  change Gadget.scan (S.events.reverse.map (swapFlag b)) bs false t = _
  rw [read_count, read_count, hr, flags_count _ _ _ _ _ hw]
  cases phase bs
  · simp
  · apply Bool.eq_iff_iff.mpr
    by_cases hp : S.events.count (swapFlag b t) % 2 = 1 <;> simp [hp] <;> omega

private theorem toll_back (b : Bool) (S : Gadget) {bs : List Bool} (hb : bs ∈ final21) :
    (backward b S).toll bs = S.toll (mirror bs) := by
  have hr (f : Bool) : (backward b S).residual bs f = S.residual (mirror bs) (f ^^ b) := by
    simp [Gadget.residual, scan_back b S _ hb, swapFlag, S.flag_count]
  rw [Gadget.toll, Gadget.toll, (mirrored hb).2.1, hr, hr]
  cases b <;> simp <;> omega

private theorem mask_back (b : Bool) (S : Gadget) {bs : List Bool} (hb : bs ∈ final21) :
    (backward b S).mask bs =
    if phase bs then (S.mask (mirror bs)).flip else S.mask (mirror bs) := by
  have hd (i : Vertex) : Gadget.scan (backward b S).events bs false (.data i) =
      (Gadget.scan S.events (mirror bs) false (.data i) ^^ phase bs) := by
    simp [scan_back b S _ hb, swapFlag, S.data_count]
  simp only [Gadget.mask, hd]
  cases phase bs <;> simp [Mask.flip]

private theorem flip_group (v : Mask) (c : Int) (n : Bool) :
    checkGroup v.flip c n = checkGroup v c n := by
  have lo : lower v.flip n = !upper v n := by
    cases n <;> simp [lower, upper, extra, Mask.flip]
  have hi : upper v.flip n = !lower v n := by
    cases n <;> simp [lower, upper, extra, Mask.flip]
  apply Bool.eq_iff_iff.mpr
  simp only [checkGroup, lo, hi, decide_eq_true_eq]
  cases n <;> simp only [Mask.weight, Mask.flip, if_true,
    Bool.false_eq_true, if_false, bit_not] <;> omega

private theorem accept_back (b : Bool) (S : Gadget) (L : Nat)
    {bs : List Bool} (hb : bs ∈ final21) :
    accept L (backward b S) bs = accept L S (mirror bs) := by
  simp only [accept, mask_back b S hb, toll_back b S hb]
  cases phase bs
  · rfl
  · have swap (m : Mask) : m.flip.swap = m.swap.flip := rfl
    simp only [if_true, swap, flip_group]

private theorem preserves_back (b : Bool) (S : Gadget) (L : Nat)
    (h : compact21 L S = true) : compact21 L (backward b S) = true := by
  apply List.all_eq_true.mpr
  intro bs hb
  rw [accept_back b S L hb]
  exact List.all_eq_true.mp h _ (mirrored hb).1

/-- Time reversal preserves the 21-test criterion, with or without
exchanging the two flags. This identity does not need a lower bound on L. -/
theorem backward_test (b : Bool) (S : Gadget) (L : Nat) :
    Examples.compact21 L (backward b S) = Examples.compact21 L S := by
  apply Bool.eq_iff_iff.mpr
  exact ⟨fun h => by simpa [backward_twice] using preserves_back b (backward b S) L h,
    preserves_back b S L⟩

#print axioms backward_test
end TwoFlag.Chain.Census
