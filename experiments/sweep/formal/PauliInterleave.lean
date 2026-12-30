import PauliStep

/-!
# Interleaving checks with shared data

Each private syndrome ancilla has a fixed basis. The other wire at a gate
can be any partner, including a shared data wire or a flag. The error pair
stays attached to its gate. A change of interleaving may change the passive
ancilla component, so no equality of syndrome readouts is assumed or claimed.
-/

namespace TwoFlag.Chain.Clifford

structure Frame (A T : Type) where
  anc : A → Pauli
  partner : T → Pauli

structure Event (A T : Type) where
  anc : A
  partner : T
  post : Post

variable {A T : Type}

/-- Keep the full data and flag frames, and only the component of each
private ancilla that can propagate to a partner at a later gate. -/
def Agrees (basis : A → Bool) (s u : Frame A T) : Prop :=
  (∀ t, s.partner t = u.partner t) ∧
  (∀ a, (s.anc a).get (basis a) = (u.anc a).get (basis a))

theorem Agrees.refl (basis : A → Bool) (s : Frame A T) : Agrees basis s s :=
  ⟨fun _ => rfl, fun _ => rfl⟩

theorem Agrees.symm {basis : A → Bool} {s u : Frame A T} (h : Agrees basis s u) :
    Agrees basis u s :=
  ⟨fun t => (h.1 t).symm, fun a => (h.2 a).symm⟩

theorem Agrees.trans {basis : A → Bool} {s u v : Frame A T}
    (h : Agrees basis s u) (k : Agrees basis u v) : Agrees basis s v :=
  ⟨fun t => (h.1 t).trans (k.1 t), fun a => (h.2 a).trans (k.2 a)⟩

private theorem eq_of_get {p q : Pauli} (h : ∀ b, p.get b = q.get b) : p = q := by
  cases p
  cases q
  exact Pauli.mk.injEq _ _ _ _ |>.mpr ⟨h true, h false⟩

variable [DecidableEq A] [DecidableEq T] (basis : A → Bool)

/-- Execute the actual two-wire gate on the full Pauli frame. -/
def push (s : Frame A T) (e : Event A T) : Frame A T :=
  let (a,t) := step (basis e.anc) e.post (s.anc e.anc) (s.partner e.partner)
  ⟨fun i => if e.anc = i then a else s.anc i,
   fun j => if e.partner = j then t else s.partner j⟩

theorem push_anc (s : Frame A T) (e : Event A T) (a : A) :
    ((push basis s e).anc a).get (basis a) =
      ((s.anc a).get (basis a) ^^ (if e.anc = a then e.post.anc.get (basis a) else false)) := by
  by_cases h : e.anc = a
  · subst a
    simp [push, step_anc_active]
  · simp [push, h]

theorem push_partner (s : Frame A T) (e : Event A T) (t : T) (b : Bool) :
    ((push basis s e).partner t).get b =
      ((s.partner t).get b ^^
       (if e.partner = t then
          (if basis e.anc = b then (s.anc e.anc).get (basis e.anc) else false) ^^ e.post.tgt.get b
        else false)) := by
  by_cases h : e.partner = t
  · subst t
    by_cases hb : basis e.anc = b
    · subst b
      simp [push, step_tgt_active]
    · simp [push, step_tgt_get, hb]
  · simp [push, h]

theorem push_congr {s u : Frame A T} (h : Agrees basis s u) (e : Event A T) :
    Agrees basis (push basis s e) (push basis u e) := by
  constructor
  · intro t
    apply eq_of_get
    intro b
    rw [push_partner, push_partner, h.1, h.2]
  · intro a
    rw [push_anc, push_anc, h.2]

/-- Sharing the very same partner is allowed. Each gate adds its own
XOR contribution, independently of the earlier gate on the other ancilla. -/
theorem push_commute (s : Frame A T) {e f : Event A T} (h : e.anc ≠ f.anc) :
    Agrees basis (push basis (push basis s e) f) (push basis (push basis s f) e) := by
  constructor
  · intro t
    apply eq_of_get
    intro b
    simp only [push_partner, push_anc, if_neg h, if_neg (Ne.symm h), Bool.xor_false]
    simp only [Bool.xor_left_comm, Bool.xor_comm]
  · intro a
    simp only [push_anc, Bool.xor_left_comm, Bool.xor_comm]

def replay (s : Frame A T) (es : List (Event A T)) : Frame A T :=
  es.foldl (push basis) s

theorem replay_congr {s u : Frame A T} (h : Agrees basis s u) (es : List (Event A T)) :
    Agrees basis (replay basis s es) (replay basis u es) := by
  induction es generalizing s u with
  | nil => exact h
  | cons e es ih => exact ih (push_congr basis h e)

/-- Equality of local histories includes both the target and the fault
of each event. The number of occurrences of each target is unrestricted. -/
def SameOrder (es fs : List (Event A T)) : Prop :=
  ∀ i : A, es.filter (fun e => decide (e.anc = i)) = fs.filter (fun e => decide (e.anc = i))

/-- Move an ancilla's first event to the front, passing only events on
other ancillas. This proves both local-history and frame preservation. -/
private theorem pull_front (e : Event A T) (fs tail : List (Event A T))
    (h : fs.filter (fun f => decide (f.anc = e.anc)) = e :: tail) :
    ∃ zs, SameOrder (e :: zs) fs ∧
      ∀ s, Agrees basis (replay basis s (e :: zs)) (replay basis s fs) := by
  induction fs with
  | nil => simp at h
  | cons f fs ih =>
    by_cases hf : f.anc = e.anc
    · have he : f = e := by
        simp [hf] at h
        exact h.1
      subst f
      exact ⟨fs, fun _ => rfl, fun _ => Agrees.refl _ _⟩
    · have hh : fs.filter (fun k => decide (k.anc = e.anc)) = e :: tail := by
        simpa [hf] using h
      obtain ⟨zs, hz, hg⟩ := ih hh
      refine ⟨f :: zs, ?_, ?_⟩
      · intro a
        by_cases ha : f.anc = a
        · subst a
          simpa [Ne.symm hf] using hz f.anc
        · simpa [List.filter_cons, ha] using hz a
      · intro s
        exact (replay_congr basis (push_commute basis s (Ne.symm hf)) zs).trans
          (hg (push basis s f))

/-- Any shuffle that preserves each check's own gate sequence leaves the
full partner output and all active ancilla bits unchanged. -/
theorem interleave (s : Frame A T) {es fs : List (Event A T)} (h : SameOrder es fs) :
    Agrees basis (replay basis s es) (replay basis s fs) := by
  induction es generalizing s fs with
  | nil =>
    cases fs with
    | nil => exact Agrees.refl _ _
    | cons f fs => simpa using h f.anc
  | cons e es ih =>
    have hh : fs.filter (fun f => decide (f.anc = e.anc)) =
        e :: es.filter (fun f => decide (f.anc = e.anc)) := by
      simpa using (h e.anc).symm
    obtain ⟨zs, hz, hg⟩ := pull_front basis e fs _ hh
    have ht : SameOrder es zs := by
      intro a
      have hk := (h a).trans (hz a).symm
      by_cases ha : e.anc = a <;> simpa [ha] using hk
    exact (ih (push basis s e) ht).trans (hg s)

/-- Interleavings may also start in different passive ancilla frames. -/
theorem interleave_of_agrees {s u : Frame A T} (hu : Agrees basis s u)
    {es fs : List (Event A T)} (h : SameOrder es fs) :
    Agrees basis (replay basis s es) (replay basis u fs) :=
  (interleave basis s h).trans (replay_congr basis hu fs)

/-- All data and flag wires agree as complete Paulis. -/
theorem interleave_partner (s : Frame A T) {es fs : List (Event A T)}
    (h : SameOrder es fs) (t : T) :
    (replay basis s es).partner t = (replay basis s fs).partner t :=
  (interleave basis s h).1 t

/-- Any common flag readout basis and measurement flip give the same bit. -/
theorem interleave_readout (s : Frame A T) {es fs : List (Event A T)}
    (h : SameOrder es fs) (t : T) (b flip : Bool) :
    (((replay basis s es).partner t).get b ^^ flip) =
      (((replay basis s fs).partner t).get b ^^ flip) := by
  rw [interleave_partner basis s h]

end TwoFlag.Chain.Clifford
