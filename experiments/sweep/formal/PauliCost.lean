import PauliModel

/-! Projection never increases the number of faulty locations. A data
CNOT with errors in both sectors contributes one active charge, so its
passive hit is already on the bill. -/
namespace TwoFlag.Chain.Clifford

private theorem prep_bound (p : Pauli) (b : Bool) :
    bit (p.get b) ≤ bit p.nonzero := by
  obtain ⟨x,z⟩ := p
  cases x <;> cases z <;> cases b <;> decide

/-- A passive data error can cost one extra unit only on a CNOT with no
active component. This covers all 16 post-CNOT Paulis in both bases. -/
private theorem post_bound (g : Post) (b : Bool) :
    gateScore (g.project b) ≤ g.charge ∧
    (((g.project b).anc || (g.project b).tgt) = false →
      g.tgt.get (!b) = true → gateScore (g.project b) + 1 ≤ g.charge) := by
  obtain ⟨⟨x,z⟩,⟨y,w⟩⟩ := g
  cases x <;> cases z <;> cases y <;> cases w <;> cases b <;> decide

private theorem gate_bound (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    (b : Bool) (bill : List Hit) {es : List Target} {gs : List Post}
    (len : gs.length = es.length)
    (paid : ∀ u ∈ occupied F atData es (gs.map fun g => g.project b), u ∈ bill) :
    ((gs.map (fun g => g.project b)).map gateScore).sum +
      (((hits F atData b es gs).filter fun p => decide (p ∉ bill)).length : Int) ≤
      (gs.map Post.charge).sum := by
  induction es generalizing gs with
  | nil =>
    cases gs with
    | nil => exact Int.le_refl _
    | cons => simp at len
  | cons e es ih =>
    cases gs with
    | nil => simp at len
    | cons g gs =>
      rw [List.map_cons] at paid
      have tail : ∀ u ∈ occupied F atData es (gs.map fun g => g.project b), u ∈ bill := by
        intro u hu
        apply paid
        cases e with
        | flag => exact hu
        | data i =>
          rw [occupied]
          cases h : atData i with
          | none => exact hu
          | some p =>
            cases ha : ((g.project b).anc || (g.project b).tgt) <;> simp [hu]
      have ht := ih (gs := gs) (by simpa using len) tail
      obtain ⟨hg,hex⟩ := post_bound g b
      rw [List.map_cons,List.map_cons,List.sum_cons,List.map_cons,List.sum_cons]
      cases e with
      | flag => rw [hits]; omega
      | data i =>
        rw [hits]
        cases h : atData i with
        | none => dsimp only; omega
        | some p =>
          cases hp : g.tgt.get (!b) with
          | false => simp only [Bool.false_eq_true,if_false]; omega
          | true =>
            by_cases hb : (F,p) ∈ bill
            · have hn : ¬ (F,p) ∉ bill := fun e => e hb
              simp only [if_true,List.filter_cons,decide_eq_true_eq,if_neg hn]
              omega
            · have ha : ((g.project b).anc || (g.project b).tgt) = false := by
                apply Bool.eq_false_iff.mpr
                intro he
                exact hb (paid (F,p) (by simp [occupied,h,he]))
              have hx := hex ha hp
              simp only [if_true,List.filter_cons,decide_eq_true hb,List.length_cons]
              omega

/-- The bill may contain active locations from other checks. It only
needs to include every active data location of this check. -/
theorem charge_le (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    (b : Bool) {es : List Target} (r : Run es) (bill : List Hit)
    (paid : ∀ u ∈ occupied F atData es (r.active b).gates, u ∈ bill) :
    (r.active b).amount +
      (((hits F atData b es r.gates).filter fun p => decide (p ∉ bill)).length : Int) ≤
      r.weight := by
  have gates := gate_bound F atData b bill r.width paid
  have prep := prep_bound r.prep b
  have r0 := prep_bound (r.ready false) b
  have r1 := prep_bound (r.ready true) b
  have syn := bit_nonneg r.syndrome
  simp only [Run.active,Active.amount,Run.weight]
  omega

end TwoFlag.Chain.Clifford
