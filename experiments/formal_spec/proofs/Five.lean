import Counts

/-!
# Changing schedules at distance 5

At `d = 5` the statement of `changing_schedules` is false.  Here the definitions of `Spec.lean` are evaluated on a circuit
with two rounds and three faults.
-/
set_option autoImplicit false
namespace Spec

/-! ### Evaluation with a list of the errors -/

abbrev Errors := List (Wire × Pauli)

def find (l : Errors) (w : Wire) : Pauli :=
  match l with
  | [] => .one
  | (v, p) :: l => if v = w then p else find l w

def put (l : Errors) (w : Wire) (p : Pauli) : Errors :=
  if p = .one then l.filter (·.1 ≠ w) else (w, p) :: l.filter (·.1 ≠ w)

theorem find_filter (l : Errors) (w v : Wire) : find (l.filter (·.1 ≠ w)) v = if v = w then .one else find l v := by
  induction l with
  | nil => simp [find]
  | cons e l ih =>
    obtain ⟨u, p⟩ := e
    by_cases h : u = w
    · rw [List.filter_cons_of_neg (by simpa using h), ih, find, h]
      by_cases h' : v = w
      · rw [if_pos h', if_pos h']
      · rw [if_neg h', if_neg h', if_neg (Ne.symm h')]
    · rw [List.filter_cons_of_pos (by simpa using h), find, find, ih]
      by_cases h' : u = v
      · rw [if_pos h', if_pos h', if_neg (h' ▸ h)]
      · rw [if_neg h', if_neg h']

theorem find_put (l : Errors) (w v : Wire) (p : Pauli) : find (put l w p) v = if v = w then p else find l v := by
  unfold put
  split
  · rename_i h; rw [find_filter, h]
  · rw [find, find_filter]
    by_cases h : v = w
    · simp [h]
    · simp [h, Ne.symm h]

def copyL (control target : Wire) (l : Errors) : Errors :=
  let c := find l control
  let t := find l target
  put (put l target ⟨t.x ^^ c.x, t.z⟩) control ⟨c.x, c.z ^^ t.z⟩

def hitL (v : Wire) (e : Pauli) (l : Errors) : Errors := if e = .one then l else put l v (e.mul (find l v))

def actL (e : Fault) (l : Errors) : Op → Errors
  | .cnot g p => hitL (.ancilla g) e.1 (hitL (p.wire g) e.2
      (if g.isX then copyL (.ancilla g) (p.wire g) l else copyL (p.wire g) (.ancilla g) l))
  | .other w => hitL w e.1 l

def runL : List Op → List Fault → Errors → Errors
  | o :: c, e :: es, l => runL c es (actL e l o)
  | _, _, l => l

theorem copyL_eq (c t : Wire) (l : Errors) : find (copyL c t l) = copy c t (find l) := by
  funext w
  simp only [copyL, find_put, copy]

theorem hitL_eq (v : Wire) (e : Pauli) (l : Errors) : find (hitL v e l) = hit v e (find l) := by
  funext w
  unfold hitL hit
  split
  · rename_i h; subst h
    split
    · simp [Pauli.mul, Pauli.one]
    · rfl
  · rw [find_put]
    split
    · rename_i h; rw [h]
    · rfl

theorem runL_eq (c : List Op) (F : List Fault) (l : Errors) : find (runL c F l) = run c F (find l) := by
  induction c generalizing F l with
  | nil => cases F <;> rfl
  | cons o c ih =>
    cases F with
    | nil => rfl
    | cons e F =>
      rw [runL, ih, run]
      congr 1
      cases o with
      | other w => exact hitL_eq _ _ _
      | cnot g p =>
        simp only [actL, Op.act, hitL_eq]
        congr 2
        split <;> exact copyL_eq _ _ _

theorem final_eq (c : List Op) (F : List Fault) : final c F = find (runL c F []) := (runL_eq c F []).symm

theorem find_mem {l : Errors} {w : Wire} (h : find l w ≠ .one) : (w, find l w) ∈ l := by
  induction l with
  | nil => exact absurd rfl h
  | cons e l ih =>
    obtain ⟨u, p⟩ := e
    unfold find at h ⊢
    split
    · rename_i e; subst e; simp
    · rename_i e
      rw [if_neg e] at h
      exact List.mem_cons_of_mem _ (ih h)

/-! ### The circuit -/

def first : Schedule := ⟨2, [.f 0,.d 0,.d 3,.d 4,.f 0,.f 1,.d 1,.d 5,.d 2,.d 6,.f 1,.d 7], by decide⟩
def second : Schedule := ⟨2, [.f 0,.d 1,.d 2,.d 3,.f 0,.f 1,.d 0,.d 5,.d 4,.d 6,.f 1,.d 7], by decide⟩

def twoRounds : Plan := ⟨fun r _ _ _ => if r = 0 then first else second, fun g => g.face.qubits, fun _ => List.Perm.refl _⟩

def faces : List Face :=
  [.octagon 0 0, .square 0 0, .square 0 1, .square 1 0, .hypotenuse 0 1, .hypotenuse 1 0, .top 1, .right 0]

theorem mem_faces {a : Face} : a.On 1 ↔ a ∈ faces := by
  constructor
  · intro h
    cases a <;> simp only [Face.On] at h <;> simp [faces] <;> omega
  · intro h
    simp only [faces, List.mem_cons, List.not_mem_nil, or_false] at h
    rcases h with rfl|rfl|rfl|rfl|rfl|rfl|rfl|rfl <;> simp [Face.On]

/-- all gadgets of one type in one round, one after the other -/
def half (r : Nat) (x : Bool) : List Op := faces.flatMap fun a => (twoRounds.cnots ⟨r, x, a⟩).map (.cnot ⟨r, x, a⟩)

def qubits5 : List Qubit := faces.flatMap Face.qubits |>.eraseDups

/-- Z-type before X-type gadgets in the first round, X-type before Z-type gadgets in the second. -/
def circuit5 : List Op := qubits5.map (fun q => .other (.data q)) ++ (half 0 false ++ half 0 true ++ half 1 true ++ half 1 false)
/-- An X error on the ancilla of the octagon after the fifth CNOT of its X-type gadget, in both rounds, and one on a data qubit. -/
def faults5 : List Fault :=
  List.replicate 75 nofault ++ (⟨true, false⟩, .one) :: List.replicate 53 nofault ++ (⟨true, false⟩, .one) ::
    List.replicate 28 nofault ++ (.one, ⟨true, false⟩) :: List.replicate 74 nofault

theorem measures5 : Measures circuit5 twoRounds 1 2 := by
  have planned : ∀ r ∈ [0, 1], ∀ x : Bool, ∀ a ∈ faces, circuit5.filterMap (Op.of ⟨r, x, a⟩) = twoRounds.cnots ⟨r, x, a⟩ := by
    decide +kernel
  have others : ∀ o ∈ circuit5, (match o with
      | .cnot g _ => decide (g.round < 2) && decide (g.face ∈ faces)
      | .other (.data q) => faces.any fun a => decide (q ∈ a.qubits)
      | .other _ => true) = true := by
    decide +kernel
  refine ⟨fun g hg => ?_, fun g p h => ?_, fun q h => ?_⟩
  · obtain ⟨r, x, a⟩ := g
    have := hg.1
    refine planned r ?_ x a (mem_faces.mp hg.2)
    simp only at this; simp; omega
  · have := others _ h
    simp only [Bool.and_eq_true, decide_eq_true_eq] at this
    exact ⟨this.1, mem_faces.mpr this.2⟩
  · have := others _ h
    simp only [List.any_eq_true, decide_eq_true_eq] at this
    obtain ⟨a, ha, hq⟩ := this
    exact ⟨a, mem_faces.mpr ha, hq⟩

theorem prepares5 : Prepares 1 circuit5 := by
  have all : ∀ a ∈ faces, ∀ q ∈ a.qubits, q ∈ qubits5 := by decide +kernel
  exact ⟨qubits5, _, rfl, by decide +kernel, fun a ha => all a (mem_faces.mp ha)⟩

theorem crossing5 : Crossing circuit5 1 2 := by
  have all : ∀ r ∈ [0, 1], ∀ r' ∈ [0, 1], ∀ a ∈ faces, ∀ b ∈ faces, odd (a.qubits.countP fun q =>
      decide (q ∈ b.qubits) && before circuit5 ⟨r', false, b⟩ ⟨r, true, a⟩ q) = false := by decide +kernel
  intro ⟨r, x, a⟩ ⟨r', x', b⟩ ⟨h1, h2⟩ ⟨h3, h4⟩ e e'
  simp only at h1 h3 e e'
  subst e e'
  exact all r (by simp; omega) r' (by simp; omega) a (mem_faces.mp h2) b (mem_faces.mp h4)

def after5 : Errors := runL circuit5 faults5 []

theorem error5 : MemoryError 1 2 true circuit5 faults5 := by
  have flags : ∀ e ∈ after5, (match e.1 with | .flag g _ => !e.2.part g.isX | _ => true) = true := by decide +kernel
  have outcomes : ∀ r ∈ [0, 1], ∀ a ∈ faces, outcome (find after5) ⟨r, false, a⟩ = false := by decide +kernel
  have others : ∀ r ∈ [0, 1], ∀ a ∈ faces, outcome (find after5) ⟨r, true, a⟩ = false := by decide +kernel
  have checks : ∀ a ∈ faces, parity (find after5) true a.qubits = false := by decide +kernel
  have eq : final circuit5 faults5 = find after5 := final_eq _ _
  have zero (r : Nat) (hr : r < 2) (t : Bool) (a : Face) (ha : a.On 1) : outcome (find after5) ⟨r, t, a⟩ = false := by
    have hr : r ∈ [0, 1] := by simp; omega
    cases t
    · exact outcomes r hr a (mem_faces.mp ha)
    · exact others r hr a (mem_faces.mp ha)
  rw [MemoryError, eq]
  refine ⟨by decide +kernel, ⟨fun g i _ => ?_, fun a t r ha hr => ?_, fun a ha => zero 0 (by decide) _ a ha, fun a ha => ?_⟩, ?_⟩
  · unfold raised
    by_cases h : find after5 (.flag g i) = .one
    · rw [h]; exact part_one _
    · have := flags _ (find_mem h)
      simpa using this
  · rw [zero _ hr _ a ha, zero _ (by omega) _ a ha]
  · rw [zero _ (by decide) _ a ha, checks a (mem_faces.mp ha)]
  · let e : List Qubit := [(5,2),(5,-2),(2,5),(2,-5),(5,-12)]
    have h1 : ∀ x ∈ after5, (match x.1 with | .data q => !x.2.part true || decide (q ∈ e) | _ => true) = true := by decide +kernel
    have h2 : ∀ q ∈ e, (find after5 (.data q)).part true = true := by decide +kernel
    refine ⟨e, by decide, fun q => ⟨h2 q, fun h => ?_⟩, by decide⟩
    have ne : find after5 (.data q) ≠ .one := fun t => by rw [t] at h; cases h
    have := h1 _ (find_mem ne)
    simpa [h] using this

/-- **At `d = 5` schedules must not change from round to round**: two rounds, two schedules valid at `d = 5`, three faults. -/
theorem changing_five : ∃ (P : Plan) (c : List Op) (F : List Fault), Measures c P 1 2 ∧ Prepares 1 c ∧ Crossing c 1 2 ∧
    (∀ r x a b, (P.octagon r x a b).Listed ∧ (P.octagon r x a b).Valid 1) ∧ MemoryError 1 2 true c F ∧ cost F = 3 := by
  refine ⟨twoRounds, circuit5, faults5, measures5, prepares5, crossing5, fun r x a b => ?_, error5, by decide +kernel⟩
  have v1 : first.Valid 1 := (valid_two first rfl (by decide)).mpr (by decide +kernel)
  have v2 : second.Valid 1 := (valid_two second rfl (by decide)).mpr (by decide +kernel)
  change (if r = 0 then first else second).Listed ∧ (if r = 0 then first else second).Valid 1
  split
  · exact ⟨⟨rfl, by decide⟩, v1⟩
  · exact ⟨⟨rfl, by decide⟩, v2⟩

end Spec
