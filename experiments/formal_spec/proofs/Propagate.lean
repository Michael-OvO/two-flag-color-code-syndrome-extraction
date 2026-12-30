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

theorem xors_perm {l m : List Bool} (h : l.Perm m) : xors l = xors m := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp [ih]
  | swap a b _ => simp only [xors_cons]; cases a <;> cases b <;> simp
  | trans _ _ h1 h2 => exact h1.trans h2

theorem xors_false {l : List Bool} (h : ∀ b ∈ l, b = false) : xors l = false := by
  induction l with
  | nil => rfl
  | cons a l ih => rw [xors_cons, h a (by simp), ih fun b hb => h b (List.mem_cons_of_mem _ hb)]; rfl

theorem odd_succ (n : Nat) : odd (n+1) = !odd n := by
  unfold odd
  rcases Nat.mod_two_eq_zero_or_one n with h | h
  · rw [h, show (n+1) % 2 = 1 by omega]; rfl
  · rw [h, show (n+1) % 2 = 0 by omega]; rfl

theorem odd_add (m n : Nat) : odd (m+n) = (odd m ^^ odd n) := by
  induction m with
  | zero => simp [odd]
  | succ m ih => rw [Nat.succ_add, odd_succ, odd_succ, ih]; cases odd m <;> cases odd n <;> rfl

theorem odd_countP {α : Type} (p : α → Bool) (l : List α) : odd (l.countP p) = xors (l.map p) := by
  induction l with
  | nil => rfl
  | cons a l ih =>
    rw [List.countP_cons, odd_add, ih, List.map_cons, xors_cons]
    cases p a <;> cases xors (l.map p) <;> rfl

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

theorem carry_one (s : Bool) (c : List Op) (f : Frame) (h : ∀ g : Gadget, g.isX = s → (f (.ancilla g)).part s = false)
    (w : Wire) : carry s c f w = false := by
  apply xors_false
  intro b hb
  obtain ⟨o, _, rfl⟩ := List.mem_map.mp hb
  cases o with
  | other v => rfl
  | cnot g p => by_cases e : g.isX = s <;> simp [e, h]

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
      by_cases e : k = g
      · subst e
        simp only [Op.of, if_true, List.countP_cons, odd_add]
        by_cases t : k.isX = s
        · rw [h k t]
          simp only [t, beq_self_eq_true, Bool.true_and, Bool.and_true, decide_true]
          generalize xors _ = u
          generalize odd _ = v
          generalize (f (.ancilla k)).part s = a
          cases decide (p.wire k = w) <;> cases u <;> cases v <;> cases a <;> cases d <;> rfl
        · have t : (k.isX == s) = false := beq_eq_false_iff_ne.mpr t
          simp [t]
      · simp only [Op.of, e, if_false]
        by_cases t : k.isX = s
        · rw [h k t]; simp [e]
        · have t : (k.isX == s) = false := beq_eq_false_iff_ne.mpr t
          simp [t]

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

/-- **Faults are columns.** -/
theorem columns (s : Bool) (c : List Op) : ∀ (F : List Fault) (f : Frame), F.length = c.length →
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.From s c) ∧
      ∀ w, Seen s w → (run c F f w).part s = (((f w).part s ^^ carry s c f w) ^^ xors (C.map (·.hits w))) := by
  induction c with
  | nil =>
    intro F f _
    exact ⟨[], by simp, by simp, fun w _ => by cases F <;> simp [run, carry]⟩
  | cons o c ih =>
    intro F f len
    cases F with
    | nil => simp at len
    | cons e F =>
    obtain ⟨C, h1, h2, h3⟩ := ih F (o.act e f) (by simpa using len)
    -- it is enough to find the column of the first fault
    suffices ∃ D : List Column, D.length ≤ (if e ≠ (.one, .one) then 1 else 0) ∧ (∀ k ∈ D, k.From s (o :: c)) ∧
        ∀ w, Seen s w → ((o.act e f w).part s ^^ carry s c (o.act e f) w) =
          (((f w).part s ^^ carry s (o :: c) f w) ^^ xors (D.map (·.hits w))) by
      obtain ⟨D, d1, d2, d3⟩ := this
      refine ⟨D ++ C, ?_, ?_, fun w hw => ?_⟩
      · rw [List.length_append, cost_cons]; omega
      · intro k hk
        rcases List.mem_append.mp hk with hk | hk
        · exact d2 k hk
        · exact (h2 k hk).tail
      · rw [run, h3 w hw, d3 w hw, List.map_append, xors_append, Bool.xor_assoc]
    cases o with
    | other v =>
      have act (w : Wire) : (Op.act e f (.other v) w).part s = ((decide (w = v) && e.1.part s) ^^ (f w).part s) :=
        hit_part v w e.1 f s
      have rest (w : Wire) : carry s (.other v :: c) f w = carry s c f w := by simp [carry]
      by_cases z : e.1.part s = false
      · refine ⟨[], by simp, by simp, fun w _ => ?_⟩
        have : carry s c (Op.act e f (.other v)) w = carry s c f w := by
          have := carry_add (f := f) (f' := Op.act e f (.other v)) c ⟨0, s, .top 0⟩ false (fun k _ => by rw [act, z]; simp) w
          simpa using this
        rw [act, z, rest, this]; simp
      · have z' : e.1.part s = true := by simpa using z
        have ne : e ≠ (.one, .one) := fun h => z (by rw [h]; exact part_one s)
        rw [if_pos ne]
        cases v with
        | data q =>
          refine ⟨[.data q], by simp, by simp [Column.From], fun w _ => ?_⟩
          have : carry s c (Op.act e f (.other (.data q))) w = carry s c f w := by
            have := carry_add (f := f) (f' := Op.act e f (.other (.data q))) c ⟨0, s, .top 0⟩ false
              (fun k _ => by rw [act]; simp) w
            simpa using this
          rw [act, z', rest, this]
          simp only [List.map_cons, List.map_nil, xors_cons, xors_nil, Column.hits, Bool.and_true, Bool.xor_false]
          cases decide (w = .data q) <;> cases (f w).part s <;> cases carry s c f w <;> rfl
        | flag g i =>
          have same : ∀ w, carry s c (Op.act e f (.other (.flag g i))) w = carry s c f w := by
            intro w
            have := carry_add (f := f) (f' := Op.act e f (.other (.flag g i))) c ⟨0, s, .top 0⟩ false
              (fun k _ => by rw [act]; simp) w
            simpa using this
          by_cases t : g.isX = s
          · refine ⟨[.flag g i], by simp, by simp [Column.From, t], fun w _ => ?_⟩
            rw [act, z', rest, same]
            simp only [List.map_cons, List.map_nil, xors_cons, xors_nil, Column.hits, Bool.and_true, Bool.xor_false]
            cases decide (w = .flag g i) <;> cases (f w).part s <;> cases carry s c f w <;> rfl
          · refine ⟨[], by simp, by simp, fun w hw => ?_⟩
            have : w ≠ .flag g i := fun h => t (by rw [h] at hw; exact hw)
            rw [act, rest, same]; simp [this]
        | ancilla g =>
          have new := carry_add (s := s) (f := f) (f' := Op.act e f (.other (.ancilla g))) c g true
            (fun k _ => by rw [act, z', Bool.xor_comm]; simp)
          by_cases t : g.isX = s
          · refine ⟨[.ancilla g (c.filterMap (Op.of g))], by simp, ?_, fun w hw => ?_⟩
            · intro k hk
              obtain rfl := List.mem_singleton.mp hk
              exact ⟨t, by simp [Op.of]⟩
            · have : w ≠ .ancilla g := fun h => by rw [h] at hw; exact hw
              rw [act, rest, new]
              simp [this, t, Column.hits]
          · refine ⟨[], by simp, by simp, fun w hw => ?_⟩
            have : w ≠ .ancilla g := fun h => by rw [h] at hw; exact hw
            have t : (g.isX == s) = false := beq_eq_false_iff_ne.mpr t
            rw [act, rest, new]
            simp [this, t]
    | cnot g p =>
      have act (w : Wire) : (Op.act e f (.cnot g p) w).part s =
          ((decide (w = .ancilla g) && e.1.part s) ^^ (decide (w = p.wire g) && e.2.part s) ^^ (f w).part s ^^
            (if g.isX = s then decide (w = p.wire g) && (f (.ancilla g)).part s
             else decide (w = .ancilla g) && (f (p.wire g)).part s)) := by
        rw [Op.act, hit_part, hit_part, copy_part _ _ _ _ _ (wire_ne g g p)]
        simp only [Bool.xor_assoc]
      have ps : (Op.cnot g p :: c).filterMap (Op.of g) = p :: c.filterMap (Op.of g) := by simp [Op.of]
      by_cases t : g.isX = s
      · have rest (w : Wire) : carry s (.cnot g p :: c) f w =
            ((decide (p.wire g = w) && (f (.ancilla g)).part s) ^^ carry s c f w) := by simp [carry, t]
        have new := carry_add (s := s) (f := f) (f' := Op.act e f (.cnot g p)) c g (e.1.part s)
          (fun k _ => by rw [act]; simp [t, wire_ne]; cases (f (.ancilla k)).part s <;> simp)
        have sym (w : Wire) : decide (w = p.wire g) = decide (p.wire g = w) := decide_eq_decide.mpr eq_comm
        simp only [if_pos t] at act
        rcases h1 : e.1.part s <;> rcases h2 : e.2.part s
        · refine ⟨[], by simp, by simp, fun w hw => ?_⟩
          rw [act, new, rest, h1, h2, sym]
          simp
        · have ne : e ≠ (.one, .one) := fun h => by rw [h, part_one] at h2; cases h2
          rw [if_pos ne]
          have w' : ∀ w, Seen s w → w ≠ .ancilla g := fun w hw h => by rw [h] at hw; exact hw
          have go : ∀ w, Seen s w → ((Op.act e f (.cnot g p) w).part s ^^ carry s c (Op.act e f (.cnot g p)) w) =
              (((f w).part s ^^ carry s (.cnot g p :: c) f w) ^^ decide (w = p.wire g)) := by
            intro w hw
            rw [act, new, rest, h1, h2, sym]
            simp [w' w hw]
            cases decide (p.wire g = w) <;> cases (f (.ancilla g)).part s <;> cases (f w).part s <;> cases carry s c f w <;> rfl
          cases p with
          | data q =>
            exact ⟨[.data q], by simp, by simp [Column.From], fun w hw => by rw [go w hw]; simp [Column.hits, Partner.wire]⟩
          | flag i =>
            exact ⟨[.flag g i], by simp, by simp [Column.From, t], fun w hw => by rw [go w hw]; simp [Column.hits, Partner.wire]⟩
        · have ne : e ≠ (.one, .one) := fun h => by rw [h, part_one] at h1; cases h1
          rw [if_pos ne]
          refine ⟨[.ancilla g (c.filterMap (Op.of g))], by simp, ?_, fun w hw => ?_⟩
          · intro k hk
            obtain rfl := List.mem_singleton.mp hk
            exact ⟨t, by rw [ps]; exact List.suffix_cons _ _⟩
          · have : w ≠ .ancilla g := fun h => by rw [h] at hw; exact hw
            rw [act, new, rest, h1, h2, sym]
            simp [this, t, Column.hits]
        · have ne : e ≠ (.one, .one) := fun h => by rw [h, part_one] at h1; cases h1
          rw [if_pos ne]
          refine ⟨[.ancilla g (p :: c.filterMap (Op.of g))], by simp, ?_, fun w hw => ?_⟩
          · intro k hk
            obtain rfl := List.mem_singleton.mp hk
            exact ⟨t, by rw [ps]; exact List.suffix_refl _⟩
          · have : w ≠ .ancilla g := fun h => by rw [h] at hw; exact hw
            rw [act, new, rest, h1, h2, sym]
            simp only [this, t, Column.hits, List.map_cons, List.map_nil, xors_cons, xors_nil, List.countP_cons, odd_add]
            cases decide (p.wire g = w) <;> cases (f (.ancilla g)).part s <;> cases (f w).part s <;> cases carry s c f w <;>
              cases odd _ <;> simp [odd]
      · have rest (w : Wire) : carry s (.cnot g p :: c) f w = carry s c f w := by
          have t : (g.isX == s) = false := beq_eq_false_iff_ne.mpr t
          simp [carry, t]
        have new : ∀ w, carry s c (Op.act e f (.cnot g p)) w = carry s c f w := fun w => by
          have := carry_add (s := s) (f := f) (f' := Op.act e f (.cnot g p)) c ⟨0, s, .top 0⟩ false
            (fun k hk => by
              have : k ≠ g := fun h => t (h ▸ hk)
              rw [act]; simp [t, wire_ne, this]) w
          simpa using this
        simp only [if_neg t] at act
        have w' : ∀ w, Seen s w → w ≠ .ancilla g := fun w hw h => by rw [h] at hw; exact hw
        have go : ∀ w, Seen s w → ((Op.act e f (.cnot g p) w).part s ^^ carry s c (Op.act e f (.cnot g p)) w) =
            (((f w).part s ^^ carry s (.cnot g p :: c) f w) ^^ (decide (w = p.wire g) && e.2.part s)) := by
          intro w hw
          rw [act, new, rest]
          simp [w' w hw]
          cases (decide (w = p.wire g) && e.2.part s) <;> cases (f w).part s <;> cases carry s c f w <;> rfl
        rcases h2 : e.2.part s
        · exact ⟨[], by simp, by simp, fun w hw => by rw [go w hw, h2]; simp⟩
        · have ne : e ≠ (.one, .one) := fun h => by rw [h, part_one] at h2; cases h2
          rw [if_pos ne]
          cases p with
          | data q =>
            exact ⟨[.data q], by simp, by simp [Column.From],
              fun w hw => by rw [go w hw, h2]; simp [Column.hits, Partner.wire]⟩
          | flag i =>
            refine ⟨[], by simp, by simp, fun w hw => ?_⟩
            have : w ≠ .flag g i := fun h => t (by rw [h] at hw; exact hw)
            rw [go w hw]; simp [Partner.wire, this]

/-- Faults in a circuit that starts without error. -/
theorem final_columns (s : Bool) (c : List Op) (F : List Fault) (len : F.length = c.length) :
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.From s c) ∧
      ∀ w, Seen s w → (final c F w).part s = xors (C.map (·.hits w)) := by
  obtain ⟨C, h1, h2, h3⟩ := columns s c F (fun _ => .one) len
  refine ⟨C, h1, h2, fun w hw => ?_⟩
  rw [final, h3 w hw, carry_one s c _ (fun _ _ => part_one s), part_one]
  simp

end Spec
