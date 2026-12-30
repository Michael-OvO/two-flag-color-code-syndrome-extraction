import Active

namespace TwoFlag.Chain

-- A single post-CNOT location changes both the current target and the
-- ancilla level carried into every subsequent event.
private def pairedGate (b : Bool) : Gate := ⟨b, b⟩

private theorem pairedFeed (es : List Target) (bs : List Bool) (a : Bool) (t : Target) :
    gateFeed es (bs.map pairedGate) a t = Gadget.scan es bs a t := by
  induction es generalizing bs a with
  | nil => rfl
  | cons e es ih =>
    cases bs with
    | nil => rfl
    | cons b bs =>
      rw [List.map_cons, gateFeed, Gadget.scan, ih]
      rfl

private theorem unusedScan (es : List Target) (bs : List Bool) (a : Bool)
    (t : Target) (absent : t ∉ es) : Gadget.scan es bs a t = false := by
  induction es generalizing bs a with
  | nil => rfl
  | cons e es ih =>
    have he : e ≠ t := fun h => absent (List.mem_cons.mpr (.inl h.symm))
    have ht : t ∉ es := fun h => absent (List.mem_cons.mpr (.inr h))
    cases bs with
    | nil => rfl
    | cons b bs => simp [Gadget.scan, he, ih bs _ ht]

/-- Realize an arbitrary suffix selection exactly. Each selected CNOT
costs one location. Only the residual flag bits need readout corrections. -/
theorem realize_active (es : List Target) (bs : List Bool) (h : bs.length = es.length) :
    ∃ T : Active es, T.quiet ∧ T.data = switched es bs ∧ T.amount = toll es bs ∧
      (∀ f, Target.flag f ∉ es → T.ready f = false ∧ T.readout f = false) := by
  let T : Active es :=
    ⟨false, bs.map pairedGate, by simpa using h, fun _ => false,
      fun f => Gadget.scan es bs false (.flag f)⟩
  refine ⟨T, ?_, ?_, ?_, ?_⟩
  · simp [Active.quiet, Active.output, T, pairedFeed]
  · simp only [Active.data, Active.output, T, pairedFeed, switched]
  · simp [Active.amount, T, toll, Gadget.flips, List.map_map, Function.comp_def,
          gateScore, pairedGate, show bit false = 0 by rfl]
  · intro f hf
    exact ⟨rfl, unusedScan es bs false (.flag f) hf⟩

#print axioms realize_active

end TwoFlag.Chain
