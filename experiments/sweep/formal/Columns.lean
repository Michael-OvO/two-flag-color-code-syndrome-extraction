/-
  The aligned one-round model, in one CSS sector. A column set is specified
  by ordinary data flips, pre-event switches on each affected face and
  the private flag readout flips needed for zero flags. Equivalently, the
  readout bits are forced by the ancilla levels at the flag encounters.
-/
import AllDistances
import Gadget
import Effect
import Absorb
import Three

namespace TwoFlag.Chain

/-- Explicit distinct column selections, starting with an ordinary data
support and computing the final, silent odd zero-syndrome support.
Order is used only on four-body checks. Omitting any four-body checks
has no effect on the minimum. -/
def columnCosts (S : Gadget) (L : Nat) (order : Layout) (w : Int) : Prop :=
  ∃ (xs : Points) (es : List (Execution S)) (rs : List Short),
    xs.Nodup ∧ (∀ p ∈ xs, Sharp.physical L 0 p) ∧
    (∀ u ∈ es.map Execution.move, u.a + u.b < L) ∧
    ((es.map Execution.move).map fun u => (u.a,u.b)).Nodup ∧
    (∀ r ∈ rs, Short.valid L order r) ∧ (rs.map Short.face).Nodup ∧
    Sharp.logical L 0 (effect (es.map Execution.move) (rs.map (Short.data order)) xs) ∧
    w = (xs.length : Int) + (es.map fun e => e.fault.price).sum +
      ((rs.map fun r => r.fault.price).sum : Nat)

theorem legal_of_index {L : Nat} {ms : List Move}
    (legal : ∀ u ∈ ms, u.a + u.b < L) : Legal L ms := by
  intro u hu
  have := legal u hu
  simp only [cell, Move.pos]
  omega

/-- The minimum-price selections for any chosen masks are realizable.
The inverse transform recovers the actual ordinary data flips. -/
theorem columns_attain {S : Gadget} {L : Nat} {w : Int} (order : Layout)
    (hw : costs (kappa S) L w) : columnCosts S L order w := by
  obtain ⟨ps, es, log, legal, uniq, rfl⟩ := realize_costs hw
  have inv := inverse_effect (legal_of_index legal) (qs := []) (by simp) (by simp)
    ((es.map Execution.move).foldl Move.act ps).length
  obtain ⟨xs, hd, hp, hl, len⟩ := inv.mp ⟨ps, log, rfl⟩
  refine ⟨xs, es, [], hd, hp, legal, uniq, by simp, by simp, hl, ?_⟩
  simp [len]

/-- For every physical choice of columns a reduced candidate costs no
more. Overlap and cancellation among different checks are unrestricted. -/
theorem columns_reduce {S : Gadget} {L : Nat} {order : Layout} {w : Int}
    (hw : columnCosts S L order w) : ∃ v, costs (kappa S) L v ∧ v ≤ w := by
  obtain ⟨xs, es, rs, hd, hp, legal, uniq, valid, _, log, rfl⟩ := hw
  have hm := legal_of_index legal
  have small : ∀ q ∈ rs.map (Short.data order),
      q.Nodup ∧ ∀ p ∈ q, Sharp.physical L 0 p := by
    intro q hq
    obtain ⟨u, hu, rfl⟩ := List.mem_map.mp hq
    exact Short.support (valid u hu)
  have inv := inverse_effect hm (fun q h => (small q h).1) (fun q h => (small q h).2)
    xs.length
  obtain ⟨ys, hy, len⟩ := inv.mpr ⟨xs, hd, hp, log, rfl⟩
  obtain ⟨zs, hz, le⟩ := absorb_four _ hm rs valid hy
  unfold effect at len
  rw [len] at le
  have price := executions_lower es
  exact ⟨_, ⟨zs, es.map Execution.move, hz, legal, uniq, rfl⟩, by omega⟩

/-- Equality of all budget decisions, including budgets below d. -/
theorem column_budget (S : Gadget) (L : Nat) (order : Layout) (b : Int) :
    (∃ w, columnCosts S L order w ∧ w ≤ b) ↔
    (∃ w, costs (kappa S) L w ∧ w ≤ b) := by
  constructor
  · rintro ⟨w, hw, hb⟩
    obtain ⟨v, hv, le⟩ := columns_reduce hw
    exact ⟨v, hv, Int.le_trans le hb⟩
  · rintro ⟨w, hw, hb⟩
    exact ⟨w, columns_attain order hw, hb⟩

theorem preserves_columns (S : Gadget) (L : Nat) (order : Layout) :
    preserves L (columnCosts S L order) ↔ preserves L (costs (kappa S) L) := by
  constructor
  · exact fun h w hw => h w (columns_attain order hw)
  · intro h w hw
    obtain ⟨v, hv, le⟩ := columns_reduce hw
    exact Int.le_trans (h v hv) le

theorem columns_exact (S : Gadget) (L : Nat) (order : Layout) (hL : 1 ≤ L) :
    (columnCosts S L order (dist L) ∧ preserves L (columnCosts S L order)) ↔
    criterion L (kappa S) := by
  have hi := columns_attain order (attained (kappa S) (kappa_zero S) L hL)
  rw [preserves_columns, local_iff _ (kappa_zero S) L hL]
  exact ⟨And.right, fun h => ⟨hi,h⟩⟩

/-- The seven-qubit patch has no octagons. -/
theorem columns_three (S : Gadget) (order : Layout) :
    columnCosts S 0 order (dist 0) ∧ preserves 0 (columnCosts S 0 order) :=
  ⟨columns_attain order (distance_three _).1,
   (preserves_columns S _ order).mpr (distance_three _).2⟩

/-- Any allowed 12-event shared schedule. Four-body orders may change
with distance and with the face. They never change the decision. -/
theorem columns_all_odd (S : Gadget) (order : Nat → Layout) :
    ((∀ L, 1 ≤ L → preserves L (columnCosts S L (order L))) ↔
       preserves 3 (columnCosts S 3 (order 3))) ∧
    (∀ L, 3 ≤ L → (preserves L (columnCosts S L (order L)) ↔
       preserves 3 (columnCosts S 3 (order 3)))) := by
  simp only [preserves_columns]
  exact all_odd (kappa S) (kappa_zero S)

/-- Including distance three, checking nine alone is necessary and
sufficient for the minimum to be exactly the designed distance. -/
theorem all_sizes (S : Gadget) (order : Nat → Layout) :
    (∀ L, columnCosts S L (order L) (dist L) ∧ preserves L (columnCosts S L (order L))) ↔
     preserves 3 (columnCosts S 3 (order 3)) := by
  constructor
  · exact fun h => (h 3).2
  · intro h L
    cases L with
    | zero => exact columns_three S _
    | succ L =>
      exact ⟨columns_attain _ (attained _ (kappa_zero S) _ (by omega)),
        (columns_all_odd S order).1.mpr h _ (by omega)⟩

#print axioms column_budget
#print axioms columns_exact
#print axioms columns_all_odd
end TwoFlag.Chain
