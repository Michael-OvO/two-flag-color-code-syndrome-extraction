/-
  Connect the geometric sharpness construction to the two-sided score test.
  Coordinates in Sharp are the actual square/slot coordinates of a patch.
-/
import Sharp
import Classify
namespace TwoFlag.Chain

def Mask.atSlot (v : Mask) : Sharp.Mask
  | .v0 => v.v0 | .v1 => v.v1 | .v2 => v.v2 | .v3 => v.v3
  | .v4 => v.v4 | .v5 => v.v5 | .v6 => v.v6 | .v7 => v.v7

structure Move where
  a : Nat
  b : Nat
  error : Mask

def Move.act (ps : List Sharp.Point) (u : Move) : List Sharp.Point :=
  Sharp.xorBlock u.a u.b ps u.error.atSlot

/-- One sector after eliminating weight-four gadgets. The support of the
ordinary flips is the chosen logical XOR the listed local masks. -/
def costs (K : Prices) (L : Nat) (w : Int) : Prop :=
  ∃ (ps : List Sharp.Point) (ms : List Move), Sharp.logical L 0 ps ∧
    (∀ u ∈ ms, u.a + u.b < L) ∧ (ms.map fun u => (u.a,u.b)).Nodup ∧
    w = ((ms.foldl Move.act ps).length : Int) + (ms.map fun u => K u.error).sum

-- The nine seed rows use a representative of a shape or its complement.
def seed (n : Bool) : Slot → Nat
  | .zero => if n then 0x56 else 0x96
  | .one  => if n then 0x55 else 0x95
  | .two  => if n then 0x53 else 0x93
  | .four => if n then 0x47 else 0x87
  | .last => 0x17

def chosen (r : Nat) (n : Bool) (i : Slot) (neg : Bool) : Sharp.Mask :=
  Sharp.orient r 0 (seed n i) (!neg)

theorem permitted {r L : Nat} (hr : r < L) {n : Bool}
    (hn : boundary L r = true → n = true) (i : Slot) (neg : Bool) :
    Sharp.allowed L r 0 (chosen r n i neg) := by
  refine ⟨seed n i, ?_, !neg, rfl⟩
  by_cases he : r + 1 = L
  · have h := hn (by simp [boundary, he])
    have hf : decide (1 < (L : Int) - r - 0) = false := by simp; omega
    rw [hf, h]
    cases i <;> decide
  · have ht : decide (1 < (L : Int) - r - 0) = true := by simp; omega
    rw [ht]
    cases n <;> cases i <;> decide

def atom (m e : Bool) : Int := if m then bit e else -bit e

theorem linear_score (m E : Sharp.Mask) (rs : List Sharp.Slot) :
    2 * (((rs.filter E).filter m).length : Int) - ((rs.filter E).length : Int) =
    (rs.map fun j => atom (m j) (E j)).sum := by
  induction rs with
  | nil => simp
  | cons r rs ih =>
    cases he : E r <;> cases hm : m r <;>
      simp [he, hm, atom, bit] at ih ⊢ <;> omega

theorem mirrored_score (m E : Sharp.Mask) :
    Sharp.score (Sharp.reflected m) (Sharp.reflected E) = Sharp.score m E := by
  unfold Sharp.score
  rw [linear_score, linear_score]
  simp only [Sharp.slots, List.map_cons, List.map_nil, List.sum_cons, List.sum_nil,
             Sharp.reflected, Sharp.rho]
  omega

set_option maxHeartbeats 3000000 in
theorem base_score (v : Mask) (n : Bool) (i : Slot) (neg : Bool) :
    Sharp.score (Sharp.bit (Sharp.polarity (seed n i) (!neg))) v.atSlot =
    if neg then -score v n i else score v n i := by
  unfold Sharp.score
  rw [linear_score]
  cases n <;> cases i <;> cases neg <;>
    simp +ground [seed, Sharp.slots, Sharp.polarity, Sharp.bit, atom,
                  Mask.atSlot, score, extra, Mask.weight] <;> omega

theorem score_bridge (r : Nat) (v : Mask) (n : Bool) (i : Slot) (neg : Bool) :
    Sharp.score (chosen r n i neg) (orient r v).atSlot =
    if neg then -score v n i else score v n i := by
  have h : ((r : Int) + 0) % 2 = 0 ↔ r % 2 = 0 := by omega
  unfold chosen Sharp.orient orient
  simp only [h]
  split
  · exact base_score v n i neg
  · have hi : v.swap.atSlot = Sharp.reflected v.atSlot := by funext j; cases j <;> rfl
    rw [hi, mirrored_score]
    exact base_score v n i neg

theorem one_block {L r : Nat} (K : Prices) (hr : r < L) (v : Mask) (n : Bool)
    (hn : boundary L r = true → n = true) (i : Slot) (neg : Bool) :
    costs K L (dist L + K (orient r v) - (if neg then -score v n i else score v n i)) := by
  obtain ⟨ps, hp, _, _, _, hx⟩ :=
    Sharp.sharp_cost (a := (r : Int)) (b := 0) (L := (L : Int)) (by omega) (by omega)
      (by omega) (permitted hr hn i neg) (orient r v).atSlot
  rw [score_bridge] at hx
  refine ⟨ps, [⟨r,0,orient r v⟩], hp, ?_, ?_, ?_⟩
  · simpa using hr
  · simp
  · simp only [Move.act, List.foldl_cons, List.foldl_nil, List.map_cons, List.map_nil,
               List.sum_cons, List.sum_nil, Int.natCast_zero, dist]
    omega

theorem sharp_geometry (K : Prices) (L : Nat) : sharp L K (costs K L) := by
  intro r hr v n hn i
  exact ⟨one_block K hr v n hn i false, by simpa using one_block K hr v n hn i true⟩

/-- This intermediate statement takes the regrouping of logicals and masks
as input. AllDistances.regroup_physical proves it for every L ≥ 1. -/
theorem from_regrouping (K : Prices) (e : ∀ L, 1 ≤ L → expands L K (costs K L)) :
    ((∀ L, 1 ≤ L → preserves L (costs K L)) ↔ preserves 3 (costs K 3)) ∧
    (∀ L, 3 ≤ L → (preserves L (costs K L) ↔ preserves 3 (costs K 3))) :=
  stabilization e (fun L _ => sharp_geometry K L)

#print axioms sharp_geometry
#print axioms from_regrouping
end TwoFlag.Chain
