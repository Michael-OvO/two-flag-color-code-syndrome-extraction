import Gadget
import AllDistances

/-!
# Concrete schedules with strictly different distance profiles

A layout is listed in execution order. The two flags are false and true,
and each digit of the data permutation is a Sharp.Slot index. The three
schedules were selected from the project's certified lists. The proofs
use only their twelve events. They do not read any external certificates.

All statements use L = (d-3)/2. Prices include both flag corrections.
-/

namespace TwoFlag.Chain.Examples

open Sharp.Slot Target

/-- Layout 12DDD1DDDD2D, data order 06723145. -/
def allD : Gadget where
  events := [.flag false,.flag true,.data v0,.data v6,.data v7,.flag false,
             .data v2,.data v3,.data v1,.data v4,.flag true,.data v5]
  layout := by decide

/-- Layout 12DDD1DDDD2D, data order 01325467. -/
def fiveOnly : Gadget where
  events := [.flag false,.flag true,.data v0,.data v1,.data v3,.flag false,
             .data v2,.data v5,.data v4,.data v6,.flag true,.data v7]
  layout := by decide

/-- Layout 1D2DDD1DDD2D, data order 20673415. -/
def sevenOnly : Gadget where
  events := [.flag false,.data v2,.flag true,.data v0,.data v6,.data v7,
             .flag false,.data v3,.data v4,.data v1,.flag true,.data v5]
  layout := by decide

-- For fixed n the score depends on the extra slot through a single bit.
-- The AND and OR of the five options give its two extreme values.
def lower (v : Mask) (n : Bool) := v.v0 && v.v1 && v.v2 && v.v4 && extra v n .last
def upper (v : Mask) (n : Bool) := v.v0 || v.v1 || v.v2 || v.v4 || extra v n .last

def checkGroup (v : Mask) (c : Int) (n : Bool) :=
  let base := 2 * (bit v.v3 + bit v.v5 + bit (if n then v.v7 else v.v6)) - v.weight
  decide (-c ≤ base + 2 * bit (lower v n) ∧ base + 2 * bit (upper v n) ≤ c)

def accept (L : Nat) (S : Gadget) (bs : List Bool) :=
  let c := S.toll bs
  if 4 ≤ c then true else
  let v := S.mask bs
  checkGroup v c true &&
    (L == 1 || (checkGroup v c false && checkGroup v.swap c true &&
      (L == 2 || checkGroup v.swap c false)))

/-- Prepend all bit strings of length n with at most k true entries.
    Only 1+12+66+220 = 299 selections reach a leaf at n=12, k=3. -/
def audit (f : List Bool → Bool) : Nat → Nat → List Bool → Bool
  | 0, _, bs => f bs
  | n+1, k, bs => audit f n k (false :: bs) &&
    (k == 0 || audit f n (k-1) (true :: bs))

private theorem extremes : ∀ a b c d e : Bool,
    let lo := bit (a && b && c && d && e)
    let hi := bit (a || b || c || d || e)
    (lo ≤ bit a ∧ bit a ≤ hi) ∧ (lo ≤ bit b ∧ bit b ≤ hi) ∧
    (lo ≤ bit c ∧ bit c ≤ hi) ∧ (lo ≤ bit d ∧ bit d ≤ hi) ∧
    (lo ≤ bit e ∧ bit e ≤ hi) := by decide

private theorem group_sound {v : Mask} {c : Int} {n : Bool} (h : checkGroup v c n = true)
    (i : Slot) : -c ≤ score v n i ∧ score v n i ≤ c := by
  have e := extremes v.v0 v.v1 v.v2 v.v4 (extra v n .last)
  have p : bit (lower v n) ≤ bit (extra v n i) ∧ bit (extra v n i) ≤ bit (upper v n) := by
    cases i
    · exact e.1
    · exact e.2.1
    · exact e.2.2.1
    · exact e.2.2.2.1
    · exact e.2.2.2.2
  unfold checkGroup at h
  simp only [decide_eq_true_eq] at h
  unfold score
  omega

private theorem bound (v : Mask) (n : Bool) (i : Slot) :
    -4 ≤ score v n i ∧ score v n i ≤ 4 := by
  have bounds (a : Bool) := And.intro (bit_nonneg a) (bit_le_one a)
  have h₀ := bounds v.v0
  have h₁ := bounds v.v1
  have h₂ := bounds v.v2
  have h₃ := bounds v.v3
  have h₄ := bounds v.v4
  have h₅ := bounds v.v5
  have h₆ := bounds v.v6
  have h₇ := bounds v.v7
  cases n <;> cases i <;>
    simp only [score, extra, Mask.weight, Bool.false_eq_true, if_false, if_true] <;> omega

private theorem expensive {c : Int} (h : 4 ≤ c) (v : Mask) (b : Bool) : Pays v c b := by
  intro n _ i
  have := bound v n i
  omega

theorem accepted {L r : Nat} {S : Gadget} {bs : List Bool}
    (h : accept L S bs = true) (hr : r < L) :
    Pays (orient r (S.mask bs)) (S.toll bs) (boundary L r) := by
  by_cases hc : 4 ≤ S.toll bs
  · exact expensive hc _ _
  simp only [accept, if_neg hc, Bool.and_eq_true, Bool.or_eq_true, beq_iff_eq] at h
  intro n hn i
  by_cases h₁ : L = 1
  · have hr₀ : r = 0 := by omega
    have ht := hn (by simp [boundary, h₁, hr₀])
    rw [ht,hr₀]
    exact group_sound h.1 i
  obtain ⟨⟨a,b⟩,d⟩ := h.2.resolve_left h₁
  unfold orient
  split
  · cases n
    · exact group_sound a i
    · exact group_sound h.1 i
  · cases n
    · have h₂ : L ≠ 2 := by
        intro he
        have := hn (by simp [boundary]; omega)
        contradiction
      exact group_sound (d.resolve_left h₂) i
    · exact group_sound b i

private theorem flips_append (xs ys : List Bool) :
    Gadget.flips (xs ++ ys) = Gadget.flips xs + Gadget.flips ys := by
  induction xs with
  | nil => simp [Gadget.flips]
  | cons b xs ih =>
    change bit b + Gadget.flips (xs ++ ys) = bit b + Gadget.flips xs + Gadget.flips ys
    omega

private theorem flips_reverse (xs : List Bool) :
    Gadget.flips xs.reverse = Gadget.flips xs := by
  induction xs with
  | nil => rfl
  | cons b xs ih =>
    rw [List.reverse_cons, flips_append, ih]
    simp [Gadget.flips, Int.add_comm]

private theorem flips_nonneg (xs : List Bool) : 0 ≤ Gadget.flips xs := by
  induction xs with
  | nil => exact Int.le_refl _
  | cons b bs ih => exact Int.add_nonneg (bit_nonneg _) ih

theorem audit_sound {f : List Bool → Bool} {k : Nat} (xs ys : List Bool)
    (h : audit f xs.length k ys = true) (budget : Gadget.flips xs ≤ k) :
    f (xs.reverse ++ ys) = true := by
  induction xs generalizing ys k with
  | nil => exact h
  | cons b xs ih =>
    rw [List.reverse_cons, List.append_assoc]
    simp only [List.length_cons, audit, Bool.and_eq_true, Bool.or_eq_true, beq_iff_eq] at h
    change bit b + Gadget.flips xs ≤ k at budget
    cases b
    · exact ih (false :: ys) h.1 (by simp [bit] at budget; omega)
    · have h₀ := flips_nonneg xs
      have hk : k ≠ 0 := by simp [bit] at budget; omega
      exact ih (true :: ys) (h.2.resolve_left hk) (by simp [bit] at budget; omega)

/-- Every price is attained by a location selection. A selection with
    four or more toggles already pays for every score in either sign. -/
theorem certifies {L : Nat} {S : Gadget} (h : audit (accept L S) 12 3 [] = true) :
    criterion L (kappa S) := by
  intro r hr v
  obtain ⟨F,hv,hp⟩ := kappa_attained S (orient r v)
  rw [← hp, F.price_toll]
  by_cases hc : 4 ≤ S.toll F.selection
  · exact expensive hc _ _
  have hlow : Gadget.flips F.selection.reverse ≤ (3 : Nat) := by
    rw [flips_reverse]
    unfold Gadget.toll at hc
    have h₀ := bit_nonneg (S.residual F.selection false)
    have h₁ := bit_nonneg (S.residual F.selection true)
    omega
  have ha : audit (accept L S) F.selection.reverse.length 3 [] = true := by
    rw [List.length_reverse, F.width, S.width]
    exact h
  have hy := audit_sound F.selection.reverse [] ha hlow
  rw [List.reverse_reverse, List.append_nil] at hy
  have ok := accepted hy hr
  unfold LocalFault.error at hv
  rw [hv] at ok
  have fixed : orient r (orient r v) = v := by
    unfold orient
    split <;> rfl
  rwa [fixed] at ok

/-- A single prescribed local selection can be combined with the sharp
logical at (1,0). This realizes the stated weight with those exact toggles. -/
private theorem atRowOne {S : Gadget} (F : LocalFault S) {L : Nat} (hr : 1 < L)
    (n : Bool) (hn : boundary L 1 = true → n = true) (i : Slot) (neg : Bool) :
    localCosts S L (dist L + F.price -
      (if neg then -score F.error.swap n i else score F.error.swap n i)) := by
  obtain ⟨ps, hp, _, _, _, hx⟩ :=
    Sharp.sharp_cost (a := (1 : Nat)) (b := 0) (L := (L : Int)) (by omega) (by omega)
      (by omega) (permitted hr hn i neg) (orient 1 F.error.swap).atSlot
  rw [score_bridge] at hx
  have e : orient 1 F.error.swap = F.error := rfl
  rw [e] at hx
  refine ⟨ps,[⟨1,0,F⟩],hp,?_,?_,?_⟩
  · simpa [Execution.move] using hr
  · simp
  · simp only [Execution.move, Move.act, List.map_cons, List.map_nil,
      List.foldl_cons, List.foldl_nil, List.sum_cons, List.sum_nil, Int.natCast_zero, dist]
    omega

/-- Zero-based toggle positions 6 and 10. -/
def bad5 : LocalFault fiveOnly :=
  LocalFault.clear fiveOnly [false,false,false,false,false,false,true,false,false,false,true,false] rfl

/-- Zero-based toggle positions 2, 5 and 9. -/
def bad7 : LocalFault sevenOnly :=
  LocalFault.clear sevenOnly [false,false,true,false,false,true,false,false,false,true,false,false] rfl

theorem failAfterFive {L : Nat} (hL : 2 ≤ L) : localCosts fiveOnly L (dist L - 2) := by
  have ex := atRowOne bad5 (L := L) (by omega) true (fun _ => rfl) .four false
  have p : bad5.price = 2 := by decide +kernel
  have v : score bad5.error.swap true .four = 4 := by decide +kernel
  rw [if_neg (by decide : ¬false = true), p, v, show dist L + 2 - 4 = dist L - 2 by omega] at ex
  exact ex

theorem failAfterSeven {L : Nat} (hL : 3 ≤ L) : localCosts sevenOnly L (dist L - 1) := by
  have ex := atRowOne bad7 (L := L) (by omega) false (by simp [boundary]; omega) .two true
  have p : bad7.price = 3 := by decide +kernel
  have v : score bad7.error.swap false .two = -4 := by decide +kernel
  rw [if_pos rfl, p, v, show dist L + 3 - -(-4) = dist L - 1 by omega] at ex
  exact ex

-- Split the proof into smaller reductions to limit kernel memory use.
theorem splitAudit {f : List Bool → Bool} {n k : Nat} {bs : List Bool}
    (a : audit f n (k+1) (false :: bs) = true) (b : audit f n k (true :: bs) = true) :
    audit f (n+1) (k+1) bs = true := by
  simp [audit, a, b]

set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem verifiedAll : audit (accept 3 allD) 12 3 [] = true := by
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem verifiedFive : audit (accept 1 fiveOnly) 12 3 [] = true := by
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

set_option Elab.async false in
set_option maxHeartbeats 1500000 in
private theorem verifiedSeven : audit (accept 2 sevenOnly) 12 3 [] = true := by
  iterate 5 all_goals try apply splitAudit
  all_goals decide +kernel

theorem allCriterion {L : Nat} (hL : 1 ≤ L) : criterion L (kappa allD) :=
  (all_distances (kappa allD)).mpr (certifies verifiedAll) L hL

/-- The first schedule has minimum cost exactly d at every odd d ≥ 5. -/
theorem allExact {L : Nat} (hL : 1 ≤ L) :
    localCosts allD L (dist L) ∧ preserves L (localCosts allD L) := by
  have p := (exact_iff _ (kappa_zero allD) L hL).mpr (allCriterion hL)
  exact ⟨realize_costs p.1, (preserves_kappa allD L).mpr p.2⟩

/-- The second schedule preserves distance precisely at d = 5. -/
theorem fiveProfile {L : Nat} (hL : 1 ≤ L) :
    preserves L (localCosts fiveOnly L) ↔ L = 1 := by
  constructor
  · intro h
    by_cases he : L = 1
    · exact he
    · have := h _ (failAfterFive (L := L) (by omega))
      omega
  · rintro rfl
    exact (preserves_kappa _ _).mpr ((local_iff _ (kappa_zero _) _ hL).mpr (certifies verifiedFive))

/-- The third schedule preserves distance precisely at d = 5 and d = 7. -/
theorem sevenProfile {L : Nat} (hL : 1 ≤ L) :
    preserves L (localCosts sevenOnly L) ↔ L ≤ 2 := by
  constructor
  · intro h
    by_cases he : L ≤ 2
    · exact he
    · have := h _ (failAfterSeven (L := L) (by omega))
      omega
  · intro he
    apply (preserves_kappa _ _).mpr
    apply (local_iff _ (kappa_zero _) _ hL).mpr
    rcases (show L = 1 ∨ L = 2 by omega) with rfl | rfl
    · exact small _ (certifies verifiedSeven)
    · exact certifies verifiedSeven

/-- Both inclusions in the distance-five, seven and nine chain are strict. -/
theorem strict :
    (∃ S : Gadget, criterion 1 (kappa S) ∧ ¬criterion 2 (kappa S)) ∧
    (∃ S : Gadget, criterion 2 (kappa S) ∧ ¬criterion 3 (kappa S)) := by
  refine ⟨⟨fiveOnly, certifies verifiedFive, ?_⟩, ⟨sevenOnly, certifies verifiedSeven, ?_⟩⟩
  · intro h
    have p := (preserves_kappa _ _).mpr ((local_iff _ (kappa_zero _) 2 (by decide)).mpr h)
    have := (fiveProfile (by decide : 1 ≤ 2)).mp p
    omega
  · intro h
    have p := (preserves_kappa _ _).mpr ((local_iff _ (kappa_zero _) 3 (by decide)).mpr h)
    have := (sevenProfile (by decide : 1 ≤ 3)).mp p
    omega

end TwoFlag.Chain.Examples
