import Spec

/-!
# Every fault acts like one column

Fix a type of error (`s = true`: X errors).  Up to effects that nobody observes, a set of faults acts on the data qubits
and on the flags of the gadgets of the same type like a list of at most as many columns: an error on a data qubit, a flipped
flag, or an error on an ancilla before one of its CNOTs.  The interleaving of the gadgets does not matter.
-/
set_option autoImplicit false
namespace Spec

theorem part_mul (p q : Pauli) (s : Bool) : (p.mul q).part s = (p.part s ^^ q.part s) := by cases s <;> rfl
theorem part_one (s : Bool) : Pauli.one.part s = false := by cases s <;> rfl

def xors (l : List Bool) : Bool := l.foldr xor false

@[simp] theorem xors_nil : xors [] = false := rfl
@[simp] theorem xors_cons (a : Bool) (l : List Bool) : xors (a :: l) = (a ^^ xors l) := rfl
@[simp] theorem xors_append (l m : List Bool) : xors (l ++ m) = (xors l ^^ xors m) := by
  induction l with
  | nil => simp
  | cons a l ih => simp [ih]

theorem xors_perm {l m : List Bool} (h : l.Perm m) : xors l = xors m :=
  h.foldr_eq' (f := xor) (fun x _ y _ => Bool.xor_left_comm y x) false

theorem xors_false {l : List Bool} (h : ∀ b ∈ l, b = false) : xors l = false := by
  induction l with
  | nil => rfl
  | cons a l ih => rw [xors_cons, h a (by simp), ih fun b hb => h b (List.mem_cons_of_mem _ hb)]; rfl

/-- Parity is linear in the bit attached to each item. -/
theorem xors_add {α : Type} (l : List α) (a b : α → Bool) :
    xors (l.map fun i => a i ^^ b i) = (xors (l.map a) ^^ xors (l.map b)) := by
  induction l with
  | nil => rfl
  | cons i l ih => simp [ih, Bool.xor_left_comm]

theorem xors_and {α : Type} (l : List α) (b : Bool) (a : α → Bool) :
    xors (l.map fun i => b && a i) = (b && xors (l.map a)) := by
  cases b
  · exact xors_false (by simp)
  · simp

theorem odd_succ (n : Nat) : odd (n+1) = !odd n := by
  apply Bool.eq_iff_iff.mpr
  simp [odd]
  omega

theorem odd_add (m n : Nat) : odd (m+n) = (odd m ^^ odd n) := by
  induction m with
  | zero => simp [odd]
  | succ m ih => rw [Nat.succ_add, odd_succ, odd_succ, ih, Bool.not_xor]

theorem odd_countP {α : Type} (p : α → Bool) (l : List α) : odd (l.countP p) = xors (l.map p) := by
  induction l with
  | nil => rfl
  | cons a l ih =>
    rw [List.countP_cons, odd_add, ih, List.map_cons, xors_cons]
    cases p a <;> simp [odd]

/-- The columns that can come from the circuit `c`. -/
def Column.From (s : Bool) (c : List Op) : Column → Prop
  | .data q => .other (.data q) ∈ c ∨ ∃ g, .cnot g (.data q) ∈ c
  | .ancilla g ps => g.isX = s ∧ ps <:+ c.filterMap (Op.of g)
  | .flag g _ => g.isX = s

theorem Column.From.tail {s : Bool} {o : Op} {c : List Op} {k : Column} (h : k.From s c) : k.From s (o :: c) := by
  cases k with
  | data q =>
    rcases h with h | ⟨g, h⟩
    · exact .inl (List.mem_cons_of_mem _ h)
    · exact .inr ⟨g, List.mem_cons_of_mem _ h⟩
  | flag g i => exact h
  | ancilla g ps =>
    refine ⟨h.1, h.2.trans ?_⟩
    rw [List.filterMap_cons]
    cases o.of g with
    | none => exact List.suffix_refl _
    | some p => exact List.suffix_cons _ _

/-- The wires that are observed for errors of type `s`. -/
def Seen (s : Bool) : Wire → Prop
  | .data _ => True
  | .flag g _ => g.isX = s
  | .ancilla _ => False

/-- What the errors on the ancillas add to wire `w` during a faultless circuit. -/
def carry (s : Bool) (c : List Op) (f : Frame) (w : Wire) : Bool :=
  xors (c.map fun
    | .cnot g p => (g.isX == s) && decide (p.wire g = w) && (f (.ancilla g)).part s
    | .other _ => false)

theorem carry_clean (s : Bool) (c : List Op) (f : Frame)
    (h : ∀ g p, .cnot g p ∈ c → g.isX = s → (f (.ancilla g)).part s = false)
    (w : Wire) : carry s c f w = false := by
  apply xors_false
  intro b hb
  obtain ⟨o, ho, rfl⟩ := List.mem_map.mp hb
  cases o with
  | other v => rfl
  | cnot g p => by_cases e : g.isX = s <;> simp [e, h g p ho, Bool.beq_eq_decide_eq]

theorem carry_one (s : Bool) (c : List Op) (f : Frame) (h : ∀ g : Gadget, g.isX = s → (f (.ancilla g)).part s = false)
    (w : Wire) : carry s c f w = false := carry_clean s c f (fun g _ _ => h g) w

theorem carry_add {s : Bool} (c : List Op) {f f' : Frame} (g : Gadget) (d : Bool)
    (h : ∀ k : Gadget, k.isX = s → (f' (.ancilla k)).part s = ((f (.ancilla k)).part s ^^ (decide (k = g) && d))) (w : Wire) :
    carry s c f' w = (carry s c f w ^^ (d && (g.isX == s) &&
      odd ((c.filterMap (Op.of g)).countP fun p => decide (p.wire g = w)))) := by
  induction c with
  | nil => simp [carry, odd]
  | cons o c ih =>
    unfold carry at ih ⊢
    rw [List.map_cons, xors_cons, ih, List.map_cons, xors_cons, List.filterMap_cons]
    cases o with
    | other v => simp [Op.of]
    | cnot k p =>
      by_cases own : k.isX = s
      · simp only [h k own]
        by_cases same : k = g
        · subst g
          simp [Op.of, own, odd_countP, Bool.and_xor_distrib_left, Bool.and_comm,
            Bool.xor_left_comm, Bool.xor_comm]
        · simp [Op.of, same]
      · by_cases same : k = g
        · subst g; simp [Op.of, Bool.beq_eq_decide_eq, own]
        · simp [Op.of, Bool.beq_eq_decide_eq, same, own]

theorem hit_part (v w : Wire) (e : Pauli) (f : Frame) (s : Bool) :
    (hit v e f w).part s = ((decide (w = v) && e.part s) ^^ (f w).part s) := by
  unfold hit
  by_cases h : w = v
  · simp [h, part_mul]
  · simp [h]

/-- The CNOT of a gadget of type `t`, seen by errors of type `s`: from the ancilla to the partner if the types agree, and
from the partner to the ancilla otherwise. -/
theorem copy_part (t s : Bool) (a v w : Wire) (h : a ≠ v) (f : Frame) :
    ((if t then copy a v f else copy v a f) w).part s =
      ((f w).part s ^^ (if t = s then decide (w = v) && (f a).part s else decide (w = a) && (f v).part s)) := by
  have h' := Ne.symm h
  cases t <;> cases s <;> by_cases e1 : w = a <;> by_cases e2 : w = v <;>
    simp_all [copy, Pauli.part]

theorem wire_ne (g h : Gadget) (p : Partner) : Wire.ancilla h ≠ p.wire g := by cases p <;> simp [Partner.wire]

theorem cost_cons (e : Fault) (F : List Fault) :
    cost (e :: F) = cost F + if e ≠ (.one, .one) then 1 else 0 := by
  simp [cost, List.countP_cons]

/-- A CNOT fault adds the partner error and the remaining ancilla suffix. -/
theorem cnot_output (s : Bool) (c : List Op) (e : Fault) (f : Frame)
    (g : Gadget) (p : Partner) (w : Wire) (hw : Seen s w) :
    let next := Op.act e f (.cnot g p)
    ((next w).part s ^^ carry s c next w) =
      (((f w).part s ^^ carry s (.cnot g p :: c) f w) ^^
        ((decide (w = p.wire g) && e.2.part s) ^^
          (e.1.part s && (g.isX == s) && (Column.ancilla g (c.filterMap (Op.of g))).hits w))) := by
  have ne : w ≠ .ancilla g := fun eq => by rw [eq] at hw; exact hw
  have new := carry_add (s := s) (f := f) (f' := Op.act e f (.cnot g p)) c g (e.1.part s)
    (fun k hk => by
      rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne g g p)]
      by_cases eq : k = g
      · subst g; simp [wire_ne, hk, Bool.xor_comm]
      · simp [wire_ne, eq]) w
  dsimp only
  rw [new, Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne g g p)]
  by_cases own : g.isX = s <;>
    simp [carry, Bool.beq_eq_decide_eq, ne, own, Column.hits, eq_comm (a := w), Bool.xor_left_comm, Bool.xor_comm]

/-- Track the originating CNOT as well as the suffix it contributes. -/
def Column.Drawn : Column → Op → Prop
  | .data q, .cnot _ p => p = .data q
  | .flag h i, .cnot g p => g = h ∧ p = .flag i
  | .ancilla h _, .cnot g _ => g = h
  | _, .other _ => True

/-- An observed wire gives one column. An unobserved wire gives none. -/
private theorem point (s : Bool) (o : Op) (c : List Op) (v : Wire) (b : Bool)
    (e : Fault) (pay : b = true → e ≠ (.one, .one))
    (data : ∀ q, v = .data q → (Column.data q).From s (o :: c) ∧ (Column.data q).Drawn o)
    (flag : ∀ g i, v = .flag g i → (Column.flag g i).Drawn o) :
    ∃ D : List Column, D.length ≤ (if e ≠ (.one, .one) then 1 else 0) ∧
      (∀ k ∈ D, k.From s (o :: c) ∧ k.Drawn o) ∧
      ∀ w, Seen s w → xors (D.map (·.hits w)) = (decide (w = v) && b) := by
  by_cases active : Seen s v ∧ b = true
  · obtain ⟨seen, rfl⟩ := active
    have ne := pay rfl
    cases v with
    | ancilla g => cases seen
    | data q => exact ⟨[.data q], by simp [ne], by simpa using data q rfl, fun _ _ => by simp [Column.hits]⟩
    | flag g i => exact ⟨[.flag g i], by simp [ne], by simpa using And.intro seen (flag g i rfl),
        fun _ _ => by simp [Column.hits]⟩
  · refine ⟨[], by simp, by simp, fun w hw => ?_⟩
    by_cases eq : w = v
    · subst v; simp [Bool.eq_false_iff.mpr fun hit => active ⟨hw, hit⟩]
    · simp [eq]

/-- Every gate contributes at most one column. The two simultaneous
CNOT hits use the same ancilla suffix, starting one step earlier. -/
private theorem step_columns (s : Bool) (o : Op) (c : List Op) (e : Fault) (f : Frame) :
    ∃ D : List Column, D.length ≤ (if e ≠ (.one, .one) then 1 else 0) ∧
      (∀ k ∈ D, k.From s (o :: c) ∧ k.Drawn o) ∧
      ∀ w, Seen s w → ((o.act e f w).part s ^^ carry s c (o.act e f) w) =
        (((f w).part s ^^ carry s (o :: c) f w) ^^ xors (D.map (·.hits w))) := by
  have left (bit : e.1.part s = true) : e ≠ (.one, .one) := fun h => by simp [h, part_one] at bit
  have right (bit : e.2.part s = true) : e ≠ (.one, .one) := fun h => by simp [h, part_one] at bit
  cases o with
  | other v =>
    have act (w) : (Op.act e f (.other v) w).part s = ((decide (w = v) && e.1.part s) ^^ (f w).part s) :=
      hit_part v w e.1 f s
    by_cases own : ∃ g, v = .ancilla g ∧ g.isX = s ∧ e.1.part s = true
    · obtain ⟨g, rfl, t, bit⟩ := own
      have ne := left bit
      refine ⟨[.ancilla g (c.filterMap (Op.of g))], by simp [ne], by simp [Column.From, Column.Drawn, t, Op.of],
        fun w hw => ?_⟩
      have new := carry_add (s := s) (f := f) (f' := Op.act e f (.other (.ancilla g))) c g true
        (fun k _ => by rw [act, bit, Bool.xor_comm]; simp) w
      have : w ≠ .ancilla g := fun h => by rw [h] at hw; exact hw
      rw [act, new]
      simp [carry, this, t, Column.hits]
    · obtain ⟨D, d1, d2, effect⟩ := point s (.other v) c v (e.1.part s) e left
        (fun q eq => by simp [Column.From, Column.Drawn, eq]) (fun _ _ _ => trivial)
      refine ⟨D, d1, d2, fun w hw => ?_⟩
      have stable (k : Gadget) (t : k.isX = s) : (Op.act e f (.other v) (.ancilla k)).part s =
          (f (.ancilla k)).part s := by
        rw [act]
        by_cases h : v = .ancilla k
        · simp [Bool.eq_false_iff.mpr fun hit => own ⟨k,h,t,hit⟩]
        · simp [Ne.symm h]
      have same : carry s c (Op.act e f (.other v)) w = carry s c f w := by
        refine congrArg xors (List.map_congr_left fun o _ => ?_)
        cases o with
        | other _ => rfl
        | cnot k p => by_cases t : k.isX = s <;> simp [Bool.beq_eq_decide_eq, t, stable]
      rw [act, same, effect w hw]
      simp [carry, Bool.xor_comm]
  | cnot g p =>
    by_cases own : e.1.part s = true ∧ g.isX = s
    · obtain ⟨bit, t⟩ := own
      have ne := left bit
      let ps := c.filterMap (Op.of g)
      let tail := if e.2.part s then p :: ps else ps
      refine ⟨[.ancilla g tail], by simp [ne], ?_, fun w hw => ?_⟩
      · simp only [List.forall_mem_singleton, Column.From, Column.Drawn, t, true_and, and_true, List.filterMap_cons,
          Op.of, if_true]
        unfold tail
        split
        · exact List.suffix_refl _
        · exact List.suffix_cons _ _
      · rw [cnot_output s c e f g p w hw]
        cases hp : e.2.part s <;> simp [Column.hits, t, bit, tail, hp, odd_countP, ps, eq_comm (a := w)]
    · obtain ⟨D, d1, d2, effect⟩ := point s (.cnot g p) c (p.wire g) (e.2.part s) e right
        (fun q eq => by cases p <;> simp [Partner.wire] at eq; simp [Column.From, Column.Drawn, eq])
        (fun h i eq => by cases p <;> simp [Partner.wire] at eq; simpa [Column.Drawn] using eq)
      refine ⟨D, d1, d2, fun w hw => ?_⟩
      have off : (e.1.part s && (g.isX == s)) = false := Bool.eq_false_iff.mpr (by simpa using own)
      rw [cnot_output s c e f g p w hw, effect w hw, off]
      simp

/-- Each column has a paid location, even when several gadgets are interleaved. -/
theorem sourced_columns (s : Bool) (c : List Op) : ∀ (F : List Fault) (f : Frame), F.length = c.length →
    ∃ C : List Column, C.length ≤ cost F ∧
      (∀ k ∈ C, k.From s c ∧ ∃ a ∈ c.zip F, a.2 ≠ (.one,.one) ∧ k.Drawn a.1) ∧
      ∀ w, Seen s w → (run c F f w).part s = (((f w).part s ^^ carry s c f w) ^^ xors (C.map (·.hits w))) := by
  induction c with
  | nil => exact fun F _ _ => ⟨[], by simp, by simp, fun w _ => by cases F <;> simp [run, carry]⟩
  | cons o c ih =>
    intro F f len
    cases F with
    | nil => simp at len
    | cons e F =>
      obtain ⟨C, h1, h2, h3⟩ := ih F (o.act e f) (Nat.succ.inj len)
      obtain ⟨D, d1, d2, d3⟩ := step_columns s o c e f
      refine ⟨D ++ C, ?_, ?_, fun w hw => ?_⟩
      · rw [List.length_append, cost_cons]; omega
      · intro k hk
        rcases List.mem_append.mp hk with hk | hk
        · have ne : e ≠ (.one,.one) := by
            have := List.length_pos_of_mem hk
            split at d1 <;> first | assumption | omega
          exact ⟨(d2 k hk).1, (o,e), by simp, ne, (d2 k hk).2⟩
        · obtain ⟨ok, a, ha, ne, origin⟩ := h2 k hk
          exact ⟨ok.tail, a, by simp [ha], ne, origin⟩
      · rw [run, h3 w hw, d3 w hw, List.map_append, xors_append, Bool.xor_assoc]

/-- **Faults are columns.** -/
theorem columns (s : Bool) (c : List Op) : ∀ (F : List Fault) (f : Frame), F.length = c.length →
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.From s c) ∧
      ∀ w, Seen s w → (run c F f w).part s = (((f w).part s ^^ carry s c f w) ^^ xors (C.map (·.hits w))) := by
  intro F f len
  obtain ⟨C, cost, from', out⟩ := sourced_columns s c F f len
  exact ⟨C, cost, fun k hk => (from' k hk).1, out⟩

theorem final_sourced_columns (s : Bool) (c : List Op) (F : List Fault) (len : F.length = c.length) :
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.From s c ∧ ∃ a ∈ c.zip F, a.2 ≠ (.one,.one) ∧ k.Drawn a.1) ∧
      ∀ w, Seen s w → (final c F w).part s = xors (C.map (·.hits w)) := by
  obtain ⟨C, h1, h2, h3⟩ := sourced_columns s c F (fun _ => .one) len
  refine ⟨C, h1, h2, fun w hw => ?_⟩
  rw [final, h3 w hw, carry_one s c _ (fun _ _ => part_one s), part_one]
  simp

/-- Faults in a circuit that starts without error. -/
theorem final_columns (s : Bool) (c : List Op) (F : List Fault) (len : F.length = c.length) :
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.From s c) ∧
      ∀ w, Seen s w → (final c F w).part s = xors (C.map (·.hits w)) := by
  obtain ⟨C, h1, h2, h3⟩ := final_sourced_columns s c F len
  exact ⟨C, h1, fun k hk => (h2 k hk).1, h3⟩

end Spec
