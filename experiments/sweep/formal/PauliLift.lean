import PauliModel

/-! A fault pattern on one axis lifts to a Pauli run with exactly its
    original weight. No gate contributes a data hit on the other axis. -/
namespace TwoFlag.Chain.Clifford

private theorem axis_get (b x : Bool) : (axis b x).get b = x := by
  cases b <;> rfl

private theorem axis_nonzero (b x : Bool) : (axis b x).nonzero = x := by
  cases b <;> cases x <;> rfl

theorem lift_active {es : List Target} (b : Bool) (u : Active es) :
    (Run.lift b u).active b = u := by
  have gates : (fun g : Post => g.project b) ∘ Post.lift b = id := by
    funext g
    cases b <;> rfl
  simp only [Run.lift, Run.active, axis_get, List.map_map, gates, List.map_id]

theorem lift_weight {es : List Target} (b : Bool) (u : Active es) :
    (Run.lift b u).weight = u.amount := by
  have cost : Post.charge ∘ Post.lift b = gateScore := by
    funext g
    simp only [Function.comp_apply, Post.charge, Post.lift, gateScore, axis_nonzero]
  simp only [Run.weight, Run.lift, Active.amount, axis_nonzero, List.map_map, cost,
    show bit false = 0 by rfl, Int.add_zero]

private theorem no_hits (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    (b : Bool) (es : List Target) (gs : List Gate) :
    hits F atData b es (gs.map (Post.lift b)) = [] := by
  induction es generalizing gs with
  | nil => rfl
  | cons e es ih =>
    cases gs with
    | nil => rfl
    | cons g gs =>
      have other : (Post.lift b g).tgt.get (!b) = false := by cases b <;> rfl
      cases e with
      | flag => exact ih gs
      | data i =>
        cases h : atData i <;> simp [hits, h, other, ih]

theorem lift_hits (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    (b : Bool) {es : List Target} (u : Active es) :
    hits F atData b es (Run.lift b u).gates = [] :=
  no_hits F atData b es u.gates

theorem lift_spare (b : Bool) (u : Active six) (h : unused u) : (Run.lift b u).spare := by
  refine ⟨?_, h.2⟩
  change axis b (u.ready true) = clean
  rw [h.1]
  cases b <;> rfl

theorem spare_unused (b : Bool) (r : Run six) (h : r.spare) : unused (r.active b) := by
  refine ⟨?_, h.2⟩
  change (r.ready true).get b = false
  rw [h.1]
  cases b <;> rfl

end TwoFlag.Chain.Clifford
