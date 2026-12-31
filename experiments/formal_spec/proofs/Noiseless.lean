import Valid

/-!
# Detectors without faults

The trivial errors of `Spec.Trivial` flip no detector if and only if the order of the gadgets satisfies the crossing condition.
-/
set_option autoImplicit false
namespace Spec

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
  rw [xors_add, h1, Bool.false_xor] at h2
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
  obtain ⟨flags, perm⟩ := cnots_perm P on
  rw [perm.countP_eq, List.countP_append, ← (qubits_nodup on.2).count]
  simp [List.countP_map, List.count, Function.comp_def, Bool.beq_eq_decide_eq]

theorem wire_data (g : Gadget) (p : Partner) (q : Qubit) :
    p.wire g = .data q ↔ p = .data q := by cases p <;> simp [Partner.wire]

theorem couples_eq (c : List Op) (g : Gadget) (q : Qubit) :
    c.countP (·.couples g q) = (c.filterMap (Op.of g)).countP fun p => decide (p = .data q) := by
  rw [List.countP_filterMap]
  apply List.countP_congr
  intro o _
  cases o with
  | other w => simp [Op.couples, Op.of]
  | cnot k p => by_cases e : k = g <;> simp [Op.couples, Op.of, e]

theorem couples_count {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) {g : Gadget} (on : g.On L R) (q : Qubit) :
    c.countP (·.couples g q) = if q ∈ g.face.qubits then 1 else 0 := by
  rw [couples_eq, h.planned g on, cnots_count P on]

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
    cases a : o.couples g q <;> cases b : o.couples h q <;> simp [a, b, -List.countP_eq_zero] at h1 h2
    · simpa [pairs, before, a, b] using ih h1 h2
    · simp [pairs, before, a, b, pairs_zero g h q c (.inr h2)]
    · simp [pairs, before, a, b, pairs_zero g h q c (.inl h1), h2]
    · exact absurd b (by simp [not_both ne a])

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
          simp only [show Partner.wire k (.data r) = .data r from rfl, wire_data,
            ← couples_eq, hg, beq_self_eq_true, decide_true, Bool.true_and]
          -- This gate contributes only to r, which occurs once in Q.
          have delta (q : Qubit) : odd (pairs k h q (.cnot k (.data r) :: c)) =
              (odd (pairs k h q c) ^^ (odd (c.countP (·.couples h r)) && decide (r = q))) := by
            rw [pairs, odd_add]
            by_cases eq : r = q <;> simp [Op.couples, eq, odd]
          have one := total_nodup nd r
          rw [total_data, decide_eq_true (hQ r (by simp))] at one
          simp only [delta, xors_add, xors_and, one, Bool.and_true]
          exact Bool.xor_comm _ _
      · rw [skip fun q => by simp [Op.couples, e]]; simp [e]

/-- The error on the ancilla of `g` reaches the ancilla of `h` once for each shared qubit on which `g` acts first. -/
theorem cross_before {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) {g h : Gadget} (og : g.On L R) (oh : h.On L R) {s : Bool}
    (hg : g.isX = s) (ne : g ≠ h) : cross h s (fun k => decide (k = g)) c =
      odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c g h q) := by
  rw [cross_one hg ne (qubits_nodup og.2) c fun q hq => ?_, odd_countP]
  · refine congrArg xors (List.map_congr_left fun q hq => ?_)
    have h1 := (couples_count hc og q).trans (if_pos hq)
    have h2 := couples_count hc oh q
    by_cases m : q ∈ h.face.qubits
    · rw [if_pos m] at h2
      rw [(pairs_before ne q c h1 h2).1]
      cases before c g h q <;> simp [m, odd]
    · rw [if_neg m] at h2
      rw [pairs_zero g h q c (.inr h2)]
      simp [m, odd]
  · apply cnots_data (P := P)
    rw [← hc.planned g og]
    exact mem_partners.mpr hq

theorem cross_shared {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) {g h : Gadget} (og : g.On L R) (oh : h.On L R) (ne : g ≠ h) :
    odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c h g q) =
      odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c g h q) := by
  -- On each shared qubit exactly one of the two orders holds.
  have same : ∀ a b : Bool, (a ^^ b) = false → a = b := by decide
  rw [odd_countP, odd_countP]
  apply same
  rw [← xors_add, ← overlap og.2 oh.2, odd_countP]
  refine congrArg xors (List.map_congr_left fun q hq => ?_)
  by_cases m : q ∈ h.face.qubits
  · have g1 := (couples_count hc og q).trans (if_pos hq)
    have h1 := (couples_count hc oh q).trans (if_pos m)
    rw [(pairs_before ne q c g1 h1).2]
    cases before c g h q <;> simp [m]
  · simp [m]

/-! ### The outcomes -/

/-- The crossing condition for both types of error. -/
theorem crossing_iff {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (s : Bool) : Crossing c L R ↔
    ∀ g h : Gadget, g.On L R → h.On L R → g.isX = s → h.isX = !s →
      odd (g.face.qubits.countP fun q => decide (q ∈ h.face.qubits) && before c g h q) = false := by
  cases s with
  | true =>
    -- Reverse the order on the common face support, whose size is even.
    constructor <;> intro cr g h og oh hg hh
    · rw [← cross_shared hc og oh (by intro e; simp [e, hh] at hg)]
      exact cr g h og oh hg hh
    · rw [cross_shared hc og oh (by intro e; simp [e, hh] at hg)]
      exact cr g h og oh hg hh
  | false =>
    -- The same qubits can be counted from either face.
    constructor <;> intro cr g h og oh hg hh <;>
      rw [countP_swap (qubits_nodup og.2) (qubits_nodup oh.2)] <;>
      exact cr h g oh og hh hg

/-- Errors of type `s` on the ancillas in `A`. -/
def onAncillas (s : Bool) (A : Gadget → Bool) : Frame
  | .ancilla g => if A g then one s else .one
  | _ => .one

theorem onAncillas_part (s : Bool) (A : Gadget → Bool) (g : Gadget) : (onAncillas s A (.ancilla g)).part s = A g := by
  cases e : A g <;> simp [onAncillas, e, part_one, one_part]

/-- Remove active ancilla errors, one at a time.
To show an observable is zero, check the clean frame and a single toggle. -/
private theorem clear_ancillas {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R)
    (s : Bool) (f : Frame) (Φ : Frame → Bool)
    (zero : ∀ f, (∀ g p, .cnot g p ∈ c → g.isX = s → (f (.ancilla g)).part s = false) → Φ f = false)
    (toggle : ∀ g, g.On L R → g.isX = s → ∀ (f f' : Frame) (d : Bool),
      (∀ k, (f' (.ancilla k)).part s = ((f (.ancilla k)).part s ^^ (decide (k = g) && d))) → Φ f = Φ f') :
    Φ f = false := by
  let gs := (gadgets c).filter fun g => g.isX == s
  let clear (l : List Gadget) : Frame := fun w => if w ∈ l.map .ancilla then .one else f w
  have same (l : List Gadget) (sub : l ⊆ gs) : Φ f = Φ (clear l) := by
    induction l with
    | nil => simp [clear]
    | cons g l ih =>
      obtain ⟨m, t⟩ := List.mem_filter.mp (sub (List.mem_cons_self (a := g)))
      obtain ⟨p, hp⟩ := mem_gadgets.mp m
      refine (ih fun _ h => sub (List.mem_cons_of_mem _ h)).trans
        (toggle g (hc.no_other g p hp) (beq_iff_eq.mp t) _ _ ((clear l (.ancilla g)).part s) ?_)
      intro k
      by_cases e : k = g <;> simp [clear, e, part_one]
  refine (same gs fun _ h => h).trans (zero _ fun g p m t => ?_)
  have mem : g ∈ gs := List.mem_filter.mpr ⟨mem_gadgets.mpr ⟨p, m⟩, beq_iff_eq.mpr t⟩
  simp [clear, mem, part_one]

theorem cross_add (h : Gadget) (s : Bool) (A B : Gadget → Bool) (c : List Op) :
    cross h s (fun g => A g ^^ B g) c = (cross h s A c ^^ cross h s B c) := by
  induction c with
  | nil => rfl
  | cons o c ih =>
    cases o <;> simp [cross, ih, Bool.and_xor_distrib_left, Bool.and_xor_distrib_right,
      Bool.xor_left_comm, Bool.xor_comm]

theorem cross_zero {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (cr : Crossing c L R) {h : Gadget} (oh : h.On L R) {s : Bool}
    (hh : h.isX = !s) (A : Gadget → Bool) : cross h s A c = false := by
  have all := clear_ancillas hc s (onAncillas s A)
    (fun f => cross h s (fun k => (f (.ancilla k)).part s) c)
  simp only [onAncillas_part] at all
  apply all
  · intro f clean
    rw [cross_on (B := fun _ => false) c clean, cross_none]
  · intro g og t f f' d step
    have ne : g ≠ h := fun e => by rw [e, hh] at t; cases s <;> cases t
    cases d <;> simp [step, cross_add, cross_before hc og oh t ne, (crossing_iff hc s).mp cr g h og oh t hh]

/-- What the ancillas add to a set of data qubits and flags vanishes if it does for every gadget. -/
theorem carry_zero {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (s : Bool) (f : Frame) (Q : List Wire)
    (each : ∀ g : Gadget, g.On L R → g.isX = s → xors (Q.map fun w => odd ((P.cnots g).countP fun p => decide (p.wire g = w))) = false) :
    xors (Q.map (carry s c f)) = false := by
  refine clear_ancillas hc s f (fun r => xors (Q.map (carry s c r))) ?_ ?_
  · intro r clean
    exact xors_false (by simp [carry_clean s c r clean])
  · intro g og t r r' d step
    have add := carry_add (s := s) (f := r) (f' := r') c g d fun k _ => step k
    change xors (Q.map (carry s c r)) = xors (Q.map (carry s c r'))
    rw [show carry s c r' = _ from funext add, xors_add, xors_and, hc.planned g og, each g og t]
    simp

theorem carry_data {c : List Op} {P : Plan} {L R : Nat} (hc : Measures c P L R) (s : Bool) (f : Frame) (E : List Qubit)
    (each : ∀ a : Face, a.On L → odd (E.countP fun q => decide (q ∈ a.qubits)) = false) :
    xors (E.map fun q => carry s c f (.data q)) = false := by
  have := carry_zero hc s f (E.map .data) fun g og _ => by
    rw [List.map_map, ← each g.face og.2, odd_countP]
    refine congrArg xors (List.map_congr_left fun q _ => ?_)
    simp only [Function.comp, wire_data, cnots_count P og]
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
  · -- Sum over a finite set containing the alleged error and every check.
    rintro ⟨e, nd, mem, w⟩
    obtain ⟨fs, hf⟩ := all_faces L
    obtain ⟨U, ndU, hU⟩ := dedup (e ++ fs.flatMap Face.qubits)
    have zero := carry_data hc x f U fun a ha => by
      rw [count_subset ndU (qubits_nodup ha) (fun q hq => ?_), face_even ha]
      exact (hU q).mpr (List.mem_append.mpr (.inr (List.mem_flatMap.mpr ⟨a, (hf a).mpr ha, hq⟩)))
    have hit (q : Qubit) : (run c (zeros c) f (.data q)).part x = decide (q ∈ e) :=
      Bool.eq_iff_iff.mpr ((mem q).symm.trans decide_eq_true_iff.symm)
    simp only [← dat, hit] at zero
    rw [← odd_countP, count_subset ndU nd (fun q hq => (hU q).mpr (List.mem_append.mpr (.inl hq))), w] at zero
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
  have z := (all f tr).zero oh.2 h.round oh.1
  rw [← hh] at z
  change (run c (zeros c) f (.ancilla h)).part (!h.isX) = false at z
  rw [hh, Bool.not_not, collect hh, hc.planned h oh, xors_cnots P oh] at z
  have clean : xors (h.face.qubits.map fun q => (f ((Partner.data q).wire h)).part x) = false :=
    xors_false (by simp [f, Partner.wire, onAncillas, part_one])
  rw [clean] at z
  simpa [f, onAncillas_part, ne.symm, cross_before hc og oh hg ne] using z

end Spec
