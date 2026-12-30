import PauliModel

/-!
# Projecting Pauli propagation onto both components

The active bit of a partner receives the incoming ancilla bit at the CNOT.
The component in the other basis travels in the reverse direction. After
the gate, both Paulis of the same Post act on their respective wires.
These formulas permit arbitrary initial data frames and repeated targets.
-/

namespace TwoFlag.Chain.Clifford

/-- Active component, in ancilla and partner order. -/
theorem step_active (b : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).1.get b = (a.get b ^^ g.anc.get b) ∧
    (step b g a t).2.get b = (t.get b ^^ a.get b ^^ g.tgt.get b) := by
  cases b <;> exact ⟨rfl,rfl⟩

/-- Passive component, in the same wire order. -/
theorem step_passive (b : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).1.get (!b) = (a.get (!b) ^^ t.get (!b) ^^ g.anc.get (!b)) ∧
    (step b g a t).2.get (!b) = (t.get (!b) ^^ g.tgt.get (!b)) := by
  cases b <;> exact ⟨rfl,rfl⟩

theorem step_anc_active (b : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).1.get b = (a.get b ^^ g.anc.get b) :=
  (step_active b g a t).1

theorem step_tgt_active (b : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).2.get b = (t.get b ^^ a.get b ^^ g.tgt.get b) :=
  (step_active b g a t).2

theorem step_anc_passive (b : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).1.get (!b) = (a.get (!b) ^^ t.get (!b) ^^ g.anc.get (!b)) :=
  (step_passive b g a t).1

theorem step_tgt_passive (b : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).2.get (!b) = (t.get (!b) ^^ g.tgt.get (!b)) :=
  (step_passive b g a t).2

/-- Track one fixed component through interleaved checks of either basis.
Only the opposite-basis CNOT sends the partner bit to the ancilla. -/
theorem step_anc_get (b sector : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).1.get sector =
      (a.get sector ^^ (if b = sector then false else t.get sector) ^^ g.anc.get sector) := by
  cases b <;> cases sector <;> simp [step, cnot, Pauli.plus, Pauli.get]

/-- In the same component, only the matching-basis CNOT sends the ancilla
bit to the partner. The target part of the post-gate fault always applies. -/
theorem step_tgt_get (b sector : Bool) (g : Post) (a t : Pauli) :
    (step b g a t).2.get sector =
      (t.get sector ^^ (if b = sector then a.get sector else false) ^^ g.tgt.get sector) := by
  cases b <;> cases sector <;> simp [step, cnot, Pauli.plus, Pauli.get]

/-- In the passive component a partner receives only its own post-gate faults.
An even number of such hits on the same target cancels. -/
def passiveFeed (b : Bool) : List Target → List Post → Target → Bool
  | e :: es, g :: gs, t =>
    (g.tgt.get (!b) && decide (e = t)) ^^ passiveFeed b es gs t
  | _, _, _ => false

/-- Projection commutes with propagation for any incoming state. -/
theorem propagate_active (b : Bool) (es : List Target) (gs : List Post)
    (a : Pauli) (s : Target → Pauli) (t : Target) :
    (propagate b es gs a s t).get b =
      ((s t).get b ^^ gateFeed es (gs.map (fun g => g.project b)) (a.get b) t) := by
  induction es generalizing gs a s with
  | nil => simp [propagate, gateFeed]
  | cons e es ih =>
    cases gs with
    | nil => simp [propagate, gateFeed]
    | cons g gs =>
      simp only [propagate, List.map_cons, gateFeed, ih, step_anc_active, Post.project]
      by_cases he : e = t
      · subst e
        simp [step_tgt_active]
      · simp [he]

theorem propagate_passive (b : Bool) (es : List Target) (gs : List Post)
    (a : Pauli) (s : Target → Pauli) (t : Target) :
    (propagate b es gs a s t).get (!b) =
      ((s t).get (!b) ^^ passiveFeed b es gs t) := by
  induction es generalizing gs a s with
  | nil => simp [propagate, passiveFeed]
  | cons e es ih =>
    cases gs with
    | nil => simp [propagate, passiveFeed]
    | cons g gs =>
      simp only [propagate, passiveFeed, ih]
      by_cases he : e = t
      · subst e
        simp [step_tgt_passive]
      · simp [he]

variable {es : List Target}

/-- The active flag readout is independent of the initial data frame. -/
theorem seen (r : Run es) (b : Bool) (d : Sharp.Slot → Pauli) (f : Bool) :
    r.observed b d f = (r.active b).output (.flag f) := by
  simp [Run.observed, Run.output, propagate_active, Run.initial, Run.active,
        Active.output, Bool.xor_comm, Bool.xor_left_comm]

theorem quiet_iff (r : Run es) (b : Bool) : r.quiet b ↔ (r.active b).quiet := by
  simp only [Run.quiet, Active.quiet, seen]

theorem quiet_at (r : Run es) (b : Bool) (d : Sharp.Slot → Pauli) :
    (∀ f, r.observed b d f = false) ↔ r.quiet b := by
  simp only [Run.quiet, seen]

theorem emitted (r : Run es) (b : Bool) (d : Sharp.Slot → Pauli) (i : Sharp.Slot) :
    (r.output b d (.data i)).get b = ((d i).get b ^^ (r.active b).output (.data i)) :=
  propagate_active b es r.gates r.prep (r.initial d) (.data i)

theorem emitted_passive (r : Run es) (b : Bool) (d : Sharp.Slot → Pauli) (i : Sharp.Slot) :
    (r.output b d (.data i)).get (!b) =
      ((d i).get (!b) ^^ passiveFeed b es r.gates (.data i)) :=
  propagate_passive b es r.gates r.prep (r.initial d) (.data i)

end TwoFlag.Chain.Clifford
