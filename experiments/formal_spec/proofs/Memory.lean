import Distance

/-! Repeated rounds: the circuit distance of a memory experiment. -/
set_option autoImplicit false
namespace Spec

theorem memory_columns {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) (hR : 0 < R) {x : Bool} {F : List Fault}
    (hF : MemoryError L R x c F) :
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.Valid P L R x) ∧ Silent C ∧ ∃ ys, Is L (total C) ys := by
  obtain ⟨len, ⟨quiet, diff, first, last⟩, e, nd, mem, w⟩ := hF
  obtain ⟨C, c1, c2, c3, c4⟩ := circuit_columns h len x fun g i on _ => quiet g i on
  have all (a : Face) (ha : a.On L) : ∀ r, r < R → outcome (final c F) ⟨r, !x, a⟩ = false := by
    intro r
    induction r with
    | zero => exact fun _ => first a ha
    | succ r ih => intro hr; rw [diff a _ r ha hr]; exact ih (by omega)
  exact ⟨C, c1, c2, c3, is_of_odd (L := L) (T := total C) (fun q => total_on c2)
    (fun a ha => by
      rw [show total C = _ from funext c4]
      have := last a ha
      rw [all a ha _ (by omega)] at this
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

theorem cross_congr {h : Gadget} {s : Bool} {A B : Gadget → Bool} (e : ∀ g : Gadget, g.isX = s → A g = B g) (c : List Op) :
    cross h s A c = cross h s B c := by
  induction c with
  | nil => rfl
  | cons o c ih =>
    cases o with
    | other v => exact ih
    | cnot g p =>
      rw [cross, cross, ih]
      by_cases t : g.isX = s
      · rw [e g t]
      · rw [show (g.isX == s) = false from beq_eq_false_iff_ne.mpr t]; rfl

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
    | other v =>
      have same (w : Wire) : (Op.act nofault f (.other v) w).part s = (f w).part s := by
        rw [Op.act, hit_part, nofault, part_one]; simp
      simp only [same]; rfl
    | cnot k p =>
      have act (w : Wire) : (Op.act nofault f (.cnot k p) w).part s = ((f w).part s ^^
          (if k.isX = s then decide (w = p.wire k) && (f (.ancilla k)).part s
             else decide (w = .ancilla k) && (f (p.wire k)).part s)) := by
        rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne k k p), nofault, part_one]; simp
      by_cases t : k.isX = s
      · have anc (g : Gadget) : (Op.act nofault f (.cnot k p) (.ancilla g)).part s = (f (.ancilla g)).part s := by
          rw [act, if_pos t]; simp [wire_ne]
        have ne : k ≠ h := fun e => hs (e ▸ t)
        have partner : ∀ l : List Partner, xors (l.map fun q => (Op.act nofault f (.cnot k p) (q.wire h)).part s) =
            (xors (l.map fun q => (f (q.wire h)).part s) ^^
              ((f (.ancilla k)).part s && odd (l.countP fun q => decide (q.wire h = p.wire k)))) := by
          intro l
          induction l with
          | nil => simp [odd]
          | cons q l ih =>
            rw [List.map_cons, xors_cons, ih, act, if_pos t, List.map_cons, xors_cons, List.countP_cons, odd_add]
            cases decide (q.wire h = p.wire k) <;> cases (f (.ancilla k)).part s <;> cases (f (q.wire h)).part s <;>
              cases xors (l.map _) <;> cases odd (l.countP _) <;> rfl
        simp only [anc, partner, List.filterMap_cons, Op.of, ne, if_false, cross, t, beq_self_eq_true, Bool.true_and, Bool.xor_assoc]
      · have partner (q : Partner) : (Op.act nofault f (.cnot k p) (q.wire h)).part s = (f (q.wire h)).part s := by
          rw [act, if_neg t]; simp [Ne.symm (wire_ne h k q)]
        have t' : (k.isX == s) = false := beq_eq_false_iff_ne.mpr t
        have rest : cross h s (fun g => (Op.act nofault f (.cnot k p) (.ancilla g)).part s) c =
            cross h s (fun g => (f (.ancilla g)).part s) c := by
          refine cross_congr (fun g hg => ?_) c
          have : g ≠ k := fun e => t (e ▸ hg)
          rw [act, if_neg t]; simp [this]
        simp only [partner, rest, cross, t', Bool.false_and, Bool.false_xor]
        rw [act, if_neg t]
        by_cases e : k = h
        · subst e
          simp only [List.filterMap_cons, Op.of, if_true, List.map_cons, xors_cons, decide_true, Bool.true_and, Bool.xor_assoc]
        · have e' : ¬ h = k := fun h => e h.symm
          simp [Op.of, e, e']

/-- The special case without errors on the ancillas of type `s`. -/
theorem gather (s : Bool) (c : List Op) (f : Frame)
    (clean : ∀ g p, .cnot g p ∈ c → g.isX = s → (f (.ancilla g)).part s = false) (g : Gadget) (hg : g.isX = !s) :
    (run c (zeros c) f (.ancilla g)).part s =
      ((f (.ancilla g)).part s ^^ xors ((c.filterMap (Op.of g)).map fun p => (f (p.wire g)).part s)) := by
  rw [collect hg]
  have : ∀ d : List Op, (∀ o ∈ d, o ∈ c) → cross g s (fun k => (f (.ancilla k)).part s) d = false := by
    intro d
    induction d with
    | nil => intro _; rfl
    | cons o d ih =>
      intro hd
      have := ih fun o ho => hd o (List.mem_cons_of_mem _ ho)
      cases o with
      | other v => exact this
      | cnot k p =>
        rw [cross, this]
        by_cases t : k.isX = s
        · rw [clean k p (hd _ (by simp)) t]; simp
        · simp [t]
  rw [this c fun _ h => h, Bool.xor_false]

theorem xors_cnots (P : Plan) {L R : Nat} {g : Gadget} (on : g.On L R) (T : Partner → Bool) :
    xors ((P.cnots g).map T) = xors (g.face.qubits.map fun q => T (.data q)) := by
  by_cases big : ∃ a b, g.face = .octagon a b
  · obtain ⟨a, b, e⟩ := big
    have : P.cnots g = (P.octagon g.round g.isX a b).steps.map fun
        | .d k => .data (vertex a b k)
        | .f i => .flag i := by
      unfold Plan.cnots
      split
      · rename_i h; rw [e] at h; cases h; rfl
      · rename_i h; exact absurd e (h _ _)
      · rename_i h _; exact absurd e (h _ _)
    rw [this, e, List.map_map, xors_perm ((P.octagon g.round g.isX a b).complete.map _), List.map_append, xors_append,
      List.map_map, List.map_map, List.map_append, xors_append, Bool.xor_self, Bool.xor_false, Face.qubits, List.map_map]
    rfl
  · obtain ⟨w, x, y, z, cn, _, perm⟩ := four_cnots (P := P) on fun a b e => big ⟨a, b, e⟩
    rw [cn, ← xors_perm (perm.map _)]
    simp only [List.map_cons, List.map_nil, xors_cons, xors_nil]
    cases T (.flag 0) <;> simp

theorem run_same (s : Bool) (c : List Op) (f : Frame) (clean : ∀ g : Gadget, g.isX = s → (f (.ancilla g)).part s = false)
    (w : Wire) (hw : Seen s w) : (run c (zeros c) f w).part s = (f w).part s := by
  rw [run_zeros s c f w hw, carry_one s c f clean, Bool.xor_false]

/-- X errors on the qubits of a logical operator at the beginning are not detected. -/
theorem memory_upper {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) (hR : 0 < R) (prep : Prepares L c) (x : Bool) :
    ∃ F, MemoryError L R x c F ∧ cost F ≤ 2*L+3 := by
  obtain ⟨ys, hy, len⟩ := shortest L
  obtain ⟨nd, w, on, even⟩ := (is_logical hy).2
  let e := ys.map Sharp.xy
  change e.Nodup at nd
  have el : e.length = 2*L+3 := by rw [List.length_map, len]
  obtain ⟨qs, rest, rfl, ndq, all⟩ := prep
  let E : List Fault := qs.map fun q => (if q ∈ e then one x else .one, .one)
  -- the frame after the preparation
  have start : ∀ (qs : List Qubit) (f : Frame) (w : Wire), qs.Nodup → ∀ s,
      (run (qs.map fun q => .other (.data q)) (qs.map fun q => ((if q ∈ e then one x else .one, .one) : Fault)) f w).part s =
        ((f w).part s ^^ match w with
          | .data q => decide (q ∈ qs) && decide (q ∈ e) && decide (x = s)
          | _ => false) := by
    intro qs
    induction qs with
    | nil => intro f w _ s; cases w <;> simp [run]
    | cons r qs ih =>
      intro f w nd s
      obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
      rw [List.map_cons, List.map_cons, run, ih _ _ nd, Op.act, hit_part]
      cases w with
      | flag g i => simp
      | ancilla g => simp
      | data q =>
        simp only [Wire.data.injEq]
        by_cases e1 : q = r
        · subst e1
          by_cases e2 : q ∈ e
          · simp [e2, fresh, one_part]; cases decide (x = s) <;> cases (f (.data q)).part s <;> rfl
          · simp [e2, part_one]
        · simp [e1]
  let f0 : Frame := run (qs.map fun q => .other (.data q)) E fun _ => .one
  have f0_data (q : Qubit) (s : Bool) : (f0 (.data q)).part s = (decide (q ∈ e) && decide (x = s)) := by
    have := start qs (fun _ => .one) (.data q) ndq s
    change (f0 _).part s = _ at this
    rw [this, part_one]
    by_cases m : q ∈ e
    · obtain ⟨a, ha, hq⟩ := on q m
      simp [m, all a ha q hq]
    · simp [m]
  have f0_anc (g : Gadget) (s : Bool) : (f0 (.ancilla g)).part s = false := by
    have := start qs (fun _ => .one) (.ancilla g) ndq s
    change (f0 _).part s = _ at this
    rw [this, part_one]; rfl
  have f0_flag (g : Gadget) (i : Nat) (s : Bool) : (f0 (.flag g i)).part s = false := by
    have := start qs (fun _ => .one) (.flag g i) ndq s
    change (f0 _).part s = _ at this
    rw [this, part_one]; rfl
  have fin : final (qs.map (fun q => Op.other (.data q)) ++ rest) (E ++ zeros rest) = run rest (zeros rest) f0 := by
    rw [final, run_append _ _ _ _ _ (by simp [E])]
  have clean (s : Bool) : ∀ g : Gadget, g.isX = s → (f0 (.ancilla g)).part s = false := fun g _ => f0_anc g s
  have dat (q : Qubit) (s : Bool) : (run rest (zeros rest) f0 (.data q)).part s = (decide (q ∈ e) && decide (x = s)) := by
    rw [run_same s rest f0 (clean s) (.data q) trivial, f0_data]
  have par (a : Face) (ha : a.On L) (s : Bool) : odd (a.qubits.countP fun q => decide (q ∈ e) && decide (x = s)) = false := by
    by_cases t : x = s
    · simp only [t, decide_true, Bool.and_true]; exact even a ha
    · simp only [t, decide_false, Bool.and_false]; simp [odd]
  have planned (g : Gadget) (og : g.On L R) : rest.filterMap (Op.of g) = P.cnots g := by
    rw [← h.planned g og, List.filterMap_append]
    have : (qs.map fun q => Op.other (.data q)).filterMap (Op.of g) = [] := by
      rw [List.filterMap_eq_nil_iff]
      intro o ho
      obtain ⟨q, _, rfl⟩ := List.mem_map.mp ho
      rfl
    rw [this, List.nil_append]
  have out (g : Gadget) (og : g.On L R) : outcome (run rest (zeros rest) f0) g = false := by
    unfold outcome
    have t : g.isX = !(!g.isX) := by simp
    rw [gather (!g.isX) rest f0 (fun k _ _ => clean _ k) g t, f0_anc, planned g og, xors_cnots P og]
    simp only [Partner.wire, f0_data]
    rw [← odd_countP, par g.face og.2]; rfl
  refine ⟨E ++ zeros rest, ⟨by simp [E, zeros_length], ⟨fun g i og => ?_, fun a t r ha hr => ?_, fun a ha => ?_, fun a ha => ?_⟩,
    e, nd, fun q => ?_, w⟩, ?_⟩
  · rw [fin, raised, run_same g.isX rest f0 (clean _) (.flag g i) rfl, f0_flag]
  · rw [fin, out _ ⟨hr, ha⟩, out _ ⟨by simp only; omega, ha⟩]
  · rw [fin, out _ ⟨hR, ha⟩]
  · rw [fin, out _ ⟨by simp only; omega, ha⟩, parity]
    have := par a ha x
    rw [show (fun q => decide (q ∈ e) && decide (x = x)) = _ from funext fun q => (dat q x).symm] at this
    exact this.symm
  · rw [fin, dat]; simp
  · have app (F G : List Fault) : cost (F ++ G) = cost F + cost G := List.countP_append
    rw [app, zeros_cost, ← el]
    have : cost E ≤ (qs.filter fun q => decide (q ∈ e)).length := by
      rw [cost, List.countP_map, List.countP_eq_length_filter]
      refine sub_length (ndq.filter _) fun q hq => ?_
      obtain ⟨m, t⟩ := List.mem_filter.mp hq
      refine List.mem_filter.mpr ⟨m, ?_⟩
      by_cases hm : q ∈ e
      · simpa using hm
      · simp [hm] at t
    have := sub_length (ndq.filter fun q => decide (q ∈ e)) (qs := e) fun q hq => by simpa using (List.mem_filter.mp hq).2
    omega

theorem memory_robust {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) (hR : 0 < R) (prep : Prepares L c) (x : Bool)
    (hr : ∀ a b, a+b < L → Robust P L R x a b) : Distance (MemoryError L R x c) (2*L+3) :=
  distance_of (memory_upper h hR prep x) fun _ => memory_lower h hR x hr

end Spec
