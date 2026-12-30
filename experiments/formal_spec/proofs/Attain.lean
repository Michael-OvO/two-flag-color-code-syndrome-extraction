import Bound

/-!
# Every set of columns is a set of faults of the circuit

Together with the lower bound this gives the distance of one round exactly.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points Move Mask Pays orient boundary)

theorem Pauli.ext_part {p q : Pauli} (h : ∀ s, p.part s = q.part s) : p = q := by
  have a := h true
  have b := h false
  cases p; cases q
  simp only [Pauli.part, if_true, Bool.false_eq_true, if_false] at a b
  rw [a, b]

def Frame.mul (f f' : Frame) : Frame := fun w => (f w).mul (f' w)
def Fault.mul (e e' : Fault) : Fault := (e.1.mul e'.1, e.2.mul e'.2)
def nofault : Fault := (.one, .one)

theorem act_mul (o : Op) (e e' : Fault) (f f' : Frame) :
    o.act (e.mul e') (f.mul f') = (o.act e f).mul (o.act e' f') := by
  have hit_mul (v : Wire) (a b : Pauli) (f f' : Frame) : hit v (a.mul b) (f.mul f') = (hit v a f).mul (hit v b f') := by
    funext w
    apply Pauli.ext_part
    intro s
    simp only [hit_part, Frame.mul, part_mul]
    cases decide (w = v) <;> cases a.part s <;> cases b.part s <;> cases (f w).part s <;> cases (f' w).part s <;> rfl
  cases o with
  | other v => exact hit_mul v e.1 e'.1 f f'
  | cnot g p =>
    have cp : (if g.isX then copy (.ancilla g) (p.wire g) (f.mul f') else copy (p.wire g) (.ancilla g) (f.mul f')) =
        Frame.mul (if g.isX then copy (.ancilla g) (p.wire g) f else copy (p.wire g) (.ancilla g) f)
          (if g.isX then copy (.ancilla g) (p.wire g) f' else copy (p.wire g) (.ancilla g) f') := by
      funext w
      apply Pauli.ext_part
      intro s
      simp only [copy_part _ _ _ _ _ (wire_ne g g p), Frame.mul, part_mul]
      generalize decide (w = p.wire g) = a
      generalize decide (w = .ancilla g) = b
      split <;> cases a <;> cases b <;> cases (f w).part s <;> cases (f' w).part s <;> simp <;>
        cases (f (.ancilla g)).part s <;> cases (f' (.ancilla g)).part s <;> simp
    simp only [Op.act]
    rw [cp, Fault.mul, hit_mul, hit_mul]

theorem run_mul (c : List Op) : ∀ (F F' : List Fault) (f f' : Frame), F.length = c.length → F'.length = c.length →
    run c (List.zipWith Fault.mul F F') (f.mul f') = (run c F f).mul (run c F' f') := by
  induction c with
  | nil => intro F F' f f' h h'; cases F <;> cases F' <;> simp_all [run]
  | cons o c ih =>
    intro F F' f f' h h'
    match F, F', h, h' with
    | e :: F, e' :: F', h, h' =>
      rw [List.zipWith_cons_cons, run, act_mul, ih _ _ _ _ (by simpa using h) (by simpa using h')]
      rfl

theorem cost_mul (F F' : List Fault) : cost (List.zipWith Fault.mul F F') ≤ cost F + cost F' := by
  induction F generalizing F' with
  | nil => simp [cost]
  | cons e F ih =>
    cases F' with
    | nil => simp [cost]
    | cons e' F' =>
      rw [List.zipWith_cons_cons, cost_cons, cost_cons, cost_cons]
      have := ih F'
      by_cases h : e = (.one, .one)
      · by_cases h' : e' = (.one, .one)
        · have : e.mul e' = (.one, .one) := by rw [h, h']; rfl
          simp only [this, ne_eq, not_true, if_false]; omega
        · simp only [ne_eq, h', not_false_eq_true, if_true]; split <;> omega
      · simp only [ne_eq, h, not_false_eq_true, if_true]; split <;> omega

/-! ### Circuits without faults -/

def zeros (c : List Op) : List Fault := c.map fun _ => nofault

theorem zeros_length (c : List Op) : (zeros c).length = c.length := by simp [zeros]

theorem zeros_cost (c : List Op) : cost (zeros c) = 0 := by
  rw [cost, List.countP_eq_zero]
  intro e he
  obtain ⟨_, _, rfl⟩ := List.mem_map.mp he
  simp [nofault]

theorem run_zeros (s : Bool) (c : List Op) (f : Frame) (w : Wire) (hw : Seen s w) :
    (run c (zeros c) f w).part s = ((f w).part s ^^ carry s c f w) := by
  obtain ⟨C, h1, _, h3⟩ := columns s c (zeros c) f (zeros_length c)
  rw [zeros_cost, Nat.le_zero, List.length_eq_zero_iff] at h1
  rw [h3 w hw, h1]
  simp

theorem run_append (c d : List Op) : ∀ (F G : List Fault) (f : Frame), F.length = c.length →
    run (c ++ d) (F ++ G) f = run d G (run c F f) := by
  induction c with
  | nil => intro F G f h; cases F <;> simp_all [run]
  | cons o c ih =>
    intro F G f h
    match F, h with
    | e :: F, h => rw [List.cons_append, List.cons_append, run, ih _ _ _ (by simpa using h)]; rfl

/-- Without faults and errors of type `s` there are none later. -/
theorem run_clean (s : Bool) (c : List Op) : ∀ (F : List Fault) (f : Frame),
    (∀ e ∈ F, e.1.part s = false ∧ e.2.part s = false) → (∀ w, (f w).part s = false) → ∀ w, (run c F f w).part s = false := by
  induction c with
  | nil => intro F f _ hf w; cases F <;> exact hf w
  | cons o c ih =>
    intro F f hF hf w
    cases F with
    | nil => exact hf w
    | cons e F =>
      refine ih F _ (fun e he => hF e (List.mem_cons_of_mem _ he)) (fun w => ?_) w
      obtain ⟨h1, h2⟩ := hF e (by simp)
      cases o with
      | other v => rw [Op.act, hit_part, h1, hf]; simp
      | cnot g p => rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne g g p), h1, h2, hf, hf, hf]; simp

theorem final_zeros (c : List Op) (w : Wire) : final c (zeros c) w = .one := by
  apply Pauli.ext_part
  intro s
  rw [part_one]
  refine run_clean s c _ _ (fun e he => ?_) (fun _ => part_one s) w
  obtain ⟨_, _, rfl⟩ := List.mem_map.mp he
  exact ⟨part_one s, part_one s⟩

/-! ### One fault -/

/-- The Pauli error that is only seen as an error of type `s`. -/
def one (s : Bool) : Pauli := ⟨s, !s⟩

theorem one_part (s t : Bool) : (one s).part t = decide (s = t) := by cases s <;> cases t <;> rfl

/-- All faults of `F` are at CNOTs. -/
def AtCnots (c : List Op) (F : List Fault) : Prop := ∀ p ∈ c.zip F, ∀ w, p.1 = .other w → p.2 = nofault

theorem at_zeros (c : List Op) : AtCnots c (zeros c) := by
  intro p hp w _
  have := (List.of_mem_zip hp).2
  obtain ⟨_, _, e⟩ := List.mem_map.mp this
  exact e.symm

theorem at_mul {c : List Op} : ∀ {F G : List Fault}, AtCnots c F → AtCnots c G → AtCnots c (List.zipWith Fault.mul F G) := by
  induction c with
  | nil => intro F G _ _ p hp; simp at hp
  | cons o c ih =>
    intro F G hF hG
    cases F with
    | nil => intro p hp; simp at hp
    | cons e F =>
      cases G with
      | nil => intro p hp; simp at hp
      | cons e' G =>
        intro p hp w hw
        rw [List.zipWith_cons_cons, List.zip_cons_cons, List.mem_cons] at hp
        rcases hp with rfl | hp
        · have h1 := hF (o, e) (by simp) w hw
          have h2 := hG (o, e') (by simp) w hw
          simp only at h1 h2 ⊢
          rw [h1, h2]; rfl
        · exact ih (fun p hp => hF p (by simp [hp])) (fun p hp => hG p (by simp [hp])) p hp w hw

/-- Without a CNOT of gadget `h` its ancilla keeps its error. -/
theorem untouched (h : Gadget) (c : List Op) : ∀ (F : List Fault) (f : Frame), AtCnots c F → (∀ p, .cnot h p ∉ c) →
    run c F f (.ancilla h) = f (.ancilla h) := by
  induction c with
  | nil => intro F f _ _; cases F <;> rfl
  | cons o c ih =>
    intro F f hF no
    cases F with
    | nil => rfl
    | cons e F =>
      rw [run, ih F _ (fun p hp => hF p (by simp [hp])) fun p hp => no p (List.mem_cons_of_mem _ hp)]
      apply Pauli.ext_part
      intro s
      cases o with
      | other v =>
        have := hF (.other v, e) (by simp) v rfl
        simp only at this
        rw [this, Op.act, hit_part, nofault, part_one]; simp
      | cnot g p =>
        have ne : h ≠ g := fun e => no p (by rw [e]; simp)
        rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne g g p)]
        simp [wire_ne, ne]

/-- The effect of one fault of type `s` at a CNOT, on the partner and perhaps also on the ancilla. -/
theorem single (s : Bool) (c1 c2 : List Op) (g : Gadget) (p : Partner) (d : Bool) :
    ∃ F : List Fault, F.length = (c1 ++ .cnot g p :: c2).length ∧ cost F ≤ 1 ∧ AtCnots (c1 ++ .cnot g p :: c2) F ∧
      (∀ w, (final (c1 ++ .cnot g p :: c2) F w).part (!s) = false) ∧
      ∀ w, Seen s w → (final (c1 ++ .cnot g p :: c2) F w).part s =
        (decide (w = p.wire g) ^^ (d && (g.isX == s) &&
          odd ((c2.filterMap (Op.of g)).countP fun q => decide (q.wire g = w)))) := by
  let e : Fault := (if d then one s else .one, one s)
  refine ⟨zeros c1 ++ e :: zeros c2, by simp [zeros_length], ?_, ?_, fun w => ?_, fun w hw => ?_⟩
  · have app (F G : List Fault) : cost (F ++ G) = cost F + cost G := List.countP_append
    rw [app, zeros_cost, cost_cons, zeros_cost]
    split <;> omega
  · intro q hq w hw
    rw [List.zip_append (zeros_length c1).symm, List.zip_cons_cons, List.mem_append, List.mem_cons] at hq
    rcases hq with hq | rfl | hq
    · exact at_zeros c1 q hq w hw
    · cases hw
    · exact at_zeros c2 q hq w hw
  · refine run_clean _ _ _ _ (fun e' he => ?_) (fun _ => part_one _) w
    have z : ∀ c, ∀ e ∈ zeros c, e.1.part (!s) = false ∧ e.2.part (!s) = false := by
      intro c e he
      obtain ⟨_, _, rfl⟩ := List.mem_map.mp he
      exact ⟨part_one _, part_one _⟩
    rcases List.mem_append.mp he with he | he
    · exact z _ _ he
    · rcases List.mem_cons.mp he with rfl | he
      · refine ⟨?_, ?_⟩ <;> simp only [e]
        · split
          · rw [one_part]; cases s <;> rfl
          · exact part_one _
        · rw [one_part]; cases s <;> rfl
      · exact z _ _ he
  · rw [final, run_append _ _ _ _ _ (zeros_length c1), run]
    have start : run c1 (zeros c1) (fun _ => .one) = fun _ => .one := funext fun w => final_zeros c1 w
    rw [start, run_zeros s c2 _ w hw]
    have act (v : Wire) : (Op.act e (fun _ => .one) (.cnot g p) v).part s =
        ((decide (v = .ancilla g) && d) ^^ decide (v = p.wire g)) := by
      rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne g g p)]
      simp only [part_one, e, one_part, decide_true]
      cases d <;> simp [one_part, part_one]
    have new := carry_add (s := s) (f := fun _ => .one) (f' := Op.act e (fun _ => .one) (.cnot g p)) c2 g d
      (fun k _ => by rw [act, part_one]; simp [wire_ne]) w
    rw [new, act, carry_one s c2 _ (fun _ _ => part_one s)]
    have : w ≠ .ancilla g := fun h => by rw [h] at hw; exact hw
    simp [this]

/-! ### All columns -/

theorem data_cnots (P : Plan) {L R : Nat} {g : Gadget} (on : g.On L R) {q : Qubit} (h : q ∈ g.face.qubits) :
    .data q ∈ P.cnots g := by
  by_cases big : ∃ a b, g.face = .octagon a b
  · obtain ⟨a, b, e⟩ := big
    rw [e] at h
    obtain ⟨k, hk, rfl⟩ := List.mem_map.mp h
    have : P.cnots g = (P.octagon g.round g.isX a b).steps.map fun
        | .d k => .data (vertex a b k)
        | .f i => .flag i := by
      unfold Plan.cnots
      split
      · rename_i h; rw [e] at h; cases h; rfl
      · rename_i h; exact absurd e (h _ _)
      · rename_i h _; exact absurd e (h _ _)
    rw [this]
    refine List.mem_map.mpr ⟨.d k, (P.octagon _ _ _ _).complete.mem_iff.mpr ?_, rfl⟩
    exact List.mem_append.mpr (.inl (List.mem_map.mpr ⟨k, hk, rfl⟩))
  · obtain ⟨w, x, y, z, cn, _, perm⟩ := four_cnots (P := P) on fun a b e => big ⟨a, b, e⟩
    have := perm.mem_iff.mpr h
    rw [cn]
    simp only [List.mem_cons, List.not_mem_nil, or_false] at this
    rcases this with rfl | rfl | rfl | rfl <;> simp

theorem locate {c : List Op} {g : Gadget} : ∀ {u : List Partner} {p : Partner} {v : List Partner},
    c.filterMap (Op.of g) = u ++ p :: v → ∃ c1 c2, c = c1 ++ .cnot g p :: c2 ∧ c2.filterMap (Op.of g) = v := by
  induction c with
  | nil => intro u p v h; simp at h
  | cons o c ih =>
    intro u p v h
    rw [List.filterMap_cons] at h
    cases e : o.of g with
    | none =>
      rw [e] at h
      obtain ⟨c1, c2, rfl, h2⟩ := ih h
      exact ⟨o :: c1, c2, rfl, h2⟩
    | some q =>
      rw [e] at h
      cases u with
      | cons r u =>
        rw [List.cons_append, List.cons.injEq] at h
        obtain ⟨c1, c2, rfl, h2⟩ := ih h.2
        exact ⟨o :: c1, c2, rfl, h2⟩
      | nil =>
        rw [List.nil_append, List.cons.injEq] at h
        refine ⟨[], c, ?_, h.2⟩
        cases o with
        | other w => cases e
        | cnot k q' =>
          simp only [Op.of] at e
          split at e
          · rename_i hk; cases e; rw [hk, h.1]; rfl
          · cases e

/-- It is enough that `c` contains the gadgets of one type in one round. -/
theorem realize {c : List Op} {P : Plan} {L R r : Nat} (hR : r < R) (s : Bool)
    (h : ∀ a : Face, a.On L → c.filterMap (Op.of ⟨r, s, a⟩) = P.cnots ⟨r, s, a⟩) (C : List Column)
    (valid : ∀ k ∈ C, k.Valid P L R s ∧ ∀ g, k.gadget = some g → g.round = r) :
    ∃ F : List Fault, F.length = c.length ∧ cost F ≤ C.length ∧ AtCnots c F ∧
      (∀ w, (final c F w).part (!s) = false) ∧ ∀ w, Seen s w → (final c F w).part s = xors (C.map (·.hits w)) := by
  induction C with
  | nil =>
    exact ⟨zeros c, zeros_length c, by simp [zeros_cost], at_zeros c, fun w => by rw [final_zeros, part_one],
      fun w _ => by rw [final_zeros, part_one]; rfl⟩
  | cons k C ih =>
    obtain ⟨F, f1, f2, f0, f3, f4⟩ := ih fun k hk => valid k (List.mem_cons_of_mem _ hk)
    suffices ∃ G : List Fault, G.length = c.length ∧ cost G ≤ 1 ∧ AtCnots c G ∧ (∀ w, (final c G w).part (!s) = false) ∧
        ∀ w, Seen s w → (final c G w).part s = k.hits w by
      obtain ⟨G, g1, g2, g0, g3, g4⟩ := this
      have mul (w : Wire) : final c (List.zipWith Fault.mul G F) w = (final c G w).mul (final c F w) := by
        have : (fun _ => Pauli.one : Frame) = Frame.mul (fun _ => .one) (fun _ => .one) := rfl
        rw [final, this, run_mul c G F _ _ g1 f1]; rfl
      refine ⟨List.zipWith Fault.mul G F, by simp [g1, f1], ?_, at_mul g0 f0, fun w => ?_, fun w hw => ?_⟩
      · have := cost_mul G F
        rw [List.length_cons]; omega
      · rw [mul, part_mul, g3, f3]; rfl
      · rw [mul, part_mul, g4 w hw, f4 w hw]; rfl
    have planned (g : Gadget) (on : g.On L R) (t : g.isX = s) (hr : g.round = r) : c.filterMap (Op.of g) = P.cnots g := by
      obtain ⟨r', x, a⟩ := g
      simp only at t hr; subst t hr
      exact h a on.2
    have at' (g : Gadget) (p : Partner) (on : g.On L R) (t : g.isX = s) (hr : g.round = r) (m : p ∈ P.cnots g) :
        ∃ c1 c2, c = c1 ++ .cnot g p :: c2 := by
      obtain ⟨u, v, e⟩ := List.append_of_mem m
      obtain ⟨c1, c2, h1, _⟩ := locate ((planned g on t hr).trans e)
      exact ⟨c1, c2, h1⟩
    obtain ⟨v, vr⟩ := valid k (by simp)
    cases k with
    | data q =>
      obtain ⟨a, ha, hq⟩ := v
      have on : Gadget.On L R ⟨r, s, a⟩ := ⟨hR, ha⟩
      obtain ⟨c1, c2, rfl⟩ := at' ⟨r, s, a⟩ (.data q) on rfl rfl (data_cnots P on hq)
      obtain ⟨F, a1, a2, a0, a3, a4⟩ := single s c1 c2 ⟨r, s, a⟩ (.data q) false
      exact ⟨F, a1, a2, a0, a3, fun w hw => by rw [a4 w hw]; simp [Column.hits, Partner.wire]⟩
    | flag g i =>
      obtain ⟨c1, c2, rfl⟩ := at' g (.flag i) v.1 v.2.1 (vr g rfl) v.2.2
      obtain ⟨F, a1, a2, a0, a3, a4⟩ := single s c1 c2 g (.flag i) false
      exact ⟨F, a1, a2, a0, a3, fun w hw => by rw [a4 w hw]; simp [Column.hits, Partner.wire]⟩
    | ancilla g ps =>
      cases ps with
      | nil =>
        exact ⟨zeros c, zeros_length c, by simp [zeros_cost], at_zeros c, fun w => by rw [final_zeros, part_one],
          fun w _ => by rw [final_zeros, part_one]; simp [Column.hits, odd]⟩
      | cons p ps =>
        obtain ⟨u, e⟩ := v.2.2
        obtain ⟨c1, c2, rfl, e2⟩ := locate ((planned g v.1 v.2.1 (vr g rfl)).trans e.symm)
        obtain ⟨F, a1, a2, a0, a3, a4⟩ := single s c1 c2 g p true
        refine ⟨F, a1, a2, a0, a3, fun w hw => ?_⟩
        rw [a4 w hw, e2, v.2.1, Column.hits, List.countP_cons, odd_add]
        have : decide (w = p.wire g) = decide (p.wire g = w) := decide_eq_decide.mpr eq_comm
        rw [this]
        cases decide (p.wire g = w) <;> cases odd (ps.countP _) <;> simp [odd]

end Spec
