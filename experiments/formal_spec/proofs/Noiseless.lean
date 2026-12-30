import Valid

/-!
# Detectors without faults

The trivial errors of `Spec.Trivial` flip no detector if and only if the order of the gadgets satisfies the crossing condition.
-/
set_option autoImplicit false
namespace Spec

/-- A linear function of the errors on finitely many ancillas vanishes if it vanishes for each of them. -/
theorem linear_zero (Φ : (Gadget → Bool) → Bool) (gs : List Gadget) (none' : Φ (fun _ => false) = false)
    (add : ∀ A B, Φ (fun g => A g ^^ B g) = (Φ A ^^ Φ B)) (loc : ∀ A B, (∀ g ∈ gs, A g = B g) → Φ A = Φ B)
    (each : ∀ g ∈ gs, Φ (fun k => decide (k = g)) = false) (A : Gadget → Bool) : Φ A = false := by
  have part : ∀ l : List Gadget, (∀ g ∈ l, g ∈ gs) → Φ (fun k => A k && decide (k ∈ l)) = false := by
    intro l
    induction l with
    | nil => intro _; simpa using none'
    | cons g l ih =>
      intro hl
      have hi := ih fun g hg => hl g (List.mem_cons_of_mem _ hg)
      by_cases new : A g = true ∧ g ∉ l
      · have : (fun k => A k && decide (k ∈ g :: l)) = fun k => (A k && decide (k ∈ l)) ^^ decide (k = g) := by
          funext k
          by_cases e : k = g
          · subst e; simp [new.1, new.2]
          · simp [e]
        rw [this, add, hi, each g (hl g (by simp))]; rfl
      · have : (fun k => A k && decide (k ∈ g :: l)) = fun k => (A k && decide (k ∈ l)) := by
          funext k
          by_cases e : k = g
          · subst e
            cases a : A k with
            | false => rfl
            | true =>
              have : k ∈ l := Classical.byContradiction fun h => new ⟨a, h⟩
              simp [this]
          · simp [e]
        rw [this, hi]
  rw [loc A (fun k => A k && decide (k ∈ gs)) fun g hg => by simp [hg]]
  exact part gs fun _ h => h

def gadgets (c : List Op) : List Gadget := c.filterMap fun
  | .cnot g _ => some g
  | .other _ => none

theorem mem_gadgets {c : List Op} {g : Gadget} : g ∈ gadgets c ↔ ∃ p, .cnot g p ∈ c := by
  rw [gadgets, List.mem_filterMap]
  constructor
  · rintro ⟨o, ho, e⟩
    cases o with
    | other w => cases e
    | cnot k p => cases e; exact ⟨p, ho⟩
  · rintro ⟨p, hp⟩; exact ⟨_, hp, rfl⟩

/-! ### Overlaps of the faces -/

/-- Two faces share an even number of qubits. -/
theorem overlap {L : Nat} {a b : Face} (ha : a.On L) (hb : b.On L) : odd (a.qubits.countP fun q => decide (q ∈ b.qubits)) = false := by
  obtain ⟨ys, hy, _⟩ := shortest L
  have i := (is_logical hy).1
  obtain ⟨zs, i'⟩ := i.check hb
  have h1 := i.even ha
  have h2 := i'.even ha
  rw [odd_countP] at h1 h2 ⊢
  have : ∀ l : List Qubit, ∀ S T : Qubit → Bool, xors (l.map fun q => S q ^^ T q) = (xors (l.map S) ^^ xors (l.map T)) := by
    intro l S T
    induction l with
    | nil => rfl
    | cons q l ih => simp only [List.map_cons, xors_cons, ih]; cases S q <;> cases T q <;> cases xors (l.map S) <;> cases xors (l.map T) <;> rfl
  rw [this, h1, Bool.false_xor] at h2
  exact h2

theorem face_even {L : Nat} {a : Face} (ha : a.On L) : odd a.qubits.length = false := by
  have := overlap ha ha
  rwa [show a.qubits.countP (fun q => decide (q ∈ a.qubits)) = a.qubits.length from
    List.countP_eq_length.mpr fun q hq => decide_eq_true hq] at this

theorem countP_swap {a b : List Qubit} (ha : a.Nodup) (hb : b.Nodup) (T : Qubit → Bool) :
    a.countP (fun q => decide (q ∈ b) && T q) = b.countP fun q => decide (q ∈ a) && T q := by
  rw [List.countP_eq_length_filter, List.countP_eq_length_filter]
  refine same_length (ha.filter _) (hb.filter _) fun q => ?_
  simp only [List.mem_filter, Bool.and_eq_true, decide_eq_true_eq]
  exact ⟨fun h => ⟨h.2.1, h.1, h.2.2⟩, fun h => ⟨h.2.1, h.1, h.2.2⟩⟩

/-! ### Each gadget acts once on each of its qubits -/

theorem cnots_count (P : Plan) {L R : Nat} {g : Gadget} (on : g.On L R) (q : Qubit) :
    (P.cnots g).countP (fun p => decide (p = .data q)) = if q ∈ g.face.qubits then 1 else 0 := by
  rw [← (qubits_nodup on.2).count]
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
    rw [this, e, List.countP_map, (P.octagon g.round g.isX a b).complete.countP_eq, List.countP_append]
    have flags : ((List.range (P.octagon g.round g.isX a b).flags ++ List.range (P.octagon g.round g.isX a b).flags).map Step.f).countP
        ((fun p => decide (p = Partner.data q)) ∘ fun
          | .d k => .data (vertex a b k)
          | .f i => .flag i) = 0 := by
      rw [List.countP_eq_zero]
      intro s hs
      obtain ⟨i, _, rfl⟩ := List.mem_map.mp hs
      simp
    rw [flags, Nat.add_zero, Face.qubits, List.count, List.countP_map, List.countP_map]
    apply List.countP_congr
    intro k _
    simp
  · obtain ⟨w, x, y, z, cn, _, perm⟩ := four_cnots (P := P) on fun a b e => big ⟨a, b, e⟩
    rw [cn, ← perm.count_eq, List.count]
    simp [List.countP_cons]

theorem couples_count {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) {g : Gadget} (on : g.On L R) (q : Qubit) :
    c.countP (·.couples g q) = if q ∈ g.face.qubits then 1 else 0 := by
  rw [← cnots_count P on q, ← h.planned g on, List.countP_filterMap]
  apply List.countP_congr
  intro o _
  cases o with
  | other w => simp [Op.couples, Op.of]
  | cnot k p => by_cases e : k = g <;> simp [Op.couples, Op.of, e]

/-! ### Who is first -/

/-- The number of pairs of a CNOT of `g` on `q` and a later one of `h` on `q`. -/
def pairs (g h : Gadget) (q : Qubit) : List Op → Nat
  | [] => 0
  | o :: c => pairs g h q c + if o.couples g q then c.countP (·.couples h q) else 0

theorem pairs_zero (g h : Gadget) (q : Qubit) : ∀ c : List Op, c.countP (·.couples g q) = 0 ∨ c.countP (·.couples h q) = 0 →
    pairs g h q c = 0 := by
  intro c
  induction c with
  | nil => intro _; rfl
  | cons o c ih =>
    intro z
    rw [List.countP_cons, List.countP_cons] at z
    rw [pairs, ih (by omega)]
    split
    · rename_i e; rw [if_pos e] at z; omega
    · rfl

theorem not_both {g h : Gadget} (ne : g ≠ h) {q : Qubit} {o : Op} (e : o.couples g q = true) : o.couples h q = false := by
  cases o with
  | other w => rfl
  | cnot k p =>
    simp only [Op.couples, decide_eq_true_eq] at e
    simp [Op.couples, e.1, ne]

theorem pairs_before {g h : Gadget} (ne : g ≠ h) (q : Qubit) : ∀ c : List Op, c.countP (·.couples g q) = 1 →
    c.countP (·.couples h q) = 1 → pairs g h q c = (before c g h q).toNat ∧ before c h g q = !before c g h q := by
  intro c
  induction c with
  | nil => intro h1; cases h1
  | cons o c ih =>
    intro h1 h2
    rw [List.countP_cons] at h1 h2
    by_cases a : o.couples g q = true
    · have b := not_both ne a
      rw [if_pos a] at h1; rw [b] at h2
      rw [pairs, if_pos a, pairs_zero g h q c (.inl (by omega))]
      simp only [before, List.takeWhile_cons, a, b, Bool.not_false, Bool.not_true, if_true, List.any_cons, Bool.true_or,
        Bool.false_eq_true, if_false, List.any_nil]
      simp at h2
      exact ⟨by simp [h2], by simp⟩
    · have a : o.couples g q = false := by simpa using a
      by_cases b : o.couples h q = true
      · rw [a] at h1; rw [if_pos b] at h2
        rw [pairs, a, pairs_zero g h q c (.inr (by omega))]
        simp [before, a, b]
      · have b : o.couples h q = false := by simpa using b
        rw [a] at h1; rw [b] at h2
        obtain ⟨h3, h4⟩ := ih (by simpa using h1) (by simpa using h2)
        rw [pairs, a, h3]
        simp only [before] at h4 ⊢
        simp only [List.takeWhile_cons, a, b, Bool.not_false, if_true, List.any_cons, Bool.false_or]
        exact ⟨by simp, h4⟩

/-- One ancilla with an error, seen by a gadget of the other type. -/
theorem cross_one {g h : Gadget} {s : Bool} (hg : g.isX = s) (ne : g ≠ h) {Q : List Qubit} (nd : Q.Nodup) :
    ∀ c : List Op, (∀ q, .cnot g (.data q) ∈ c → q ∈ Q) →
      cross h s (fun k => decide (k = g)) c = xors (Q.map fun q => odd (pairs g h q c)) := by
  have ne' : ¬ h = g := fun e => ne e.symm
  intro c
  induction c with
  | nil => intro _; exact (xors_false (by simp [pairs, odd])).symm
  | cons o c ih =>
    intro hQ
    have hi := ih fun q hq => hQ q (List.mem_cons_of_mem _ hq)
    have skip (e : ∀ q, o.couples g q = false) : xors (Q.map fun q => odd (pairs g h q (o :: c))) = xors (Q.map fun q => odd (pairs g h q c)) := by
      simp [pairs, e]
    cases o with
    | other w => rw [skip fun q => rfl]; exact hi
    | cnot k p =>
      rw [cross, hi]
      by_cases e : k = g
      · subst e
        cases p with
        | flag i =>
          rw [skip fun q => by simp [Op.couples]]
          have : (c.filterMap (Op.of h)).countP (fun p' => decide (p'.wire h = Partner.wire k (.flag i))) = 0 := by
            rw [List.countP_eq_zero]
            intro p' _
            cases p' <;> simp [Partner.wire, ne']
          rw [this]; simp [odd]
        | data r =>
          have cnt : (c.filterMap (Op.of h)).countP (fun p' => decide (p'.wire h = Partner.wire k (.data r))) = c.countP (·.couples h r) := by
            rw [List.countP_filterMap]
            apply List.countP_congr
            intro o _
            cases o with
            | other w => simp [Op.couples, Op.of]
            | cnot k' p => by_cases e : k' = h <;> cases p <;> simp [Op.couples, Op.of, e, Partner.wire]
          rw [cnt, hg]
          simp only [beq_self_eq_true, decide_true, Bool.true_and]
          have mem := hQ r (by simp)
          have go : ∀ Q : List Qubit, Q.Nodup → xors (Q.map fun q => odd (pairs k h q (.cnot k (.data r) :: c))) =
              ((decide (r ∈ Q) && odd (c.countP (·.couples h r))) ^^ xors (Q.map fun q => odd (pairs k h q c))) := by
            intro Q
            induction Q with
            | nil => intro _; rfl
            | cons q Q ih =>
              intro nd
              obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
              rw [List.map_cons, xors_cons, ih nd, List.map_cons, xors_cons, pairs, odd_add]
              by_cases e : r = q
              · subst e
                simp [Op.couples, fresh, Bool.xor_left_comm]
              · simp only [Op.couples, Partner.data.injEq, e, and_false, decide_false, Bool.false_eq_true, if_false, List.mem_cons, false_or]
                rw [show odd 0 = false from rfl, Bool.xor_false, ← Bool.xor_assoc, ← Bool.xor_assoc, Bool.xor_comm (odd _) (_ && _)]
          rw [go Q nd]; simp [mem]
      · rw [skip fun q => by simp [Op.couples, e]]; simp [e]

/-- The error on the ancilla of `g` reaches the ancilla of `h` once for each shared qubit on which `g` acts first. -/
theorem cross_before {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) {g h : Gadget} (og : g.On L R) (oh : h.On L R) {s : Bool}
    (hg : g.isX = s) (ne : g ≠ h) : cross h s (fun k => decide (k = g)) c =
      odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c g h q) := by
  rw [cross_one hg ne (qubits_nodup og.2) c fun q hq => ?_, odd_countP]
  · refine congrArg xors (List.map_congr_left fun q hq => ?_)
    have h1 := couples_count hc og q
    have h2 := couples_count hc oh q
    rw [if_pos hq] at h1
    by_cases m : q ∈ h.face.qubits
    · rw [if_pos m] at h2
      rw [(pairs_before ne q c h1 h2).1]
      cases before c g h q <;> simp [m, odd]
    · rw [if_neg m] at h2
      rw [pairs_zero g h q c (.inr h2)]
      simp [m, odd]
  · have h1 := couples_count hc og q
    apply Classical.byContradiction
    intro no
    rw [if_neg no, List.countP_eq_zero] at h1
    exact h1 _ hq (by simp [Op.couples])

theorem cross_shared {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) {g h : Gadget} (og : g.On L R) (oh : h.On L R) (ne : g ≠ h) :
    odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c h g q) =
      odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c g h q) := by
  have even := overlap og.2 oh.2
  rw [odd_countP] at even ⊢
  rw [odd_countP]
  have : ∀ l : List Qubit, (∀ q ∈ l, q ∈ g.face.qubits) → xors (l.map fun q => decide (q ∈ h.face.qubits)) =
      (xors (l.map fun q => decide (q ∈ h.face.qubits) && before c h g q) ^^ xors (l.map fun q => decide (q ∈ h.face.qubits) && before c g h q)) := by
    intro l
    induction l with
    | nil => intro _; rfl
    | cons q l ih =>
      intro hl
      rw [List.map_cons, xors_cons, ih fun q hq => hl q (List.mem_cons_of_mem _ hq), List.map_cons, xors_cons, List.map_cons, xors_cons]
      by_cases m : q ∈ h.face.qubits
      · have h1 := couples_count hc og q
        have h2 := couples_count hc oh q
        rw [if_pos (hl q (by simp))] at h1
        rw [if_pos m] at h2
        rw [(pairs_before ne q c h1 h2).2]
        simp only [m, decide_true, Bool.true_and]
        cases before c g h q <;> cases xors (l.map fun q => decide (q ∈ h.face.qubits) && before c h g q) <;>
          cases xors (l.map fun q => decide (q ∈ h.face.qubits) && before c g h q) <;> rfl
      · simp only [m, decide_false, Bool.false_and, Bool.false_xor]
  rw [this _ fun _ h => h] at even
  revert even
  cases xors (g.face.qubits.map fun q => decide (q ∈ h.face.qubits) && before c h g q) <;>
    cases xors (g.face.qubits.map fun q => decide (q ∈ h.face.qubits) && before c g h q) <;> simp

/-! ### The outcomes -/

/-- The crossing condition for both types of error. -/
theorem crossing_iff {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (s : Bool) : Crossing c L R ↔
    ∀ g h : Gadget, g.On L R → h.On L R → g.isX = s → h.isX = !s →
      odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c g h q) = false := by
  have ne {g h : Gadget} (hg : g.isX = s) (hh : h.isX = !s) : g ≠ h := fun e => by rw [e, hh] at hg; cases s <;> cases hg
  cases s with
  | true =>
    constructor
    · intro cr g h og oh hg hh
      rw [← cross_shared hc og oh (ne hg hh)]; exact cr g h og oh hg hh
    · intro cr g h og oh hg hh
      rw [cross_shared hc og oh (ne hg hh)]; exact cr g h og oh hg hh
  | false =>
    constructor
    · intro cr g h og oh hg hh
      rw [countP_swap (qubits_nodup og.2) (qubits_nodup oh.2)]; exact cr h g oh og hh hg
    · intro cr g h og oh hg hh
      rw [countP_swap (qubits_nodup og.2) (qubits_nodup oh.2)]; exact cr h g oh og hh hg

theorem cross_none (h : Gadget) (s : Bool) (c : List Op) : cross h s (fun _ => false) c = false := by
  induction c with
  | nil => rfl
  | cons o c ih => cases o <;> simp [cross, ih]

theorem cross_add (h : Gadget) (s : Bool) (A B : Gadget → Bool) (c : List Op) :
    cross h s (fun g => A g ^^ B g) c = (cross h s A c ^^ cross h s B c) := by
  induction c with
  | nil => rfl
  | cons o c ih =>
    cases o with
    | other w => exact ih
    | cnot g p =>
      simp only [cross, ih]
      cases g.isX == s <;> cases A g <;> cases B g <;> cases odd _ <;> cases cross h s A c <;> cases cross h s B c <;> rfl

theorem cross_loc (h : Gadget) (s : Bool) {A B : Gadget → Bool} (c : List Op) (e : ∀ g ∈ gadgets c, A g = B g) :
    cross h s A c = cross h s B c := by
  induction c with
  | nil => rfl
  | cons o c ih =>
    have hi := ih fun g hg => e g (by
      obtain ⟨p, hp⟩ := mem_gadgets.mp hg
      exact mem_gadgets.mpr ⟨p, List.mem_cons_of_mem _ hp⟩)
    cases o with
    | other w => exact hi
    | cnot g p => rw [cross, cross, hi, e g (mem_gadgets.mpr ⟨p, by simp⟩)]

theorem cross_zero {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (cr : Crossing c L R) {h : Gadget} (oh : h.On L R) {s : Bool}
    (hh : h.isX = !s) (A : Gadget → Bool) : cross h s A c = false := by
  refine linear_zero (cross h s · c) (gadgets c) (cross_none h s c) (fun A B => cross_add h s A B c) (fun A B e => cross_loc h s c e)
    (fun g hg => ?_) A
  obtain ⟨p, hp⟩ := mem_gadgets.mp hg
  have og := hc.no_other g p hp
  by_cases t : g.isX = s
  · change cross h s (fun k => decide (k = g)) c = false
    rw [cross_before hc og oh t fun e => by rw [e, hh] at t; cases s <;> cases t]
    exact (crossing_iff hc s).mp cr g h og oh t hh
  · change cross h s (fun k => decide (k = g)) c = false
    rw [cross_congr (B := fun _ => false) fun k hk => decide_eq_false fun e : k = g => t (e ▸ hk)]
    exact cross_none h s c

/-- Errors of type `s` on the ancillas in `A`. -/
def onAncillas (s : Bool) (A : Gadget → Bool) : Frame
  | .ancilla g => if A g then one s else .one
  | _ => .one

theorem onAncillas_part (s : Bool) (A : Gadget → Bool) (g : Gadget) : (onAncillas s A (.ancilla g)).part s = A g := by
  cases e : A g <;> simp [onAncillas, e, part_one, one_part]

theorem carry_sum (s : Bool) (A B : Gadget → Bool) (c : List Op) (w : Wire) :
    carry s c (onAncillas s fun g => A g ^^ B g) w = (carry s c (onAncillas s A) w ^^ carry s c (onAncillas s B) w) := by
  unfold carry
  induction c with
  | nil => rfl
  | cons o c ih =>
    rw [List.map_cons, xors_cons, ih, List.map_cons, xors_cons, List.map_cons, xors_cons]
    generalize xors (c.map _) = u
    generalize xors (c.map _) = v
    cases o with
    | other w' => simp
    | cnot g p =>
      simp only [onAncillas_part]
      cases g.isX == s <;> cases decide (p.wire g = w) <;> cases A g <;> cases B g <;> cases u <;> cases v <;> rfl

/-- What the ancillas add to a set of data qubits and flags vanishes if it does for every gadget. -/
theorem carry_zero {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (s : Bool) (f : Frame) (Q : List Wire)
    (each : ∀ g : Gadget, g.On L R → g.isX = s → xors (Q.map fun w => odd ((P.cnots g).countP fun p => decide (p.wire g = w))) = false) :
    xors (Q.map (carry s c f)) = false := by
  have same (f f' : Frame) (h : ∀ k : Gadget, k.isX = s → (f' (.ancilla k)).part s = (f (.ancilla k)).part s) (w : Wire) :
      carry s c f' w = carry s c f w := by
    have := carry_add (f := f) (f' := f') c ⟨0, s, .top 0⟩ false (fun k hk => by rw [h k hk]; simp) w
    simpa using this
  have start : xors (Q.map (carry s c f)) = xors (Q.map (carry s c (onAncillas s fun g => (f (.ancilla g)).part s))) :=
    congrArg xors (List.map_congr_left fun w _ => (same _ _ (fun k _ => onAncillas_part s _ k) w).symm)
  rw [start]
  refine linear_zero (fun A => xors (Q.map (carry s c (onAncillas s A)))) (gadgets c) ?_ (fun A B => ?_) (fun A B e => ?_) (fun g hg => ?_) _
  · refine xors_false fun b hb => ?_
    obtain ⟨w, _, rfl⟩ := List.mem_map.mp hb
    exact carry_one s c _ (fun g _ => onAncillas_part s _ g) w
  · clear each start
    induction Q with
    | nil => rfl
    | cons w Q ih =>
      simp only [List.map_cons, xors_cons, ih, carry_sum]
      generalize xors (Q.map (carry s c (onAncillas s A))) = u
      generalize xors (Q.map (carry s c (onAncillas s B))) = v
      cases carry s c (onAncillas s A) w <;> cases carry s c (onAncillas s B) w <;> cases u <;> cases v <;> rfl
  · refine congrArg xors (List.map_congr_left fun w _ => congrArg xors (List.map_congr_left fun o ho => ?_))
    cases o with
    | other v => rfl
    | cnot g p => simp only [onAncillas_part]; rw [e g (mem_gadgets.mpr ⟨p, ho⟩)]
  · obtain ⟨p, hp⟩ := mem_gadgets.mp hg
    have og := hc.no_other g p hp
    have one' (w : Wire) : carry s c (onAncillas s fun k => decide (k = g)) w =
        ((g.isX == s) && odd ((P.cnots g).countP fun p => decide (p.wire g = w))) := by
      have := carry_add (s := s) (f := onAncillas s fun _ => false) (f' := onAncillas s fun k => decide (k = g)) c g true
        (fun k _ => by rw [onAncillas_part, onAncillas_part]; simp) w
      rw [this, carry_one s c _ (fun g _ => onAncillas_part s _ g), hc.planned g og]; simp
    have all : Q.map (carry s c (onAncillas s fun k => decide (k = g))) =
        Q.map fun w => (g.isX == s) && odd ((P.cnots g).countP fun p => decide (p.wire g = w)) :=
      List.map_congr_left fun w _ => one' w
    change xors (Q.map (carry s c (onAncillas s fun k => decide (k = g)))) = false
    rw [all]
    by_cases t : g.isX = s
    · simpa [t] using each g og t
    · exact xors_false fun b hb => by
        obtain ⟨w, _, rfl⟩ := List.mem_map.mp hb
        simp [t]

theorem carry_data {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (s : Bool) (f : Frame) (E : List Qubit)
    (each : ∀ a : Face, a.On L → odd (E.countP fun q => decide (q ∈ a.qubits)) = false) :
    xors (E.map fun q => carry s c f (.data q)) = false := by
  have := carry_zero hc s f (E.map .data) fun g og _ => by
    rw [List.map_map, ← each g.face og.2, odd_countP]
    refine congrArg xors (List.map_congr_left fun q _ => ?_)
    have : (P.cnots g).countP (fun p => decide (p.wire g = .data q)) = (P.cnots g).countP fun p => decide (p = .data q) :=
      List.countP_congr fun p _ => by cases p <;> simp [Partner.wire]
    simp only [Function.comp, this, cnots_count P og]
    split <;> simp [odd, *]
  rwa [List.map_map] at this

/-- **Detectors have fixed values if the crossing condition holds.** -/
theorem trivial_undetected {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (hR : 0 < R) (cr : Crossing c L R) {x : Bool} {f : Frame}
    (tr : Trivial x f) : Undetected L R x (carried c f) ∧ ¬ OddWeight (carried c f) x := by
  obtain ⟨t1, t2, t3⟩ := tr
  change Undetected L R x (run c (zeros c) f) ∧ ¬ OddWeight (run c (zeros c) f) x
  have out (g : Gadget) (og : g.On L R) : outcome (run c (zeros c) f) g = xors (g.face.qubits.map fun q => (f (.data q)).part (!g.isX)) := by
    unfold outcome
    have t : g.isX = !(!g.isX) := by simp
    rw [collect t, t2, cross_zero hc cr og t, hc.planned g og, xors_cnots P og]
    simp [Partner.wire]
  have dat (q : Qubit) : (run c (zeros c) f (.data q)).part x = carry x c f (.data q) := by
    rw [run_zeros x c f _ (show Seen x (.data q) from trivial), t1, Bool.false_xor]
  have clean (a : Face) : xors (a.qubits.map fun q => (f (.data q)).part x) = false := by simp only [t1]; exact xors_false (by simp)
  refine ⟨⟨fun g i og => ?_, fun a t r ha hr => ?_, fun a ha => ?_, fun a ha => ?_⟩, ?_⟩
  · rw [raised, run_zeros g.isX c f (.flag g i) rfl, t3, Bool.false_xor]
    have := carry_zero hc g.isX f [.flag g i] fun k ok _ => by
      rw [List.map_cons, List.map_nil, xors_cons, xors_nil, Bool.xor_false, odd_countP, xors_cnots P ok]
      exact xors_false (by simp [Partner.wire])
    simpa using this
  · rw [out _ ⟨hr, ha⟩, out _ ⟨by simp only; omega, ha⟩]
  · rw [out _ ⟨hR, ha⟩]; simpa using clean a
  · rw [out _ ⟨by simp only; omega, ha⟩, parity, odd_countP]
    simp only [dat]
    rw [carry_data hc x f a.qubits fun b hb => overlap ha hb]; simpa using clean a
  · rintro ⟨e, nd, mem, w⟩
    obtain ⟨fs, hf⟩ := all_faces L
    obtain ⟨U, ndU, hU⟩ := dedup (e ++ fs.flatMap Face.qubits)
    have sub (a : Face) (ha : a.On L) : ∀ q ∈ a.qubits, q ∈ U := fun q hq =>
      (hU q).mpr (List.mem_append.mpr (.inr (List.mem_flatMap.mpr ⟨a, (hf a).mpr ha, hq⟩)))
    have zero := carry_data hc x f U fun a ha => by
      rw [List.countP_eq_length_filter, same_length (ndU.filter _) (qubits_nodup ha) fun q => by
        simp only [List.mem_filter, decide_eq_true_eq]; exact ⟨fun h => h.2, fun h => ⟨sub a ha q h, h⟩⟩]
      exact face_even ha
    simp only [← dat] at zero
    rw [← odd_countP, List.countP_eq_length_filter, same_length (ndU.filter _) nd fun q => by
      rw [List.mem_filter, mem]
      exact ⟨fun h => h.2, fun h => ⟨(hU q).mpr (List.mem_append.mpr (.inl ((mem q).mpr h))), h⟩⟩, w] at zero
    cases zero

/-- **The crossing condition is necessary** in either basis. -/
theorem crossing_of {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (x : Bool)
    (all : ∀ f, Trivial x f → Undetected L R x (carried c f)) : Crossing c L R := by
  rw [crossing_iff hc x]
  intro g h og oh hg hh
  have ne : g ≠ h := fun e => by rw [e, hh] at hg; cases x <;> cases hg
  let f : Frame := onAncillas x fun k => decide (k = g)
  have tr : Trivial x f := ⟨fun _ => part_one x, fun k => by
    by_cases e : k = g
    · subst e; simp [f, onAncillas, one_part, hg]
    · simp [f, onAncillas, e, part_one], fun _ _ => part_one _⟩
  obtain ⟨_, diff, start, _⟩ := all f tr
  have zero : ∀ r, r < R → outcome (carried c f) ⟨r, !x, h.face⟩ = false := by
    intro r
    induction r with
    | zero => exact fun _ => start _ oh.2
    | succ r ih => intro hr; rw [diff _ _ r oh.2 hr]; exact ih (by omega)
  have z := zero h.round oh.1
  rw [← hh] at z
  change (run c (zeros c) f (.ancilla h)).part (!h.isX) = false at z
  rw [hh, Bool.not_not, collect hh, hc.planned h oh, xors_cnots P oh] at z
  have anc : (fun k => (f (.ancilla k)).part x) = fun k => decide (k = g) := funext fun k => onAncillas_part x _ k
  rw [anc, onAncillas_part, decide_eq_false (Ne.symm ne), cross_before hc og oh hg ne] at z
  have : xors (h.face.qubits.map fun q => (f ((Partner.data q).wire h)).part x) = false := xors_false (by
    intro b hb
    obtain ⟨q, _, rfl⟩ := List.mem_map.mp hb
    exact part_one x)
  rw [this] at z
  simpa using z

end Spec
