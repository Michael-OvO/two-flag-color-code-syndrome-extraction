/-
  An aligned sector. Ordinary point errors plus arbitrary post-CNOT Pauli
  bits, preparations and flag measurements on active checks. All locations
  are distinct, and a simultaneous ancilla/target error is paid only once.
-/
import Traces
import AuditComplete

namespace TwoFlag.Chain

def gateCosts (S : Gadget) (L : Nat) (order : Layout) (w : Int) : Prop :=
  ∃ (xs : Points) (ts : List (LongTrace S)) (us : List ShortTrace),
    xs.Nodup ∧ (∀ p ∈ xs, Sharp.physical L 0 p) ∧
    (∀ t ∈ ts, LongTrace.valid L t) ∧ (ts.map fun t => (t.a,t.b)).Nodup ∧
    (∀ u ∈ us, ShortTrace.valid L order u) ∧ (us.map ShortTrace.face).Nodup ∧
    Sharp.logical L 0
      ((ts.map LongTrace.sites ++ us.map (ShortTrace.sites order)).foldl flip xs) ∧
    w = (xs.length : Int) + (ts.map fun t => t.run.amount).sum + (us.map fun u => u.run.amount).sum

theorem gates_attain {S : Gadget} {L : Nat} {order : Layout} {w : Int}
    (hw : columnCosts S L order w) : gateCosts S L order w := by
  obtain ⟨xs, es, rs, hd, hp, legal, uniq, valid, distinct, log, rfl⟩ := hw
  obtain ⟨ts, eq, tv, data, pay⟩ := long_realize _ legal
  obtain ⟨us, he, uv, bits, fee⟩ := short_realize _ valid
  exact ⟨xs, ts, us, hd, hp, tv, eq.symm ▸ uniq, uv, he.symm ▸ distinct,
    by rw [data, bits, effect_sites]; exact log, by rw [pay, fee]⟩

theorem gates_reduce {S : Gadget} {L : Nat} {order : Layout} {w : Int}
    (hw : gateCosts S L order w) : ∃ v, columnCosts S L order v ∧ v ≤ w := by
  obtain ⟨xs, ts, us, hd, hp, tv, ht, uv, hu, log, rfl⟩ := hw
  obtain ⟨es, eq, legal, a⟩ := long_reduce _ tv
  obtain ⟨rs, he, valid, b⟩ := short_reduce _ uv
  have diff := a.join b (Int.le_refl _)
  have nd : ∀ s ∈ ts.map LongTrace.sites ++ us.map (ShortTrace.sites order), s.Nodup := by
    intro s hs
    rcases List.mem_append.mp hs with h | h
    · obtain ⟨t, _, rfl⟩ := List.mem_map.mp h
      exact eight_nodup _ _ _
    · obtain ⟨t, ht, rfl⟩ := List.mem_map.mp h
      obtain ⟨loc, perm, _⟩ := uv t ht
      exact (four_sub _ _).nodup (perm.nodup_iff.mpr (check_closed loc).1)
  have nd' : ∀ s ∈ (es.map Execution.move).map Move.sites ++ rs.map (Short.data order),
      s.Nodup := by
    intro s hs
    rcases List.mem_append.mp hs with h | h
    · obtain ⟨t, _, rfl⟩ := List.mem_map.mp h
      exact eight_nodup _ _ _
    · obtain ⟨t, ht, rfl⟩ := List.mem_map.mp h
      exact (Short.support (valid t ht)).1
  obtain ⟨ys, yd, yp, le, goal⟩ := diff.correct nd nd' hd hp log
  rw [effect_sites] at goal
  exact ⟨_, ⟨ys, es, rs, yd, yp, legal, eq.symm ▸ ht, valid, he.symm ▸ hu, goal, rfl⟩, by omega⟩

theorem gate_budget (S : Gadget) (L : Nat) (order : Layout) (b : Int) :
    (∃ w, gateCosts S L order w ∧ w ≤ b) ↔
    (∃ w, costs (kappa S) L w ∧ w ≤ b) := by
  rw [← column_budget S L order b]
  constructor
  · rintro ⟨w, hw, hb⟩
    obtain ⟨v, hv, le⟩ := gates_reduce hw
    exact ⟨v, hv, Int.le_trans le hb⟩
  · rintro ⟨w, hw, hb⟩
    exact ⟨w, gates_attain hw, hb⟩

theorem gate_preserves (S : Gadget) (L : Nat) (order : Layout) :
    preserves L (gateCosts S L order) ↔ preserves L (columnCosts S L order) := by
  constructor
  · exact fun h w hw => h w (gates_attain hw)
  · intro h w hw
    obtain ⟨v, hv, le⟩ := gates_reduce hw
    exact Int.le_trans (h v hv) le

theorem gate_attained (S : Gadget) (L : Nat) (order : Layout) :
    gateCosts S L order (dist L) := by
  cases L with
  | zero => exact gates_attain (columns_three S order).1
  | succ l => exact gates_attain (columns_attain order (attained _ (kappa_zero S) _ (by omega)))

/-- Exact decision by the finite local test for an arbitrary shared gadget. -/
theorem gate_iff (S : Gadget) (L : Nat) (order : Layout) (hL : 1 ≤ L) :
    (gateCosts S L order (dist L) ∧ preserves L (gateCosts S L order)) ↔
       Examples.test L S = true := by
  rw [gate_preserves, Examples.test_iff_criterion hL,
      preserves_columns, local_iff _ (kappa_zero S) L hL]
  exact ⟨And.right, fun h => ⟨gate_attained _ _ _, h⟩⟩

theorem gates_all_odd (S : Gadget) (order : Nat → Layout) :
    ((∀ L, gateCosts S L (order L) (dist L) ∧ preserves L (gateCosts S L (order L))) ↔
        preserves 3 (gateCosts S 3 (order 3))) ∧
    (∀ L, 3 ≤ L → (preserves L (gateCosts S L (order L)) ↔
        preserves 3 (gateCosts S 3 (order 3)))) := by
  simp only [gate_preserves]
  refine ⟨?_, (columns_all_odd S order).2⟩
  constructor
  · exact fun h => (h 3).2
  · intro h L
    obtain ⟨bad, hp⟩ := (all_sizes S order).mpr h L
    exact ⟨gates_attain bad, hp⟩

theorem concrete (order : Nat → Layout) (L : Nat) :
    gateCosts Examples.allD L (order L) (dist L) ∧
    preserves L (gateCosts Examples.allD L (order L)) := by
  apply (gates_all_odd Examples.allD order).1.mpr _ L
  rw [gate_preserves, preserves_columns, local_iff _ (kappa_zero _) _ (by decide)]
  exact Examples.allCriterion (by decide)

theorem gate_profiles (L : Nat) (hL : 1 ≤ L) (order : Layout) :
    (preserves L (gateCosts Examples.fiveOnly L order) ↔ L = 1) ∧
    (preserves L (gateCosts Examples.sevenOnly L order) ↔ L ≤ 2) := by
  simp only [gate_preserves, preserves_columns, ← preserves_kappa]
  exact ⟨Examples.fiveProfile hL, Examples.sevenProfile hL⟩

#print axioms gate_budget
#print axioms gates_all_odd
#print axioms concrete
end TwoFlag.Chain
