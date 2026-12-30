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
  induction l with
  | nil => rfl
  | cons a l ih =>
    cases h : p a <;> simp only [List.map_cons, xors_cons, List.filter_cons, h, ih, Bool.not_true, Bool.not_false,
      if_true, if_false, Bool.false_eq_true] <;> cases f a <;> cases xors ((l.filter p).map f) <;> simp

theorem xors_drop {α : Type} (p f : α → Bool) (l : List α) (h : ∀ a ∈ l, p a = false → f a = false) :
    xors ((l.filter p).map f) = xors (l.map f) := by
  rw [xors_filter p f l, xors_false (l := (l.filter fun a => !p a).map f), Bool.xor_false]
  intro b hb
  obtain ⟨a, ha, rfl⟩ := List.mem_map.mp hb
  obtain ⟨h1, h2⟩ := List.mem_filter.mp ha
  exact h a h1 (by simpa using h2)

theorem split_length {α : Type} (p : α → Bool) (l : List α) :
    (l.filter p).length + (l.filter fun a => !p a).length = l.length := by
  induction l with
  | nil => rfl
  | cons a l ih => cases h : p a <;> simp [h] <;> omega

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
      generalize xors _ = u
      generalize xors _ = v
      cases b <;> cases f a <;> cases u <;> cases v <;> rfl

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

theorem ancilla_data {ps : List Partner} {g : Gadget} {q : Qubit} (h : (Column.ancilla g ps).hits (.data q) = true) :
    .data q ∈ ps := by
  refine Classical.byContradiction fun no => ?_
  rw [Column.hits, List.countP_eq_zero.mpr] at h
  · simp [odd] at h
  · intro p hp e
    cases p with
    | data r => simp only [Partner.wire, Wire.data.injEq, decide_eq_true_eq] at e; exact no (e ▸ hp)
    | flag i => simp [Partner.wire] at e

theorem ancilla_flag {ps : List Partner} {g k : Gadget} {i : Nat} (h : (Column.ancilla g ps).hits (.flag k i) = true) :
    g = k ∧ .flag i ∈ ps := by
  refine Classical.byContradiction fun no => ?_
  rw [Column.hits, List.countP_eq_zero.mpr] at h
  · simp [odd] at h
  · intro p hp e
    cases p with
    | data r => simp [Partner.wire] at e
    | flag j =>
      simp only [Partner.wire, Wire.flag.injEq, decide_eq_true_eq] at e
      exact no ⟨e.1, e.2 ▸ hp⟩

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
        have : .data q ∈ c.filterMap (Op.of g) := List.mem_filterMap.mpr ⟨_, fr, by simp [Op.of]⟩
        rw [h.planned g on] at this
        exact ⟨g.face, on.2, cnots_data this⟩
    | ancilla g ps =>
      by_cases on : g.On L R
      · exact absurd ⟨on, fr.1, h.planned g on ▸ fr.2⟩ hp
      · have : c.filterMap (Op.of g) = [] := by
          refine List.filterMap_eq_nil_iff.mpr fun o ho => ?_
          cases o with
          | other v => rfl
          | cnot k p =>
            by_cases e : k = g
            · subst e; exact absurd (h.no_other _ _ ho) on
            · simp [Op.of, e]
        have : ps = [] := by simpa [this] using fr.2
        subst this
        exact ⟨fun q => by simp [Column.hits, odd], fun g i _ _ => by simp [Column.hits, odd]⟩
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

theorem total_append (C D : List Column) (q : Qubit) : total (C ++ D) q = (total C q ^^ total D q) := by
  simp [total]

theorem total_filter (p : Column → Bool) (C : List Column) (q : Qubit) :
    total C q = (total (C.filter p) q ^^ total (C.filter fun k => !p k) q) := xors_filter p _ C

theorem total_data (E : List Qubit) (q : Qubit) : total (E.map .data) q = xors (E.map fun r => decide (q = r)) := by
  simp only [total, List.map_map]
  congr 1
  apply List.map_congr_left
  intro r _
  simp [Column.hits]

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
    refine ⟨w, x, y, z, ?_, ?_, ?_⟩
    · unfold Plan.cnots
      split
      · rename_i h; exact absurd h (small _ _)
      · rename_i h _; rw [e] at h; cases h; rfl
      · rename_i h; exact absurd e (h _ _ _ _)
    · rw [← e]; exact (P.order_perm g).nodup_iff.mpr (qubits_nodup on.2)
    · rw [← e]; exact P.order_perm g

/-- **A weight-4 gadget is harmless**: up to the check, its undetected faults are at most as many errors on data qubits. -/
theorem absorb_gadget {P : Plan} {L R : Nat} {s : Bool} {g : Gadget} (on : g.On L R)
    (small : ∀ a b, g.face ≠ .octagon a b) (A : List Column) (h : ∀ k ∈ A, k.Valid P L R s ∧ k.gadget = some g)
    (quiet : Silent A) : ∃ (E : List Qubit) (c : Bool), E.length ≤ A.length ∧ (∀ q ∈ E, q ∈ g.face.qubits) ∧
      ∀ q, total A q = (total (E.map .data) q ^^ (c && decide (q ∈ g.face.qubits))) := by
  obtain ⟨w, x, y, z, cn, nd, perm⟩ := four_cnots (P := P) on small
  have mem (q : Qubit) := perm.mem_iff (a := q)
  obtain ⟨bs, b1, b2, b3⟩ := to_bits
    ([.ancilla g [.data w, .flag 0, .data x, .data y, .flag 0, .data z], .ancilla g [.flag 0, .data x, .data y, .flag 0, .data z],
      .ancilla g [.data x, .data y, .flag 0, .data z], .ancilla g [.data y, .flag 0, .data z], .ancilla g [.flag 0, .data z],
      .ancilla g [.data z], .ancilla g [], .flag g 0] : List Column) A (by
    intro k hk
    obtain ⟨v, e⟩ := h k hk
    cases k with
    | data q => cases e
    | flag g' i =>
      obtain rfl : g' = g := by simpa [Column.gadget] using e
      have := v.2.2
      rw [cn] at this
      obtain rfl : i = 0 := by simpa using this
      simp
    | ancilla g' ps =>
      obtain rfl : g' = g := by simpa [Column.gadget] using e
      have := v.2.2
      rw [cn] at this
      simp only [List.suffix_cons_iff, List.suffix_nil] at this
      rcases this with h|h|h|h|h|h|h <;> simp [h])
  have silent := (b3 _).symm.trans (quiet g 0)
  have value (q : Qubit) : total A q = _ := b3 (·.hits (.data q))
  match bs, b1 with
  | [a0,a1,a2,a3,a4,a5,a6,a7], _ =>
  simp only [List.zipWith_cons_cons, List.zipWith_nil_left, xors_cons, xors_nil, Column.hits, List.countP_cons, List.countP_nil,
    Partner.wire, reduceCtorEq, decide_false, decide_true, Bool.false_eq_true, if_true, if_false, odd] at silent
  let e0 := a0
  let e1 := a0 ^^ a1 ^^ a2
  let e2 := a0 ^^ a1 ^^ a2 ^^ a3
  let e3 := a0 ^^ a1 ^^ a2 ^^ a3 ^^ a4 ^^ a5
  have key : ∃ c : Bool, (e0 ^^ c).toNat + (e1 ^^ c).toNat + (e2 ^^ c).toNat + (e3 ^^ c).toNat ≤
      [a0,a1,a2,a3,a4,a5,a6,a7].count true := by
    exact (by decide : ∀ a0 a1 a2 a3 a4 a5 a6 a7 : Bool, (a2 ^^ (a3 ^^ (a4 ^^ a7))) = false → ∃ c : Bool,
      (a0 ^^ c).toNat + (a0 ^^ a1 ^^ a2 ^^ c).toNat + (a0 ^^ a1 ^^ a2 ^^ a3 ^^ c).toNat +
        (a0 ^^ a1 ^^ a2 ^^ a3 ^^ a4 ^^ a5 ^^ c).toNat ≤ [a0,a1,a2,a3,a4,a5,a6,a7].count true)
      a0 a1 a2 a3 a4 a5 a6 a7 (by simpa using silent)
  obtain ⟨c, key⟩ := key
  let pick (b : Bool) (q : Qubit) : List Qubit := if b then [q] else []
  have pl (b q) : (pick b q).length = b.toNat := by cases b <;> rfl
  have pm (b q r) : r ∈ pick b q → r = q := by cases b <;> simp [pick]
  have pt (b q r) : total ((pick b q).map .data) r = (b && decide (r = q)) := by
    rw [total_data]; cases b <;> simp [pick]
  refine ⟨pick (e0 ^^ c) w ++ (pick (e1 ^^ c) x ++ (pick (e2 ^^ c) y ++ pick (e3 ^^ c) z)), c, ?_, fun q hq => ?_, fun q => ?_⟩
  · simp only [List.length_append, pl]; omega
  · rw [← mem]
    simp only [List.mem_append] at hq
    rcases hq with h|h|h|h <;> simp [pm _ _ _ h]
  · have mq : decide (q ∈ g.face.qubits) = decide (q ∈ [w,x,y,z]) := decide_eq_decide.mpr (mem q).symm
    rw [value, List.map_append, List.map_append, List.map_append, total_append, total_append, total_append, pt, pt, pt, pt, mq]
    simp only [List.zipWith_cons_cons, List.zipWith_nil_left, xors_cons, xors_nil, Column.hits, List.countP_cons, List.countP_nil,
      Partner.wire, reduceCtorEq, decide_false, Bool.false_eq_true, if_false, Wire.data.injEq, decide_eq_true_eq]
    simp only [List.nodup_cons, List.mem_cons, List.not_mem_nil, or_false, not_or] at nd
    simp only [List.mem_cons, List.not_mem_nil, or_false, e0, e1, e2, e3]
    by_cases h0 : w = q
    · subst h0
      simp [nd, Ne.symm nd.1.1, Ne.symm nd.1.2.1, Ne.symm nd.1.2.2, odd]
    · by_cases h1 : x = q
      · subst h1
        simp [nd, Ne.symm nd.1.1, Ne.symm nd.2.1.1, Ne.symm nd.2.1.2, odd]
      · by_cases h2 : y = q
        · subst h2
          simp [nd, Ne.symm nd.1.2.1, Ne.symm nd.2.1.1, Ne.symm nd.2.2.1, odd]
        · by_cases h3 : z = q
          · subst h3
            simp [nd, Ne.symm nd.1.2.2, Ne.symm nd.2.1.2, Ne.symm nd.2.2.1, odd]
          · simp [h0, h1, h2, h3, Ne.symm h0, Ne.symm h1, Ne.symm h2, Ne.symm h3, odd]

end Spec
