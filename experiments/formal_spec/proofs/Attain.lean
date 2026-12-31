import Bound

/-!
# Every set of columns is a set of faults of the circuit

Together with the lower bound this gives the distance of one round exactly.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points Move Mask Pays orient boundary)

theorem Pauli.ext_part {p q : Pauli} (h : ∀ s, p.part s = q.part s) : p = q :=
  congr (congrArg Pauli.mk (h true)) (h false)

def Frame.mul (f f' : Frame) : Frame := fun w => (f w).mul (f' w)
def Fault.mul (e e' : Fault) : Fault := (e.1.mul e'.1, e.2.mul e'.2)
def nofault : Fault := (.one, .one)

theorem act_mul (o : Op) (e e' : Fault) (f f' : Frame) :
    o.act (e.mul e') (f.mul f') = (o.act e f).mul (o.act e' f') := by
  funext w
  apply Pauli.ext_part
  intro s
  cases o with
  | other v =>
    simp only [Op.act, hit_part, Frame.mul, Fault.mul, part_mul, Bool.and_xor_distrib_left,
      Bool.xor_assoc, Bool.xor_left_comm]
  | cnot g p =>
    by_cases t : g.isX = s <;>
      simp only [Op.act, hit_part, copy_part _ _ _ _ _ (wire_ne g g p), t, if_true, if_false,
        Frame.mul, Fault.mul, part_mul, Bool.and_xor_distrib_left,
        Bool.xor_assoc, Bool.xor_left_comm]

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
      by_cases both : e = (.one,.one) ∧ e' = (.one,.one)
      · obtain ⟨rfl,rfl⟩ := both
        exact this
      · rcases Decidable.not_and_iff_not_or_not.mp both with h | h <;>
          rw [if_pos h] <;> split <;> split <;> omega

/-! ### Circuits without faults -/

def zeros (c : List Op) : List Fault := c.map fun _ => nofault

theorem zeros_length (c : List Op) : (zeros c).length = c.length := by simp [zeros]

theorem zeros_cost (c : List Op) : cost (zeros c) = 0 := by
  simp [cost, zeros, List.countP_map, Function.comp_def, nofault]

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

theorem mem_zeros {c : List Op} {e : Fault} (he : e ∈ zeros c) : e = nofault := by
  obtain ⟨_, _, eq⟩ := List.mem_map.mp he
  exact eq.symm

theorem at_zeros (c : List Op) : AtCnots c (zeros c) := fun _ ha _ _ => mem_zeros (List.of_mem_zip ha).2

/-- Combining faults can only shrink their joint support. -/
theorem faults_mul {c : List Op} {F G : List Fault} {P : Op → Prop}
    (hF : ∀ a ∈ c.zip F, a.2 ≠ nofault → P a.1) (hG : ∀ a ∈ c.zip G, a.2 ≠ nofault → P a.1) :
    ∀ a ∈ c.zip (List.zipWith Fault.mul F G), a.2 ≠ nofault → P a.1 := by
  induction c generalizing F G with
  | nil => simp
  | cons o c ih =>
    match F, G with
    | [], _ | _, [] => simp
    | e :: F, e' :: G =>
      simp only [List.zipWith_cons_cons, List.zip_cons_cons, List.forall_mem_cons] at hF hG ⊢
      refine ⟨fun ne => ?_, ih hF.2 hG.2⟩
      by_cases a : e = nofault
      · exact hG.1 fun b => ne (by rw [a, b]; rfl)
      · exact hF.1 a

theorem at_mul {c : List Op} {F G : List Fault} (hF : AtCnots c F) (hG : AtCnots c G) :
    AtCnots c (List.zipWith Fault.mul F G) := by
  intro a ha w hw
  apply Classical.byContradiction
  exact fun ne => faults_mul (P := fun o => o ≠ .other w) (fun b hb ne h => ne (hF b hb w h))
    (fun b hb ne h => ne (hG b hb w h)) a ha ne hw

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
        have idle : e = nofault := hF (.other v, e) (by simp) v rfl
        simp [idle, Op.act, hit_part, nofault, part_one]
      | cnot g p =>
        have ne : h ≠ g := fun e => no p (by rw [e]; simp)
        rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne g g p)]
        simp [wire_ne, ne]

/-- The effect of one fault of type `s` at a CNOT, on the partner and perhaps also on the ancilla. -/
theorem single_here (s : Bool) (c1 c2 : List Op) (g : Gadget) (p : Partner) (d : Bool) :
    ∃ F : List Fault, F.length = (c1 ++ .cnot g p :: c2).length ∧ cost F ≤ 1 ∧
      (∀ a ∈ (c1 ++ .cnot g p :: c2).zip F, a.2 ≠ nofault → ∃ t, a.1 = .cnot g t) ∧
      (∀ w, (final (c1 ++ .cnot g p :: c2) F w).part (!s) = false) ∧
      ∀ w, Seen s w → (final (c1 ++ .cnot g p :: c2) F w).part s =
        (decide (w = p.wire g) ^^ (d && (g.isX == s) &&
          odd ((c2.filterMap (Op.of g)).countP fun q => decide (q.wire g = w)))) := by
  let e : Fault := (if d then one s else .one, one s)
  refine ⟨zeros c1 ++ e :: zeros c2, by simp [zeros_length], ?_, ?_, fun w => ?_, fun w hw => ?_⟩
  · have app (F G : List Fault) : cost (F ++ G) = cost F + cost G := List.countP_append
    rw [app, zeros_cost, cost_cons, zeros_cost]
    split <;> omega
  · intro q hq ne
    rw [List.zip_append (zeros_length c1).symm, List.zip_cons_cons, List.mem_append, List.mem_cons] at hq
    rcases hq with hq | rfl | hq
    · exact False.elim (ne (mem_zeros (List.of_mem_zip hq).2))
    · exact ⟨p, rfl⟩
    · exact False.elim (ne (mem_zeros (List.of_mem_zip hq).2))
  · refine run_clean _ _ _ _ (fun e' he => ?_) (fun _ => part_one _) w
    simp only [List.mem_append, List.mem_cons, zeros, List.mem_map] at he
    rcases he with ⟨_, _, rfl⟩ | rfl | ⟨_, _, rfl⟩ <;> simp [e, nofault, one_part, part_one]
    cases d <;> simp [one_part, part_one]
  · rw [final, run_append _ _ _ _ _ (zeros_length c1), run]
    have start : run c1 (zeros c1) (fun _ => .one) = fun _ => .one := funext fun w => final_zeros c1 w
    rw [start, run_zeros s c2 _ w hw, cnot_output s c2 e _ g p w hw,
      carry_one s _ _ (fun _ _ => part_one s), part_one]
    cases d <;> simp [e, Column.hits, one_part, part_one]

theorem single (s : Bool) (c1 c2 : List Op) (g : Gadget) (p : Partner) (d : Bool) :
    ∃ F : List Fault, F.length = (c1 ++ .cnot g p :: c2).length ∧ cost F ≤ 1 ∧ AtCnots (c1 ++ .cnot g p :: c2) F ∧
      (∀ w, (final (c1 ++ .cnot g p :: c2) F w).part (!s) = false) ∧
      ∀ w, Seen s w → (final (c1 ++ .cnot g p :: c2) F w).part s =
        (decide (w = p.wire g) ^^ (d && (g.isX == s) &&
          odd ((c2.filterMap (Op.of g)).countP fun q => decide (q.wire g = w)))) := by
  obtain ⟨F, len, cost, atg, clean, hit⟩ := single_here s c1 c2 g p d
  refine ⟨F, len, cost, fun a ha w hw => ?_, clean, hit⟩
  exact Classical.byContradiction fun ne => by simpa [hw] using atg a ha ne

/-! ### All columns -/

/-- Forgetting order leaves the data exactly once and the flags twice.
This one permutation gives both membership and parity. -/
theorem cnots_perm (P : Plan) {L R : Nat} {g : Gadget} (on : g.On L R) :
    ∃ flags : List Nat, (P.cnots g).Perm (g.face.qubits.map .data ++ (flags ++ flags).map .flag) := by
  by_cases big : ∃ a b, g.face = .octagon a b
  · obtain ⟨a, b, e⟩ := big
    let S := P.octagon g.round g.isX a b
    refine ⟨List.range S.flags, ?_⟩
    unfold Plan.cnots
    rw [e]
    simpa only [S, List.map_append, List.map_map, Function.comp_def, Face.qubits] using
      S.complete.map (fun
        | .d k => Partner.data (vertex a b k)
        | .f i => .flag i)
  · obtain ⟨w, x, y, z, cn, _, perm⟩ := four_cnots (P := P) on fun a b e => big ⟨a, b, e⟩
    refine ⟨[0], List.Perm.trans ?_ ((perm.map Partner.data).append_right _)⟩
    rw [cn, List.perm_iff_count]
    intro p
    simp [List.count_cons, Nat.add_left_comm, Nat.add_comm]

theorem data_cnots (P : Plan) {L R : Nat} {g : Gadget} (on : g.On L R) {q : Qubit} (h : q ∈ g.face.qubits) :
    .data q ∈ P.cnots g := by
  obtain ⟨_, perm⟩ := cnots_perm P on
  exact perm.mem_iff.mpr (List.mem_append_left _ (List.mem_map_of_mem h))

theorem locate {c : List Op} {g : Gadget} : ∀ {u : List Partner} {p : Partner} {v : List Partner},
    c.filterMap (Op.of g) = u ++ p :: v → ∃ c1 c2, c = c1 ++ .cnot g p :: c2 ∧ c2.filterMap (Op.of g) = v := by
  intro u p v eq
  obtain ⟨l, r, rfl, _, rest⟩ := List.filterMap_eq_append_iff.mp eq
  obtain ⟨s, o, t, rfl, _, found, tail⟩ := List.filterMap_eq_cons_iff.mp rest
  refine ⟨l ++ s, t, ?_, tail⟩
  cases o with
  | other w => cases found
  | cnot h q =>
    simp [Op.of] at found
    simp [found.1, found.2]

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
      have mul (w : Wire) : final c (List.zipWith Fault.mul G F) w = (final c G w).mul (final c F w) :=
        congrFun (run_mul c G F (fun _ => .one) (fun _ => .one) g1 f1) w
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
      rw [← planned g on t hr] at m
      exact List.append_of_mem (mem_partners.mp m)
    obtain ⟨v, vr⟩ := valid k (by simp)
    cases k with
    | data q =>
      obtain ⟨a, ha, hq⟩ := v
      have on : Gadget.On L R ⟨r, s, a⟩ := ⟨hR, ha⟩
      obtain ⟨c1, c2, rfl⟩ := at' ⟨r, s, a⟩ (.data q) on rfl rfl (data_cnots P on hq)
      simpa [Column.hits, Partner.wire] using single s c1 c2 ⟨r, s, a⟩ (.data q) false
    | flag g i =>
      obtain ⟨c1, c2, rfl⟩ := at' g (.flag i) v.1 v.2.1 (vr g rfl) v.2.2
      simpa [Column.hits, Partner.wire] using single s c1 c2 g (.flag i) false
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
        simp [a4 w hw, e2, v.2.1, Column.hits, odd_countP, eq_comm (a := w)]

end Spec
