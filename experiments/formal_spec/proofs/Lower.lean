import Patch

/-!
# The lower bound

`Robust` is the condition on the gadgets of one octagon.  If it holds on every octagon, an undetected logical error needs
at least `2L+3` faults, for every interleaving and every number of rounds.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points Move Mask Pays orient boundary)

/-! ### Lists modulo two -/

theorem xors_filter {α : Type} (p f : α → Bool) (l : List α) :
    xors (l.map f) = (xors ((l.filter p).map f) ^^ xors ((l.filter fun a => !p a).map f)) := by
  simpa using xors_perm ((List.filter_append_perm p l).symm.map f)

theorem xors_drop {α : Type} (p f : α → Bool) (l : List α) (h : ∀ a ∈ l, p a = false → f a = false) :
    xors ((l.filter p).map f) = xors (l.map f) := by
  rw [xors_filter p f l, xors_false (l := (l.filter fun a => !p a).map f), Bool.xor_false]
  intro b hb
  obtain ⟨a, ha, rfl⟩ := List.mem_map.mp hb
  obtain ⟨h1, h2⟩ := List.mem_filter.mp ha
  exact h a h1 (by simpa using h2)

theorem split_length {α : Type} (p : α → Bool) (l : List α) :
    (l.filter p).length + (l.filter fun a => !p a).length = l.length := by
  simpa using (List.filter_append_perm p l).length_eq

/-- Modulo two a list over `U` is a choice of elements of `U`, and the choice is not larger. -/
theorem to_bits {α : Type} (U A : List α) (h : ∀ a ∈ A, a ∈ U) :
    ∃ bs : List Bool, bs.length = U.length ∧ bs.count true ≤ A.length ∧
      ∀ f : α → Bool, xors (A.map f) = xors (List.zipWith (fun b u => b && f u) bs U) := by
  induction A with
  | nil =>
    refine ⟨List.replicate U.length false, by simp, by simp [List.count_replicate], fun f => ?_⟩
    symm
    induction U with
    | nil => rfl
    | cons u U ih => simpa [List.replicate_succ] using ih (by simp)
  | cons a A ih =>
    obtain ⟨bs, h1, h2, h3⟩ := ih fun x hx => h x (List.mem_cons_of_mem _ hx)
    obtain ⟨U1, U2, rfl⟩ := List.append_of_mem (h a (by simp))
    obtain ⟨b1, b2, rfl, e1, e2⟩ : ∃ b1 b2, bs = b1 ++ b2 ∧ b1.length = U1.length ∧ b2.length = U2.length + 1 :=
      ⟨bs.take U1.length, bs.drop U1.length, (List.take_append_drop _ _).symm, by simp at h1 ⊢; omega, by simp at h1 ⊢; omega⟩
    match b2, e2 with
    | b :: b2, e2 =>
    refine ⟨b1 ++ (!b) :: b2, by simp at e2 ⊢; omega, ?_, fun f => ?_⟩
    · simp only [List.count_append, List.count_cons, List.length_cons] at h2 ⊢
      cases b <;> simp at h2 ⊢ <;> omega
    · rw [List.map_cons, xors_cons, h3, List.zipWith_append e1, List.zipWith_append e1, xors_append, xors_append,
        List.zipWith_cons_cons, List.zipWith_cons_cons, xors_cons, xors_cons]
      cases b <;> simp [Bool.xor_left_comm]

/-! ### Columns of the circuit -/

def total (C : List Column) (q : Qubit) : Bool := xors (C.map (·.hits (.data q)))
def Silent (C : List Column) : Prop := ∀ g i, xors (C.map (·.hits (.flag g i))) = false

theorem steps_corner (S : Schedule) {k : Nat} (h : .d k ∈ S.steps) : k < 8 := by
  have := S.complete.mem_iff.mp h
  simp at this
  omega

theorem cnots_data {P : Plan} {g : Gadget} {q : Qubit} (h : .data q ∈ P.cnots g) : q ∈ g.face.qubits := by
  unfold Plan.cnots at h
  split at h
  · rename_i a b l hg
    obtain ⟨st, hst, e⟩ := List.mem_map.mp h
    cases st with
    | f i => simp at e
    | d k =>
      simp only [Partner.data.injEq] at e
      rw [hg, ← e]
      exact List.mem_map.mpr ⟨k, by have := steps_corner _ hst; simp; omega, rfl⟩
  · rename_i w x y z hl _
    exact (P.order_perm g).mem_iff.mp (by rw [hl]; simpa using h)
  · simp at h

private theorem ancilla_hit {ps : List Partner} {g : Gadget} {w : Wire}
    (h : (Column.ancilla g ps).hits w = true) : ∃ p ∈ ps, p.wire g = w := by
  have pos : 0 < ps.countP (fun p => decide (p.wire g = w)) := by
    rw [Column.hits, odd, beq_iff_eq] at h
    omega
  simpa using List.countP_pos_iff.mp pos

theorem ancilla_data {ps : List Partner} {g : Gadget} {q : Qubit} (h : (Column.ancilla g ps).hits (.data q) = true) :
    .data q ∈ ps := by
  obtain ⟨p, hp, e⟩ := ancilla_hit h
  cases p <;> simp [Partner.wire] at e
  exact e ▸ hp

theorem ancilla_flag {ps : List Partner} {g k : Gadget} {i : Nat} (h : (Column.ancilla g ps).hits (.flag k i) = true) :
    g = k ∧ .flag i ∈ ps := by
  obtain ⟨p, hp, e⟩ := ancilla_hit h
  cases p <;> simp [Partner.wire] at e
  exact ⟨e.1, e.2 ▸ hp⟩

theorem Column.Valid.flag {P : Plan} {L R : Nat} {s : Bool} {k : Column} (h : k.Valid P L R s) {g : Gadget} {i : Nat}
    (hit : k.hits (.flag g i) = true) : g.On L R ∧ g.isX = s ∧ .flag i ∈ P.cnots g := by
  cases k with
  | data q => simp [Column.hits] at hit
  | flag g' j =>
    simp only [Column.hits, Wire.flag.injEq, decide_eq_true_eq] at hit
    obtain ⟨rfl, rfl⟩ := hit
    exact h
  | ancilla g' ps =>
    obtain ⟨rfl, m⟩ := ancilla_flag hit
    exact ⟨h.1, h.2.1, h.2.2.subset m⟩

theorem Column.Valid.data {P : Plan} {L R : Nat} {s : Bool} {k : Column} (h : k.Valid P L R s) {q : Qubit}
    (hit : k.hits (.data q) = true) : OnCode L q := by
  cases k with
  | data r => simp only [Column.hits, Wire.data.injEq, decide_eq_true_eq] at hit; exact hit ▸ h
  | flag g' j => simp [Column.hits] at hit
  | ancilla g ps => exact ⟨g.face, h.1.2, cnots_data (h.2.2.subset (ancilla_data hit))⟩

theorem xors_true {l : List Bool} (h : xors l = true) : true ∈ l := by
  refine Classical.byContradiction fun no => ?_
  rw [xors_false fun b hb => by cases b with | false => rfl | true => exact absurd hb no] at h
  cases h

theorem total_on {P : Plan} {L R : Nat} {s : Bool} {C : List Column} (h : ∀ k ∈ C, k.Valid P L R s) {q : Qubit}
    (hq : total C q = true) : OnCode L q := by
  obtain ⟨k, hk, e⟩ := List.mem_map.mp (xors_true hq)
  exact (h k hk).data e

/-- Projecting a circuit onto a gadget keeps exactly that gadget's CNOTs. -/
theorem mem_partners {c : List Op} {g : Gadget} {p : Partner} :
    p ∈ c.filterMap (Op.of g) ↔ .cnot g p ∈ c := by
  rw [List.mem_filterMap]
  constructor
  · rintro ⟨o, ho, e⟩
    cases o <;> simp [Op.of] at e
    exact e.1 ▸ e.2 ▸ ho
  · exact fun ho => ⟨_, ho, by simp [Op.of]⟩

/-- The faults of a circuit as columns of its gadgets. -/
theorem circuit_columns {c : List Op} {P : Plan} {L R : Nat} (h : Measures c P L R) {F : List Fault}
    (len : F.length = c.length) (s : Bool)
    (quiet : ∀ g i, g.On L R → g.isX = s → raised (final c F) g i = false) :
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.Valid P L R s) ∧ Silent C ∧
      ∀ q, total C q = (final c F (.data q)).part s := by
  obtain ⟨C, h1, h2, h3⟩ := final_columns s c F len
  let p : Column → Bool := fun k => open Classical in decide (k.Valid P L R s)
  have bad : ∀ k ∈ C, p k = false → (∀ q, k.hits (.data q) = false) ∧
      ∀ g i, g.On L R → .flag i ∈ P.cnots g → k.hits (.flag g i) = false := by
    intro k hk hp
    have hp : ¬ k.Valid P L R s := by simpa [p] using hp
    have fr := h2 k hk
    cases k with
    | data q =>
      refine absurd ?_ hp
      rcases fr with fr | ⟨g, fr⟩
      · exact h.on_code q fr
      · have on := h.no_other g _ fr
        have := mem_partners.mpr fr
        rw [h.planned g on] at this
        exact ⟨g.face, on.2, cnots_data this⟩
    | ancilla g ps =>
      by_cases on : g.On L R
      · exact absurd ⟨on, fr.1, h.planned g on ▸ fr.2⟩ hp
      · have : c.filterMap (Op.of g) = [] := by
          exact List.eq_nil_iff_forall_not_mem.mpr fun p hp => on (h.no_other g p (mem_partners.mp hp))
        have : ps = [] := by simpa [this] using fr.2
        simp [this, Column.hits, odd]
    | flag g i =>
      refine ⟨fun q => by simp [Column.hits], fun k j on m => ?_⟩
      refine Bool.eq_false_iff.mpr fun e => hp ?_
      simp only [Column.hits, Wire.flag.injEq, decide_eq_true_eq] at e
      obtain ⟨rfl, rfl⟩ := e
      exact ⟨on, fr, m⟩
  refine ⟨C.filter p, Nat.le_trans (List.length_filter_le _ _) h1, fun k hk => ?_, fun g i => ?_, fun q => ?_⟩
  · simpa [p] using (List.mem_filter.mp hk).2
  · by_cases on : g.On L R ∧ g.isX = s ∧ .flag i ∈ P.cnots g
    · rw [xors_drop p _ C fun k hk hp => (bad k hk hp).2 g i on.1 on.2.2, ← h3 (.flag g i) on.2.1]
      have := quiet g i on.1 on.2.1
      rw [raised, on.2.1] at this
      exact this
    · apply xors_false
      intro b hb
      obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hb
      have v : k.Valid P L R s := by simpa [p] using (List.mem_filter.mp hk).2
      exact Bool.eq_false_iff.mpr fun e => on (v.flag e)
  · rw [total, xors_drop p _ C fun k hk hp => (bad k hk hp).1 q, ← h3 (.data q) trivial]

/-! ### The weight-4 gadgets -/

/-- The octagon whose gadget a column belongs to. -/
def Column.octagon : Column → Option (Nat × Nat)
  | .data _ => none
  | .ancilla g _ | .flag g _ => match g.face with
    | .octagon a b => some (a, b)
    | _ => none

def Column.gadget : Column → Option Gadget
  | .data _ => none
  | .ancilla g _ | .flag g _ => some g

/-- a column of a weight-4 gadget -/
def Column.small (k : Column) : Bool := k.gadget.isSome && k.octagon.isNone

/-- A column assigned to a gadget can only hit data on its face. -/
theorem Column.Valid.owned {P : Plan} {L R : Nat} {s : Bool} {k : Column} {g : Gadget}
    (v : k.Valid P L R s) (e : k.gadget = some g) :
    g.On L R ∧ ∀ {q}, k.hits (.data q) = true → q ∈ g.face.qubits := by
  cases k <;> cases e
  · exact ⟨v.1, fun h => cnots_data (v.2.2.subset (ancilla_data h))⟩
  · exact ⟨v.1, fun h => by cases h⟩

theorem total_append (C D : List Column) (q : Qubit) : total (C ++ D) q = (total C q ^^ total D q) := by
  simp [total]

theorem total_filter (p : Column → Bool) (C : List Column) (q : Qubit) :
    total C q = (total (C.filter p) q ^^ total (C.filter fun k => !p k) q) := xors_filter p _ C

theorem total_data (E : List Qubit) (q : Qubit) : total (E.map .data) q = xors (E.map fun r => decide (q = r)) := by
  simp [total, Column.hits, Function.comp_def]

theorem odd_count (l : List Qubit) (q : Qubit) : odd (l.count q) = xors (l.map fun r => decide (q = r)) := by
  simp [List.count, odd_countP, Bool.beq_eq_decide_eq, eq_comm]

theorem total_nodup {E : List Qubit} (nd : E.Nodup) (q : Qubit) : total (E.map .data) q = decide (q ∈ E) := by
  rw [total_data, ← odd_count, nd.count]
  by_cases h : q ∈ E <;> simp [h, odd]

theorem four_cnots {P : Plan} {L R : Nat} {g : Gadget} (on : g.On L R) (small : ∀ a b, g.face ≠ .octagon a b) :
    ∃ w x y z, P.cnots g = [.data w, .flag 0, .data x, .data y, .flag 0, .data z] ∧ [w,x,y,z].Nodup ∧
      [w,x,y,z].Perm g.face.qubits := by
  have len : (P.order g).length = 4 := by
    rw [(P.order_perm g).length_eq]
    cases h : g.face with
    | octagon a b => exact absurd h (small a b)
    | _ => rfl
  match e : P.order g, len with
  | [w,x,y,z], _ =>
    have perm : [w,x,y,z].Perm g.face.qubits := e ▸ P.order_perm g
    refine ⟨w, x, y, z, ?_, perm.nodup_iff.mpr (qubits_nodup on.2), perm⟩
    unfold Plan.cnots
    rw [e]
    cases h : g.face <;> first | rfl | exact absurd h (small _ _)

/-- **A weight-4 gadget is harmless**: up to the check, its undetected faults are at most as many errors on data qubits. -/
theorem absorb_gadget {P : Plan} {L R : Nat} {s : Bool} {g : Gadget} (on : g.On L R)
    (small : ∀ a b, g.face ≠ .octagon a b) (A : List Column) (h : ∀ k ∈ A, k.Valid P L R s ∧ k.gadget = some g)
    (quiet : Silent A) : ∃ (E : List Qubit) (c : Bool), E.length ≤ A.length ∧ (∀ q ∈ E, q ∈ g.face.qubits) ∧
      ∀ q, total A q = (total (E.map .data) q ^^ (c && decide (q ∈ g.face.qubits))) := by
  obtain ⟨w, x, y, z, cn, nd, perm⟩ := four_cnots (P := P) on small
  -- We may flip every bit by the check. Two or more faults can always
  -- pay for the smaller half. Only a single quiet column needs inspection.
  have cheap : ∃ c : Bool,
      ([w,x,y,z].filter fun q => total A q ^^ c).length ≤ A.length := by
    rcases A with _ | ⟨k, _ | ⟨l,as⟩⟩
    · exact ⟨false, by simp [total]⟩
    · obtain ⟨v, owner⟩ := h k (by simp)
      cases k with
      | data q => cases owner
      | flag g' i =>
        have := quiet g' i
        simp [Column.hits] at this
      | ancilla g' ps =>
        obtain rfl : g' = g := by simpa [Column.gadget] using owner
        have suffix := v.2.2
        rw [cn] at suffix
        have silent := quiet g' 0
        simp only [List.suffix_cons_iff, List.suffix_nil] at suffix
        simp at nd
        -- The quiet suffixes give 1111, 0111, 0001 or 0000 in this order of
        -- the data qubits. The bit on x is always the majority bit.
        refine ⟨total [.ancilla g' ps] x, ?_⟩
        rcases suffix with rfl|rfl|rfl|rfl|rfl|rfl|rfl <;>
          simp [Column.hits, Partner.wire, odd] at silent
        all_goals
          simp [total, Column.hits, Partner.wire, odd, eq_comm, nd]
    · have halves := split_length (total (k::l::as)) [w,x,y,z]
      simp only [List.length_cons,List.length_nil] at halves
      by_cases le : ([w,x,y,z].filter (total (k::l::as))).length ≤ 2
      · exact ⟨false, by simp; exact Nat.le_trans le (by omega)⟩
      · exact ⟨true, by simp; omega⟩
  obtain ⟨c, le⟩ := cheap
  refine ⟨[w,x,y,z].filter fun q => total A q ^^ c, c, le,
    fun _ hq => perm.mem_iff.mp (List.mem_filter.mp hq).1, fun q => ?_⟩
  have eq : decide (q ∈ g.face.qubits) = decide (q ∈ [w,x,y,z]) := decide_eq_decide.mpr perm.mem_iff.symm
  rw [total_nodup (nd.filter _), eq]
  by_cases mem : q ∈ [w,x,y,z]
  · cases c <;> simp [mem]
  · have no : total A q = false := by
      refine Bool.eq_false_iff.mpr fun t => mem ?_
      obtain ⟨k, hk, hit⟩ := List.mem_map.mp (xors_true t)
      obtain ⟨v, owner⟩ := h k hk
      exact perm.mem_iff.mpr ((v.owned owner).2 hit)
    simp [mem, no]

end Spec
