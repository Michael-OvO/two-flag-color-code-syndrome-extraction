import Memory

/-!
# Separate halves

If the gadgets of one type run in a part of a round of their own, every error of one round is an error of the memory experiment
with as many faults, also for invalid schedules.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points)

theorem no_cnot {c : List Op} {g : Gadget} : c.filterMap (Op.of g) = [] ↔ ∀ p, .cnot g p ∉ c := by
  rw [List.filterMap_eq_nil_iff]
  constructor
  · intro h p hp
    have := h _ hp
    simp [Op.of] at this
  · intro h o ho
    cases o with
    | other w => rfl
    | cnot k p =>
      have : k ≠ g := fun e => h p (e ▸ ho)
      simp [Op.of, this]

theorem run_nofault (c : List Op) (w : Wire) : run c (zeros c) (fun _ => .one) w = .one := final_zeros c w

/-- Columns of one type in round `r`, all in the part `v` of the circuit. -/
theorem halves {c : List Op} {P : Plan} {L R r : Nat} (h : Measures c P L R) (hR : r < R) {s : Bool} (sep : Separate c s r)
    {C : List Column} (valid : ∀ k ∈ C, k.Valid P L R s ∧ ∀ g, k.gadget = some g → g.round = r) (quiet : Silent C)
    {ys : Points} (log : Is L (total C) ys) : ∃ F, MemoryError L R s c F ∧ cost F ≤ C.length := by
  obtain ⟨u, v, w, rfl, inside, outside, side⟩ := sep
  -- the gadgets of type `s` in round `r`
  have none' (g : Gadget) (t : g.round = r ∧ g.isX = s) : u.filterMap (Op.of g) = [] ∧ w.filterMap (Op.of g) = [] :=
    ⟨no_cnot.mpr fun p hp => outside g p (List.mem_append.mpr (.inl hp)) t,
      no_cnot.mpr fun p hp => outside g p (List.mem_append.mpr (.inr hp)) t⟩
  obtain ⟨F, f1, f2, f0, f3, f4⟩ := realize hR s (c := v) (fun a ha => by
    have := h.planned ⟨r, s, a⟩ ⟨hR, ha⟩
    obtain ⟨h1, h2⟩ := none' ⟨r, s, a⟩ ⟨rfl, rfl⟩
    rwa [List.filterMap_append, List.filterMap_append, h1, h2, List.nil_append, List.append_nil] at this) C valid
  let f := final v F
  have fin : final (u ++ v ++ w) (zeros u ++ F ++ zeros w) = run w (zeros w) f := by
    rw [final, run_append (u ++ v) w _ _ _ (by simp [zeros_length, f1]), run_append u v _ _ _ (zeros_length u)]
    have : run u (zeros u) (fun _ => .one) = fun _ => .one := funext (run_nofault u)
    rw [this]; rfl
  have clean (k : Gadget) (t : ¬ (k.round = r ∧ k.isX = s)) : f (.ancilla k) = .one :=
    untouched k v F _ f0 fun p hp => t (inside k p hp)
  have dat (q : Qubit) : (f (.data q)).part s = total C q := f4 _ trivial
  -- the later part of the circuit adds nothing
  have later (x : Wire) (hx : Seen s x) : (run w (zeros w) f x).part s = (f x).part s := by
    rw [run_zeros s w f x hx]
    have : carry s w f x = false := by
      apply xors_false
      intro b hb
      obtain ⟨o, ho, rfl⟩ := List.mem_map.mp hb
      cases o with
      | other _ => rfl
      | cnot k p =>
        have : f (.ancilla k) = .one := clean k (outside k p (List.mem_append.mpr (.inr ho)))
        simp only [this, part_one, Bool.and_false]
    rw [this, Bool.xor_false]
  have other (x : Wire) : (run w (zeros w) f x).part (!s) = false :=
    run_clean _ w _ _ (fun e he => by
      obtain ⟨_, _, rfl⟩ := List.mem_map.mp he
      exact ⟨part_one _, part_one _⟩) f3 x
  have par (a : Face) (ha : a.On L) : odd (a.qubits.countP fun q => (f (.data q)).part s) = false := by
    simp only [dat]; exact log.even ha
  have flip (t : Bool) (ne : t ≠ s) : t = !s := by cases s <;> cases t <;> simp_all
  -- the outcomes of the checks
  have out (g : Gadget) (og : g.On L R) : outcome (run w (zeros w) f) g = false := by
    unfold outcome
    by_cases t : g.isX = s
    · rw [t]; exact other _
    · have t := flip _ t
      have cl : f (.ancilla g) = .one := clean g fun h => by rw [h.2] at t; cases s <;> cases t
      have whole := h.planned g og
      have mid : v.filterMap (Op.of g) = [] := no_cnot.mpr fun p hp => by
        rw [(inside g p hp).2] at t; cases s <;> cases t
      rw [List.filterMap_append, List.filterMap_append, mid, List.append_nil] at whole
      rw [show (!g.isX) = s by rw [t]; simp]
      rcases side g t with no | no
      · -- after the gadgets of type `s`
        rw [no_cnot.mpr no, List.nil_append] at whole
        rw [gather s w f (fun k p hp _ => by rw [clean k (outside k p (List.mem_append.mpr (.inr hp))), part_one]) g t, cl, part_one, whole,
          xors_cnots P og]
        simp only [Partner.wire]
        rw [← odd_countP, par g.face og.2]; rfl
      · rw [untouched g w _ _ (at_zeros w) no, cl, part_one]
  refine ⟨zeros u ++ F ++ zeros w, ⟨by simp [zeros_length, f1], ⟨fun g i og => ?_, fun a t r' ha hr => ?_,
    fun a ha => ?_, fun a ha => ?_⟩, ?_⟩, ?_⟩
  · rw [fin, raised]
    by_cases t : g.isX = s
    · rw [t, later (.flag g i) t, f4 (.flag g i) t]; exact quiet g i
    · rw [flip _ t]; exact other _
  · rw [fin, out _ ⟨hr, ha⟩, out _ ⟨by simp only; omega, ha⟩]
  · rw [fin, out _ ⟨by simp only; omega, ha⟩]
  · rw [fin, out _ ⟨by simp only; omega, ha⟩, parity]
    simp only [later _ (show Seen s (.data _) from trivial)]
    exact (par a ha).symm
  · obtain ⟨e, nd, mem, w'⟩ := log.weight
    exact ⟨e, nd, fun q => by rw [fin, later _ (show Seen s (.data q) from trivial), dat]; exact mem q, w'⟩
  · have app (F G : List Fault) : cost (F ++ G) = cost F + cost G := List.countP_append
    rw [app, app, zeros_cost, zeros_cost]; omega

end Spec
