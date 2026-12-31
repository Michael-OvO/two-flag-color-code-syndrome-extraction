import Distance

/-! Repeated rounds: the circuit distance of a memory experiment. -/
set_option autoImplicit false
namespace Spec

/-- A zero first outcome and zero differences force every outcome in the measured basis. -/
theorem Undetected.zero {L R : Nat} {x : Bool} {f : Frame} (h : Undetected L R x f)
    {a : Face} (ha : a.On L) (r : Nat) (hr : r < R) : outcome f ⟨r, !x, a⟩ = false := by
  induction r with
  | zero => exact h.2.2.1 _ ha
  | succ r ih => rw [h.2.1 a _ r ha hr, ih (by omega)]

theorem memory_columns {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) (hR : 0 < R) {x : Bool} {F : List Fault}
    (hF : MemoryError L R x c F) :
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.Valid P L R x) ∧ Silent C ∧ ∃ ys, Is L (total C) ys := by
  obtain ⟨len, und, e, nd, mem, w⟩ := hF
  obtain ⟨C, c1, c2, c3, c4⟩ := circuit_columns h len x fun g i on _ => und.1 g i on
  exact ⟨C, c1, c2, c3, is_of_odd (L := L) (T := total C) (fun q => total_on c2)
    (fun a ha => by
      rw [show total C = _ from funext c4]
      have := und.2.2.2 a ha
      rw [und.zero ha _ (by omega)] at this
      exact this.symm) ⟨e, nd, fun q => by rw [c4]; exact mem q, w⟩⟩

theorem memory_lower {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) (hR : 0 < R) (x : Bool)
    (hr : ∀ a b, a+b < L → Robust P L R x a b) {F : List Fault} (hF : MemoryError L R x c F) : 2*L+3 ≤ cost F := by
  obtain ⟨C, c1, c2, c3, ys, log⟩ := memory_columns h hR hF
  exact Nat.le_trans (columns_bound hr c2 c3 log) c1

/-! ### Data errors at the beginning -/

/-- What the ancillas of type `s` with an error (`A g`) add to the ancilla of `h`, a gadget of the other type, through the data. -/
def cross (h : Gadget) (s : Bool) (A : Gadget → Bool) : List Op → Bool
  | [] => false
  | .other _ :: c => cross h s A c
  | .cnot g p :: c => ((g.isX == s) && A g && odd ((c.filterMap (Op.of h)).countP fun p' => decide (p'.wire h = p.wire g))) ^^ cross h s A c

/-- Only same-type ancillas that occur in the circuit can contribute. -/
theorem cross_on {h : Gadget} {s : Bool} {A B : Gadget → Bool} (c : List Op)
    (e : ∀ g p, .cnot g p ∈ c → g.isX = s → A g = B g) : cross h s A c = cross h s B c := by
  induction c with
  | nil => rfl
  | cons o c ih =>
    have rest := ih fun g p m => e g p (List.mem_cons_of_mem _ m)
    cases o with
    | other v => exact rest
    | cnot g p =>
      rw [cross, cross, rest]
      by_cases t : g.isX = s
      · rw [e g p (by simp) t]
      · simp [beq_eq_false_iff_ne.mpr t]

theorem cross_congr {h : Gadget} {s : Bool} {A B : Gadget → Bool}
    (e : ∀ g : Gadget, g.isX = s → A g = B g) (c : List Op) :
    cross h s A c = cross h s B c := cross_on c fun g _ _ => e g

theorem cross_none (h : Gadget) (s : Bool) (c : List Op) : cross h s (fun _ => false) c = false := by
  induction c with
  | nil => rfl
  | cons o c ih => cases o <;> simp [cross, ih]

/-- Without faults the ancilla of a gadget of the other type collects the errors of its partners. -/
theorem collect {h : Gadget} {s : Bool} (hh : h.isX = !s) (c : List Op) : ∀ f : Frame,
    (run c (zeros c) f (.ancilla h)).part s = ((f (.ancilla h)).part s ^^
      xors ((c.filterMap (Op.of h)).map fun p => (f (p.wire h)).part s) ^^ cross h s (fun g => (f (.ancilla g)).part s) c) := by
  have hs : h.isX ≠ s := by rw [hh]; cases s <;> simp
  induction c with
  | nil => intro f; simp [run, cross]
  | cons o c ih =>
    intro f
    change (run c (zeros c) (o.act nofault f) (.ancilla h)).part s = _
    rw [ih]
    cases o with
    | other v => simp [Op.act, hit_part, nofault, part_one, Op.of, cross]
    | cnot k p =>
      have act (w : Wire) : (Op.act nofault f (.cnot k p) w).part s = ((f w).part s ^^
          (if k.isX = s then decide (w = p.wire k) && (f (.ancilla k)).part s
             else decide (w = .ancilla k) && (f (p.wire k)).part s)) := by
        rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne k k p), nofault, part_one]; simp
      -- In either direction all source ancillas keep their component.
      have rest : cross h s (fun g => (Op.act nofault f (.cnot k p) (.ancilla g)).part s) c =
          cross h s (fun g => (f (.ancilla g)).part s) c := by
        refine cross_congr (fun g hg => ?_) c
        by_cases e : g = k
        · subst g; simp [act, hg, wire_ne]
        · simp [act, e, wire_ne]
      rw [rest]
      by_cases t : k.isX = s
      · have ne : k ≠ h := fun e => hs (e ▸ t)
        simp [act, t, wire_ne, Op.of, ne, cross, odd_countP, ← xors_and, xors_add, Bool.and_comm]
      · have no (q : Partner) : q.wire h ≠ .ancilla k := (wire_ne h k q).symm
        by_cases e : k = h
        · subst k; simp [act, t, no, Op.of, cross, Bool.beq_eq_decide_eq]
        · simp [act, t, no, Op.of, e, Ne.symm e, cross, Bool.beq_eq_decide_eq]

/-- The special case without errors on the ancillas of type `s`. -/
theorem gather (s : Bool) (c : List Op) (f : Frame)
    (clean : ∀ g p, .cnot g p ∈ c → g.isX = s → (f (.ancilla g)).part s = false) (g : Gadget) (hg : g.isX = !s) :
    (run c (zeros c) f (.ancilla g)).part s =
      ((f (.ancilla g)).part s ^^ xors ((c.filterMap (Op.of g)).map fun p => (f (p.wire g)).part s)) := by
  rw [collect hg, cross_on (B := fun _ => false) c clean, cross_none, Bool.xor_false]

theorem xors_cnots (P : Plan) {L R : Nat} {g : Gadget} (on : g.On L R) (T : Partner → Bool) :
    xors ((P.cnots g).map T) = xors (g.face.qubits.map fun q => T (.data q)) := by
  obtain ⟨flags, perm⟩ := cnots_perm P on
  simpa [Function.comp_def] using xors_perm (perm.map T)

theorem run_same (s : Bool) (c : List Op) (f : Frame) (clean : ∀ g : Gadget, g.isX = s → (f (.ancilla g)).part s = false)
    (w : Wire) (hw : Seen s w) : (run c (zeros c) f w).part s = (f w).part s := by
  rw [run_zeros s c f w hw, carry_one s c f clean, Bool.xor_false]

/-- X errors on the qubits of a logical operator at the beginning are not detected. -/
theorem memory_upper {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) (hR : 0 < R) (prep : Prepares L c) (x : Bool) :
    ∃ F, MemoryError L R x c F ∧ cost F ≤ 2*L+3 := by
  obtain ⟨e, ⟨nd, w, on, even⟩, el⟩ := (code_distance L).1
  obtain ⟨qs, rest, rfl, ndq, all⟩ := prep
  have sub : e ⊆ qs := by
    intro q m
    obtain ⟨a, ha, hq⟩ := on q m
    exact all a ha q hq
  -- Plant the logical operator e on the data. Every wire is prepared at most once.
  let f0 : Frame := fun w => if w ∈ e.map .data then one x else .one
  let E (q : Qubit) : Fault := (f0 (.data q), .one)
  have start (l : List Qubit) (hl : l.Nodup) (f : Frame) (w : Wire) :
      run (l.map fun q => .other (.data q)) (l.map E) f w =
        if w ∈ l.map .data then (f0 w).mul (f w) else f w := by
    induction l generalizing f with
    | nil => simp [run]
    | cons q l ih =>
      obtain ⟨fresh, nd⟩ := List.nodup_cons.mp hl
      rw [List.map_cons, List.map_cons, run, ih nd]
      by_cases atq : w = .data q
      · subst w; simp [Op.act, hit, fresh, E]
      · apply ite_congr <;> simp [Op.act, hit, atq]
  have fin : final (qs.map (fun q => Op.other (.data q)) ++ rest) (qs.map E ++ zeros rest) =
      run rest (zeros rest) f0 := by
    rw [final, run_append _ _ _ _ _ (by simp)]
    apply congrArg (run rest (zeros rest))
    funext w
    rw [start qs ndq]
    split
    · simp [Pauli.mul, Pauli.one]
    · rename_i off
      have no : w ∉ e.map .data := fun h => off (List.map_subset _ sub h)
      simp [f0, no]
  -- Evolution without further faults reads the even parity on each face.
  have f0_data (q : Qubit) (s : Bool) : (f0 (.data q)).part s = (decide (q ∈ e) && decide (x = s)) := by
    by_cases m : q ∈ e <;> simp [f0, m, one_part, part_one]
  have f0_anc (g : Gadget) (s : Bool) : (f0 (.ancilla g)).part s = false := by simp [f0, part_one]
  have clean (s : Bool) : ∀ g : Gadget, g.isX = s → (f0 (.ancilla g)).part s = false := fun g _ => f0_anc g s
  have dat (q : Qubit) (s : Bool) : (run rest (zeros rest) f0 (.data q)).part s = (decide (q ∈ e) && decide (x = s)) := by
    rw [run_same s rest f0 (clean s) (.data q) trivial, f0_data]
  have par (a : Face) (ha : a.On L) (s : Bool) : odd (a.qubits.countP fun q => decide (q ∈ e) && decide (x = s)) = false := by
    by_cases t : x = s
    · simpa [t] using even a ha
    · simp [t, odd]
  have planned (g : Gadget) (og : g.On L R) : rest.filterMap (Op.of g) = P.cnots g := by
    simp [← h.planned g og, List.filterMap_map, Function.comp_def, Op.of]
  have out (g : Gadget) (og : g.On L R) : outcome (run rest (zeros rest) f0) g = false := by
    unfold outcome
    have t : g.isX = !(!g.isX) := by simp
    rw [gather (!g.isX) rest f0 (fun k _ _ => clean _ k) g t, f0_anc, planned g og, xors_cnots P og]
    simp only [Partner.wire, f0_data]
    rw [← odd_countP, par g.face og.2]; rfl
  refine ⟨qs.map E ++ zeros rest, ⟨by simp [zeros_length],
    ⟨fun g i _ => ?_, fun a t r ha hr => ?_, fun a ha => ?_, fun a ha => ?_⟩, e, nd, fun q => ?_, w⟩, ?_⟩
  · rw [fin, raised, run_same g.isX rest f0 (clean _) (.flag g i) rfl]
    simp [f0, part_one]
  · rw [fin, out _ ⟨hr, ha⟩, out _ ⟨by simp only; omega, ha⟩]
  · rw [fin, out _ ⟨hR, ha⟩]
  · rw [fin, out _ ⟨by simp only; omega, ha⟩, parity]
    simpa [dat] using (even a ha).symm
  · rw [fin, dat]; simp
  · have app (F G : List Fault) : cost (F ++ G) = cost F + cost G := List.countP_append
    rw [app, zeros_cost, Nat.add_zero, ← el, cost, List.countP_map, ← count_subset ndq nd sub]
    apply Nat.le_of_eq
    refine List.countP_congr fun q _ => ?_
    cases x <;> by_cases m : q ∈ e <;> simp [E, f0, m, one, Pauli.one]

theorem memory_robust {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) (hR : 0 < R) (prep : Prepares L c) (x : Bool)
    (hr : ∀ a b, a+b < L → Robust P L R x a b) : Distance (MemoryError L R x c) (2*L+3) :=
  distance_of (memory_upper h hR prep x) fun _ => memory_lower h hR x hr

end Spec
