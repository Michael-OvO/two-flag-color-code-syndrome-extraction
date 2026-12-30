import ReplayRows

/-! Missing checks in a sparse fault description may still execute
their CNOTs. An idle check uses a fresh clean ancilla and identity Post
errors. It does not have to be contiguous in the physical circuit. -/
namespace TwoFlag.Chain.Clifford

def idle (s : State) (e : Pulse) : Prop :=
  s.anc e.anc = clean ∧ e.post = ⟨clean,clean⟩

theorem idle_step (s : State) (e : Pulse) (h : idle s e) :
    Agrees basis (push basis s e) s := by
  obtain ⟨a,p⟩ := h
  constructor
  · intro t
    by_cases ht : e.partner = t
    · subst t
      simp only [push, a, p, if_true]
      cases basis e.anc <;> cases s.partner e.partner <;> simp [step, cnot, Pauli.plus, clean]
    · simp [push, ht]
  · intro i
    rw [push_anc, p]
    cases basis i <;> simp [clean,Pauli.get]

theorem idle_list (s : State) (es : List Pulse) (h : ∀ e ∈ es, idle s e) :
    Agrees basis (replay basis s es) s := by
  induction es with
  | nil => exact Agrees.refl _ _
  | cons e es ih =>
    rw [List.forall_mem_cons] at h
    exact (replay_congr basis (idle_step s e h.1) es).trans (ih h.2)

/-- Execute clean rows as well as the rows with faults. The hypothesis
on the merged script preserves every ancilla's internal order. -/
theorem restore_idle (s : State) (ps : List Piece) (es full : List Pulse)
    (h : ∀ e ∈ es, idle s e) (hs : SameOrder full (es ++ script ps)) :
    Agrees basis (replay basis s full) (replay basis s (script ps)) := by
  have eq : replay basis s (es ++ script ps) =
      replay basis (replay basis s es) (script ps) := List.foldl_append
  refine (interleave basis s hs).trans ?_
  rw [eq]
  exact replay_congr basis (idle_list s es h) _

end TwoFlag.Chain.Clifford
