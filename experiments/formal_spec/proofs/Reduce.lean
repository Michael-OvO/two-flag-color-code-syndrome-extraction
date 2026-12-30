import Counts
import Halves

/-!
# Separation of the circuit from the code, and invalid schedules

`reduction` separates the circuit from the code, for any schedules, valid or not.  `rounds_to_one` compares repeated rounds with one
round.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

theorem xors_swap {α β : Type} (as : List α) (bs : List β) (f : α → β → Bool) :
    xors (as.map fun a => xors (bs.map (f a))) = xors (bs.map fun b => xors (as.map fun a => f a b)) := by
  induction as with
  | nil => exact (xors_false (by simp)).symm
  | cons a as ih =>
    rw [List.map_cons, xors_cons, ih]
    clear ih
    induction bs with
    | nil => rfl
    | cons b bs ih =>
      simp only [List.map_cons, xors_cons] at ih ⊢
      rw [← ih]
      cases f a b <;> cases xors (bs.map (f a)) <;> cases xors (as.map fun a => f a b) <;> cases xors (bs.map _) <;> rfl

/-! ### Rounds -/

/-- move a column to the first round -/
def Column.down : Column → Column
  | .data q => .data q
  | .ancilla g ps => .ancilla { g with round := 0 } ps
  | .flag g i => .flag { g with round := 0 } i

/-- **Repeated rounds**, for all schedules: if every octagon keeps its schedule, an error of the memory
experiment gives an error of one round with at most as many faults. -/
theorem rounds_to_one {c₁ c : List Op} {P : Plan} {L R : Nat} (h₁ : Measures c₁ P L 1) (h : Measures c P L R) (hR : 0 < R)
    (x : Bool) (fixed : ∀ r a b, r < R → P.octagon r x a b = P.octagon 0 x a b) {F : List Fault} (hF : MemoryError L R x c F) :
    ∃ F₁, (RoundError L c₁ F₁ ∧ OddWeight (final c₁ F₁) x) ∧ cost F₁ ≤ cost F := by
  obtain ⟨C, c1, c2, c3, ys, log⟩ := memory_columns h hR hF
  obtain ⟨C, len, valid, quiet, ys, log⟩ := absorb _ C (Nat.le_refl _) c2 c3 ys log
  have oct : ∀ k ∈ C, ∀ g, k.gadget = some g → ∃ a b, g.face = .octagon a b := by
    intro k hk g e
    have sm := (valid k hk).2
    rw [Column.small, e, octagon_gadget e] at sm
    cases f : g.face with
    | octagon a b => exact ⟨a, b, rfl⟩
    | _ => rw [f] at sm; cases sm
  have cn (g : Gadget) (hr : g.round < R) (t : g.isX = x) (f : ∃ a b, g.face = .octagon a b) :
      P.cnots { g with round := 0 } = P.cnots g := by
    obtain ⟨a, b, f⟩ := f
    rw [octagon_cnots P f, octagon_cnots P (g := { g with round := 0 }) f, t, fixed g.round a b hr]
  have hits (k : Column) (q : Qubit) : k.down.hits (.data q) = k.hits (.data q) := by
    cases k with
    | data r => rfl
    | flag g i => rfl
    | ancilla g ps =>
      simp only [Column.down, Column.hits]
      congr 1
      apply List.countP_congr
      intro p _
      cases p <;> simp [Partner.wire]
  have tot (q : Qubit) : total (C.map Column.down) q = total C q := by
    unfold total
    rw [List.map_map]
    exact congrArg xors (List.map_congr_left fun k _ => hits k q)
  obtain ⟨F₁, f1, f2⟩ := error_of h₁ (s := x) (C := C.map Column.down) (ys := ys) (fun k hk => by
      obtain ⟨k, mem, rfl⟩ := List.mem_map.mp hk
      have v := (valid k mem).1
      cases k with
      | data q => exact v
      | flag g i =>
        refine ⟨⟨by simp, v.1.2⟩, v.2.1, ?_⟩
        rw [cn g v.1.1 v.2.1 (oct _ mem g rfl)]; exact v.2.2
      | ancilla g ps =>
        refine ⟨⟨by simp, v.1.2⟩, v.2.1, ?_⟩
        rw [cn g v.1.1 v.2.1 (oct _ mem g rfl)]; exact v.2.2)
    (fun g i => by
      by_cases r0 : g.round = 0
      · have each : ∀ k ∈ C, k.down.hits (.flag g i) = xors ((List.range R).map fun r => k.hits (.flag { g with round := r } i)) := by
          intro k hk
          have v := (valid k hk).1
          have go (y : Gadget) (hy : y.round < R) (H : Nat → Bool) (val : Bool)
              (yes : ({ y with round := 0 } = g) → H y.round = val) (no : ∀ r, ¬ (y = { g with round := r }) → H r = false)
              (none : ¬ ({ y with round := 0 } = g) → val = false) : val = xors ((List.range R).map H) := by
            by_cases e : { y with round := 0 } = g
            · have nd := List.nodup_range (n := R)
              have mem := List.mem_range.mpr hy
              rw [← yes e]
              have : ∀ l : List Nat, l.Nodup → y.round ∈ l → xors (l.map H) = H y.round := by
                intro l
                induction l with
                | nil => intro _ h; cases h
                | cons r l ih =>
                  intro nd m
                  obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
                  rw [List.map_cons, xors_cons]
                  by_cases er : r = y.round
                  · subst er
                    rw [xors_false (l := l.map H), Bool.xor_false]
                    intro z hz
                    obtain ⟨t, ht, rfl⟩ := List.mem_map.mp hz
                    refine no t fun e => fresh ?_
                    rw [e]; exact ht
                  · rw [no r fun e => er (by rw [e]), Bool.false_xor]
                    exact ih nd ((List.mem_cons.mp m).resolve_left fun h => er h.symm)
              exact (this _ nd mem).symm
            · rw [none e]
              refine (xors_false fun z hz => ?_).symm
              obtain ⟨r, _, rfl⟩ := List.mem_map.mp hz
              refine no r fun e' => e ?_
              rw [e']; cases g; simp only at r0; subst r0; rfl
          cases k with
          | data q => exact (xors_false fun z hz => by obtain ⟨r, _, rfl⟩ := List.mem_map.mp hz; rfl).symm
          | flag y j =>
            refine go y v.1.1 (fun r => decide (Wire.flag { g with round := r } i = .flag y j)) _ (fun e => ?_) (fun r ne => ?_) fun ne => ?_
            · subst e; simp [Column.down, Column.hits]
            · exact decide_eq_false fun e => ne (by cases e; rfl)
            · exact decide_eq_false fun e => ne (by cases e; rfl)
          | ancilla y ps =>
            refine go y v.1.1 (fun r => (Column.ancilla y ps).hits (.flag { g with round := r } i)) _ (fun e => ?_) (fun r ne => ?_) fun ne => ?_
            · subst e
              simp only [Column.down, Column.hits]
              congr 1
              apply List.countP_congr
              intro p _
              cases p <;> simp [Partner.wire]
            · exact Bool.eq_false_iff.mpr fun e => ne (ancilla_flag e).1
            · exact Bool.eq_false_iff.mpr fun e => ne (ancilla_flag e).1
        rw [List.map_map, show C.map ((fun k => k.hits (.flag g i)) ∘ Column.down) = _ from List.map_congr_left each, xors_swap]
        apply xors_false
        intro z hz
        obtain ⟨r, _, rfl⟩ := List.mem_map.mp hz
        exact quiet _ i
      · apply xors_false
        intro z hz
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hz
        obtain ⟨k, _, rfl⟩ := List.mem_map.mp hk
        refine Bool.eq_false_iff.mpr fun e => r0 ?_
        have := hits_gadget e
        cases k <;> cases this <;> rfl)
    (log.congr tot)
  exact ⟨F₁, f1, by rw [List.length_map] at f2; omega⟩

/-- **Separate halves**: if in some round the gadgets of type `x` run in a part of their own, an error of one round is an error of the
memory experiment with as many faults, for all schedules. -/
theorem one_to_rounds {c₁ c : List Op} {P : Plan} {L R r : Nat} (h₁ : Measures c₁ P L 1) (h : Measures c P L R) (hR : r < R)
    {x : Bool} (fixed : ∀ r a b, r < R → P.octagon r x a b = P.octagon 0 x a b) (sep : Separate c x r) {F₁ : List Fault}
    (hF : RoundError L c₁ F₁) (w : OddWeight (final c₁ F₁) x) : ∃ F, MemoryError L R x c F ∧ cost F ≤ cost F₁ := by
  obtain ⟨C, c1, c2, c3, ys, log⟩ := round_columns h₁ hF w
  obtain ⟨C, len, valid, quiet, ys, log⟩ := absorb _ C (Nat.le_refl _) c2 c3 ys log
  let up : Column → Column
    | .data q => .data q
    | .ancilla g ps => .ancilla { g with round := r } ps
    | .flag g i => .flag { g with round := r } i
  have oct : ∀ k ∈ C, ∀ g, k.gadget = some g → g.round = 0 ∧ ∃ a b, g.face = .octagon a b := by
    intro k hk g e
    refine ⟨round_zero (valid k hk).1 g e, ?_⟩
    have sm := (valid k hk).2
    rw [Column.small, e, octagon_gadget e] at sm
    cases f : g.face with
    | octagon a b => exact ⟨a, b, rfl⟩
    | _ => rw [f] at sm; cases sm
  have cn (g : Gadget) (t : g.isX = x) (f : g.round = 0 ∧ ∃ a b, g.face = .octagon a b) : P.cnots { g with round := r } = P.cnots g := by
    obtain ⟨z, a, b, f⟩ := f
    rw [octagon_cnots P f, octagon_cnots P (g := { g with round := r }) f, t, z, fixed r a b hR]
  have hits (k : Column) (q : Qubit) : (up k).hits (.data q) = k.hits (.data q) := by
    cases k with
    | data r => rfl
    | flag g i => rfl
    | ancilla g ps =>
      simp only [up, Column.hits]
      congr 1
      apply List.countP_congr
      intro p _
      cases p <;> simp [Partner.wire]
  have tot (q : Qubit) : total (C.map up) q = total C q := by
    unfold total
    rw [List.map_map]
    exact congrArg xors (List.map_congr_left fun k _ => hits k q)
  obtain ⟨F, f1, f2⟩ := halves h hR sep (C := C.map up) (ys := ys) (fun k hk => by
      obtain ⟨k, mem, rfl⟩ := List.mem_map.mp hk
      have v := (valid k mem).1
      cases k with
      | data q => exact ⟨v, fun g e => by cases e⟩
      | flag g i =>
        refine ⟨⟨⟨hR, v.1.2⟩, v.2.1, ?_⟩, fun g' e => by cases e; rfl⟩
        rw [cn g v.2.1 (oct _ mem g rfl)]; exact v.2.2
      | ancilla g ps =>
        refine ⟨⟨⟨hR, v.1.2⟩, v.2.1, ?_⟩, fun g' e => by cases e; rfl⟩
        rw [cn g v.2.1 (oct _ mem g rfl)]; exact v.2.2)
    (fun g i => by
      by_cases e : g.round = r
      · rw [List.map_map, ← quiet { g with round := 0 } i]
        refine congrArg xors (List.map_congr_left fun k hk => ?_)
        have o := oct k hk
        cases k with
        | data q => rfl
        | flag g' j =>
          have z := (o g' rfl).1
          obtain ⟨r1, s1, f1⟩ := g; obtain ⟨r2, s2, f2⟩ := g'
          simp only at e z; subst e z
          simp [up, Column.hits]
        | ancilla g' ps =>
          have z := (o g' rfl).1
          obtain ⟨r1, s1, f1⟩ := g; obtain ⟨r2, s2, f2⟩ := g'
          simp only at e z; subst e z
          simp only [Function.comp, up, Column.hits]
          congr 1
          apply List.countP_congr
          intro p _
          cases p <;> simp [Partner.wire]
      · refine xors_false fun b hb => ?_
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hb
        obtain ⟨k, _, rfl⟩ := List.mem_map.mp hk
        refine Bool.eq_false_iff.mpr fun t => e ?_
        have := hits_gadget t
        cases k <;> cases this <;> rfl)
    (log.congr tot)
  exact ⟨F, f1, by rw [List.length_map] at f2; omega⟩

/-! ### The circuit and the code -/

theorem mem_octagons {L : Nat} {f : Nat × Nat} : f ∈ octagons L ↔ f.1 + f.2 < L := by
  simp only [octagons, List.mem_flatMap, List.mem_map, List.mem_range]
  constructor
  · rintro ⟨a, _, b, _, rfl⟩; simp only; omega
  · exact fun h => ⟨f.1, by omega, f.2, by omega, rfl⟩

theorem octagons_nodup (L : Nat) : (octagons L).Nodup := by
  refine List.pairwise_flatMap.mpr ⟨fun a _ => ?_, List.nodup_range.imp fun ne x hx y hy e => ?_⟩
  · exact List.pairwise_map.mpr (List.nodup_range.imp fun ne e => ne (by cases e; rfl))
  · obtain ⟨_, _, rfl⟩ := List.mem_map.mp hx
    obtain ⟨_, _, rfl⟩ := List.mem_map.mp hy
    cases e; exact ne rfl

/-- Whether `e` and the faults `A` of all octagons together leave an error on `q`. -/
def together (L : Nat) (A : Nat × Nat → List Loc) (e : List Qubit) (q : Qubit) : Bool :=
  xors (e.map fun r => decide (q = r)) ^^ xors ((octagons L).map fun f => hits (errors (A f)) f.1 f.2 q)

theorem odd_count (l : List Qubit) (q : Qubit) : odd (l.count q) = xors (l.map fun r => decide (q = r)) := by
  rw [List.count, odd_countP]
  exact congrArg xors (List.map_congr_left fun r _ => by rw [Bool.eq_iff_iff, beq_iff_eq, decide_eq_true_eq]; exact eq_comm)

theorem errors_slot (A : List Loc) (i : Sharp.Slot) : (errors A).atSlot i = effect A (.d (number i)) := by cases i <;> rfl

theorem mem_left (a b : Nat) (A : List Loc) (q : Qubit) : q ∈ left a b A ↔ hits (errors A) a b q = true := by
  have eff (k : Nat) : odd (A.countP (·.hits (.d k))) = effect A (.d k) := odd_countP _ _
  simp only [left, eff, List.mem_map, List.mem_filter]
  constructor
  · rintro ⟨k, ⟨hk, e⟩, rfl⟩
    have hk : k < 8 := by simp at hk; omega
    rw [← number_slot hk, hits_slot, errors_slot, number_slot hk]; exact e
  · intro h
    rw [hits, decide_eq_true_eq, List.map_map] at h
    obtain ⟨i, hi, rfl⟩ := List.mem_map.mp h
    refine ⟨number i, ⟨by have := number_lt i; simp; omega, ?_⟩, (xy_number a b i).symm⟩
    rw [← errors_slot]; exact (List.mem_filter.mp hi).2

theorem odd_left (a b : Nat) (A : List Loc) (q : Qubit) : odd ((left a b A).count q) = hits (errors A) a b q := by
  have nd : (left a b A).Nodup := by
    refine List.pairwise_map.mpr (List.Pairwise.imp_of_mem ?_ ((by decide : [0,1,2,3,4,5,6,7].Nodup).filter _))
    intro j k hj hk ne e
    have hj := (List.mem_filter.mp hj).1
    have hk := (List.mem_filter.mp hk).1
    exact ne (vertex_inj (by simp at hj; omega) (by simp at hk; omega) e)
  rw [nd.count, Bool.eq_iff_iff, ← mem_left]
  split <;> simp [odd, *]

theorem odd_flat (l : List (Nat × Nat)) (A : Nat × Nat → List Loc) (q : Qubit) :
    odd ((l.flatMap fun f => left f.1 f.2 (A f)).count q) = xors (l.map fun f => hits (errors (A f)) f.1 f.2 q) := by
  induction l with
  | nil => rfl
  | cons f l ih => rw [List.flatMap_cons, List.count_append, odd_add, ih, odd_left, List.map_cons, xors_cons]

theorem adds_together (L : Nat) (A : Nat × Nat → List Loc) (e y : List Qubit) :
    Adds (e ++ (octagons L).flatMap fun f => left f.1 f.2 (A f)) y ↔ ∀ q, q ∈ y ↔ together L A e q = true := by
  refine forall_congr' fun q => ?_
  rw [List.count_append, odd_add, odd_flat, odd_count, together]

/-- **Reduction**, for any schedules: the least number of faults that cause a logical error is the least value of the
number of data errors `e` plus, for each octagon, the number of faults of one gadget that raise no flag, such that all together leave
a logical operator. -/
theorem reduction {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) (x : Bool) (n : Nat) :
    (∃ F, (RoundError L c F ∧ OddWeight (final c F) x) ∧ cost F ≤ n) ↔
      ∃ (A : Nat × Nat → List Loc) (e y : List Qubit),
        (∀ f ∈ octagons L, Quiet (P.octagon 0 x f.1 f.2) (A f)) ∧ (∀ q ∈ e, ∃ a : Face, a.On L ∧ q ∈ a.qubits) ∧
        Logical L y ∧ Adds (e ++ (octagons L).flatMap fun f => left f.1 f.2 (A f)) y ∧
        e.length + ((octagons L).map fun f => (A f).length).sum ≤ n := by
  simp only [adds_together, quiet_iff]
  constructor
  · rintro ⟨F, ⟨hF, w⟩, hn⟩
    obtain ⟨C, c1, c2, c3, ys, log⟩ := round_columns h hF w
    obtain ⟨C, len, valid, quiet, ys, log⟩ := absorb _ C (Nat.le_refl _) c2 c3 ys log
    let at' (f : Nat × Nat) : List Column := C.filter fun k => decide (k.octagon = some f)
    have own : ∀ f, ∀ k ∈ at' f, k.Valid P L 1 x ∧ k.octagon = some (f.1, f.2) := fun f k hk =>
      ⟨(valid k (List.mem_filter.mp hk).1).1, by simpa using (List.mem_filter.mp hk).2⟩
    have quietAt (f : Nat × Nat) : Silent (at' f) := silent_part _ quiet fun k _ k' _ a b g i e => Bool.eq_false_iff.mpr fun e' => by
      have h1 := octagon_gadget (hits_gadget e)
      have h2 := octagon_gadget (hits_gadget e')
      rw [h1] at a; rw [h2, a] at b
      cases b
    have locs (f : Nat × Nat) := locs_of (S := P.octagon 0 x f.1 f.2) (own f) (quietAt f) fun k hk g e => by
      obtain ⟨r, _, hr, hg, _⟩ := col_loc (own f k hk).1 (own f k hk).2
      rw [hg] at e; cases e
      obtain rfl : r = 0 := by omega
      rfl
    obtain ⟨e, he⟩ := only_data (C := C) fun k hk => (valid k (List.mem_filter.mp hk).1).2
    refine ⟨fun f => (locs f).choose, e, ys.map Sharp.xy, fun f _ => ⟨(locs f).choose_spec.2.1, (locs f).choose_spec.2.2.1⟩,
      fun q hq => ?_, (is_logical log.1).2, fun q => ?_, ?_⟩
    · have : Column.data q ∈ C.filter fun k => k.octagon.isNone := by rw [he]; exact List.mem_map.mpr ⟨q, hq, rfl⟩
      exact (valid _ (List.mem_filter.mp this).1).1
    · rw [← log.2 q]
      have p := partition_bits Column.octagon (octagons L) (octagons_nodup L) (·.hits (.data q)) C
        fun k hk f e => mem_octagons.mpr (octagon_on (valid k hk).1 e)
      change total C q = (total (C.filter fun k => k.octagon.isNone) q ^^ _) at p
      rw [p, he, total_data, together]
      have : ((octagons L).map fun f => xors ((C.filter fun k => decide (k.octagon = some f)).map (·.hits (.data q)))) =
          (octagons L).map fun f => hits (errors (locs f).choose) f.1 f.2 q := by
        refine List.map_congr_left fun f _ => ?_
        rw [(locs f).choose_spec.2.2.2]
        exact octagon_total (own f) q
      rw [this]
    · have count := partition_length Column.octagon (octagons L) (octagons_nodup L) C
      rw [he, List.length_map] at count
      have : ((octagons L).map fun f => ((locs f).choose).length) = (octagons L).map fun f => (at' f).length :=
        List.map_congr_left fun f _ => (locs f).choose_spec.1
      rw [this]
      change e.length + ((octagons L).map fun f => (at' f).length).sum ≤ _ at count
      omega
  · rintro ⟨A, e, y, ok, one, log, mem, hn⟩
    have each : ∀ l : List (Nat × Nat), (∀ f ∈ l, f ∈ octagons L) → ∃ C : List Column, C.length = (l.map fun f => (A f).length).sum ∧
        (∀ k ∈ C, k.Valid P L 1 x) ∧ Silent C ∧ ∀ q, total C q = xors (l.map fun f => hits (errors (A f)) f.1 f.2 q) := by
      intro l
      induction l with
      | nil => exact fun _ => ⟨[], rfl, by simp, fun _ _ => rfl, fun _ => rfl⟩
      | cons f l ih =>
        intro hl
        obtain ⟨C, c1, c2, c3, c4⟩ := ih fun f hf => hl f (List.mem_cons_of_mem _ hf)
        have hf := hl f (by simp)
        obtain ⟨B, b1, b2, b3, b4⟩ := cols_of (R := 1) (mem_octagons.mp hf) (by decide) (ok f hf).1 (ok f hf).2
        refine ⟨B ++ C, by simp [b1, c1], ?_, (silent_append c3).mpr b3, fun q => ?_⟩
        · intro k hk
          rcases List.mem_append.mp hk with hk | hk
          · exact (b2 k hk).1
          · exact c2 k hk
        · rw [total_append, c4, octagon_total b2, b4, List.map_cons, xors_cons]
    obtain ⟨C, c1, c2, c3, c4⟩ := each (octagons L) fun _ h => h
    obtain ⟨ys, i⟩ := logical_is log
    obtain ⟨F, f1, f2⟩ := error_of h (s := x) (C := C ++ e.map .data) (ys := ys) (fun k hk => by
        rcases List.mem_append.mp hk with hk | hk
        · exact c2 k hk
        · exact data_valid one k hk)
      ((silent_append (silent_data e)).mpr c3)
      (i.congr fun q => by
        rw [total_append, c4, total_data, Bool.eq_iff_iff, decide_eq_true_eq, mem, together, Bool.xor_comm])
    refine ⟨F, f1, ?_⟩
    rw [List.length_append, List.length_map, c1] at f2
    omega

/-! ### One octagon -/

/-- Whether faults `A` of the gadget of octagon `(a,b)` and data errors `e` leave an error on `q`. -/
def leaves (a b : Nat) (A : List Loc) (e : List Qubit) (q : Qubit) : Bool := hits (errors A) a b q ^^ xors (e.map fun r => decide (q = r))

theorem adds_leaves (a b : Nat) (A : List Loc) (e y : List Qubit) :
    Adds (left a b A ++ e) y ↔ ∀ q, q ∈ y ↔ leaves a b A e q = true := by
  refine forall_congr' fun q => ?_
  rw [List.count_append, odd_add, odd_left, odd_count, leaves]

/-- The condition of `Passes` in terms of the critical patterns of the octagon, with data errors on the octagon only. -/
theorem patterns_passes (S : Schedule) {L a b : Nat} (hl : a+b < L)
    (H : ∀ (A : List Loc) (e Y : List Qubit), Quiet S A → (∀ q ∈ e, q ∈ (Face.octagon a b).qubits) → Critical L a b Y →
      Adds (left a b A ++ e) Y → 4 ≤ A.length + e.length) : Passes S (a+b) (boundary L (a+b)) := by
  simp only [adds_leaves, quiet_iff] at H
  intro B onB quietB
  apply Classical.byContradiction
  intro no
  obtain ⟨Y, D, crit, ndD, onD, tot, lt⟩ := near_pattern hl no
  have := H B D Y ⟨onB, quietB⟩ onD crit fun q => by
    have := total_nodup ndD q
    rw [total_data] at this
    rw [leaves, this, ← tot, decide_eq_true_eq]
  omega

theorem passes_bound (S : Schedule) {L a b : Nat} (hl : a+b < L) (pass : Passes S (a+b) (boundary L (a+b))) (A : List Loc)
    (e y : List Qubit) (ok : Quiet S A) (one : ∀ q ∈ e, OnCode L q) (log : Logical L y) (add : Adds (left a b A ++ e) y) :
    2*L+3 ≤ A.length + e.length := by
  rw [adds_leaves] at add
  rw [quiet_iff] at ok
  let P : Plan := ⟨fun _ _ a' b' => if a' = a ∧ b' = b then S else article, fun g => g.face.qubits, fun _ => List.Perm.refl _⟩
  have here : P.octagon 0 true a b = S := if_pos ⟨rfl, rfl⟩
  have robust : ∀ a' b', a'+b' < L → Robust P L 1 true a' b' := by
    intro a' b' hl'
    by_cases e : a' = a ∧ b' = b
    · obtain ⟨rfl, rfl⟩ := e
      exact passes_robust (S := S) (fun _ _ => here) pass
    · exact passes_robust (S := article) (fun _ _ => if_neg e) ((valid_passes article L).mp (article_valid L) _ hl')
  obtain ⟨C, c1, c2, c3, c4⟩ := cols_of (P := P) (R := 1) (s := true) hl (by decide) (here ▸ ok.1) ok.2
  obtain ⟨ys, i⟩ := logical_is log
  have := columns_bound robust (C := C ++ e.map .data) (ys := ys) (fun k hk => by
      rcases List.mem_append.mp hk with hk | hk
      · exact (c2 k hk).1
      · exact data_valid one k hk) ((silent_append (silent_data e)).mpr c3)
    (i.congr fun q => by rw [total_append, octagon_total c2, c4, total_data, Bool.eq_iff_iff, decide_eq_true_eq, add, leaves])
  rwa [List.length_append, List.length_map, c1] at this

theorem bound_patterns (S : Schedule) {L a b : Nat}
    (H : ∀ (A : List Loc) (e y : List Qubit), Quiet S A → (∀ q ∈ e, OnCode L q) → Logical L y → Adds (left a b A ++ e) y →
      2*L+3 ≤ A.length + e.length) (A : List Loc) (e Y : List Qubit) (ok : Quiet S A) (one : ∀ q ∈ e, OnCode L q)
    (crit : Critical L a b Y) (add : Adds (left a b A ++ e) Y) : 4 ≤ A.length + e.length := by
  obtain ⟨nd, four, y, log, len, mem⟩ := crit
  rw [adds_leaves] at add
  let Z := y.filter fun q => !decide (q ∈ Y)
  have count : Y.length + Z.length = y.length := rest_length log.1 nd fun q hq => ((mem q).mp hq).1
  have ndZ : Z.Nodup := log.1.filter _
  have := H A (e ++ Z) y ok (fun q hq => by
      rcases List.mem_append.mp hq with hq | hq
      · exact one q hq
      · exact log.2.2.1 q (List.mem_filter.mp hq).1) log <| by
    rw [adds_leaves]
    intro q
    have t : leaves a b A (e ++ Z) q = (leaves a b A e q ^^ decide (q ∈ Z)) := by
      have := total_nodup ndZ q
      rw [total_data] at this
      rw [leaves, leaves, List.map_append, xors_append, this, Bool.xor_assoc]
    have hY : leaves a b A e q = decide (q ∈ Y) := by rw [Bool.eq_iff_iff, decide_eq_true_eq]; exact (add q).symm
    rw [t, hY]
    by_cases h1 : q ∈ Y
    · have h2 : q ∉ Z := fun h => by have := (List.mem_filter.mp h).2; simp [h1] at this
      simp [h1, h2, ((mem q).mp h1).1]
    · have h2 : q ∈ Z ↔ q ∈ y := by simp [Z, h1]
      simp [h1, h2]
  rw [List.length_append] at this
  omega

/-- **One octagon**: undetected faults `A` of one gadget and data errors `e` cause no logical error with
fewer than `2L+3` faults if and only if fewer than four of them, with data errors on the octagon, never leave a critical pattern. -/
theorem single_octagon (S : Schedule) {L a b : Nat} (hl : a+b < L) :
    (∀ (A : List Loc) (e y : List Qubit), Quiet S A → (∀ q ∈ e, OnCode L q) →
        Logical L y → Adds (left a b A ++ e) y → 2*L+3 ≤ A.length + e.length) ↔
      ∀ (A : List Loc) (e Y : List Qubit), Quiet S A → (∀ q ∈ e, q ∈ (Face.octagon a b).qubits) →
        Critical L a b Y → Adds (left a b A ++ e) Y → 4 ≤ A.length + e.length :=
  ⟨fun H A e Y ok one => bound_patterns S H A e Y ok fun q hq => ⟨.octagon a b, hl, one q hq⟩,
    fun H => passes_bound S hl (patterns_passes S hl H)⟩

/-- **Critical patterns decide the distance**, one gadget at a time. -/
theorem each_octagon {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) : Distance (RoundError L c) (2*L+3) ↔
    ∀ x a b, a+b < L → ∀ (A : List Loc) (e Y : List Qubit), Quiet (P.octagon 0 x a b) A →
      (∀ q ∈ e, q ∈ (Face.octagon a b).qubits) → Critical L a b Y → Adds (left a b A ++ e) Y → 4 ≤ A.length + e.length := by
  rw [round_iff h]
  constructor
  · intro robust x a b hl
    exact (single_octagon _ hl).mp (passes_bound _ hl (robust_passes hl (by decide) (robust x a b hl)))
  · intro H x a b hl
    refine passes_robust (S := P.octagon 0 x a b) (fun r hr => ?_) (patterns_passes _ hl (H x a b hl))
    obtain rfl : r = 0 := by omega
    rfl

/-! ### Columns -/

theorem bad_iff {P : Plan} {L : Nat} {x : Bool} {C : List Column} :
    Bad P L x C ↔ (∀ k ∈ C, k.Valid P L 1 x) ∧ Silent C ∧ ∃ ys, Is L (total C) ys := by
  unfold Bad Silent total
  simp only [odd_countP]
  refine and_congr_right fun _ => and_congr_right fun _ => ⟨fun ⟨y, log, h⟩ => ?_, fun ⟨ys, i⟩ => ?_⟩
  · obtain ⟨ys, i⟩ := logical_is log
    exact ⟨ys, i.congr fun q => by rw [Bool.eq_iff_iff, decide_eq_true_eq, h]⟩
  · exact ⟨ys.map Sharp.xy, (is_logical i.1).2, fun q => (i.2 q).symm⟩

/-- **Columns describe the circuit**: for each type of error, the smallest number of faults is the size of the smallest bad set. -/
theorem bad_columns {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) (x : Bool) (n : Nat) :
    (∃ F, (RoundError L c F ∧ OddWeight (final c F) x) ∧ cost F ≤ n) ↔ ∃ C, Bad P L x C ∧ C.length ≤ n := by
  simp only [bad_iff]
  constructor
  · rintro ⟨F, ⟨hF, w⟩, hn⟩
    obtain ⟨C, c1, c2, c3, c4⟩ := round_columns h hF w
    exact ⟨C, ⟨c2, c3, c4⟩, Nat.le_trans c1 hn⟩
  · rintro ⟨C, ⟨c1, c2, ys, i⟩, hn⟩
    obtain ⟨F, f1, f2⟩ := error_of h c1 c2 i
    exact ⟨F, f1, Nat.le_trans f2 hn⟩

/-- A schedule preserves the distance if and only if it is `d`-valid, for the columns of X errors. -/
theorem valid_columns {P : Plan} {L : Nat} {S : Schedule} (all : ∀ a b, P.octagon 0 true a b = S) :
    S.Valid L ↔ ∀ C, Bad P L true C → 2*L+3 ≤ C.length := by
  let P₀ : Plan := ⟨fun _ _ _ _ => S, fun g => g.face.qubits, fun _ => List.Perm.refl _⟩
  obtain ⟨c, hc, _⟩ := exists_circuit P L 1
  obtain ⟨c₀, h₀, _⟩ := exists_circuit P₀ L 1
  have same (x : Bool) (n : Nat) : (∃ F, (RoundError L c₀ F ∧ OddWeight (final c₀ F) x) ∧ cost F ≤ n) ↔ ∃ C, Bad P L true C ∧ C.length ≤ n := by
    rw [← bad_columns hc, reduction h₀, reduction hc]
    simp only [all]; rfl
  rw [← valid_any h₀ (fun _ _ => rfl) fun _ _ => .inl rfl]
  constructor
  · intro d C bad
    obtain ⟨F, f, le⟩ := (same true _).mpr ⟨C, bad, Nat.le_refl _⟩
    exact Nat.le_trans (d.2 F f.1) le
  · intro H
    refine distance_of (round_upper h₀) fun F hF => ?_
    obtain ⟨x, w⟩ := hF.2.2.2
    obtain ⟨C, bad, le⟩ := (same x _).mp ⟨F, ⟨hF, w⟩, Nat.le_refl _⟩
    exact Nat.le_trans (H C bad) le

end Spec
