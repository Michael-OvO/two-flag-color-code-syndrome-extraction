import Valid
import Halves

/-!
# Moving columns between rounds and separating circuit and code

The same column transfer proves both comparisons between one round and a
memory experiment with fixed octagon schedules. The reduction to local
faults below it allows arbitrary schedules.
-/
set_option autoImplicit false
namespace Spec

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
      simp only [Bool.xor_assoc, Bool.xor_left_comm]

/-! ### Rounds -/

/-- Keep the data and partners of a column and replace its round label. -/
def Column.toRound (r : Nat) : Column → Column
  | .data q => .data q
  | .ancilla g ps => .ancilla { g with round := r } ps
  | .flag g i => .flag { g with round := r } i

/-- Move a column to the first round. -/
def Column.down : Column → Column := Column.toRound 0

/-- Regroup by the original gadget before merging labels. For each new flag,
an old gadget contributes either its own silent flag sum or zero. -/
private theorem silent_toRound {C : List Column} (quiet : Silent C) (r : Nat) :
    Silent (C.map (Column.toRound r)) := by
  intro g i
  let pick (u : Gadget) := decide ({u with round := r} = g)
  rw [List.map_map,← silent_pool quiet pick i]
  apply congrArg xors
  refine List.map_congr_left fun k _ => ?_
  cases k with
  | data _ => rfl
  | flag y j => simp [Column.gadget,Column.hits,Column.toRound,pick,eq_comm]
  | ancilla y ps =>
    by_cases e : {y with round := r} = g
    · subst g
      simp only [Function.comp,Column.toRound,Column.gadget,Option.any,pick,
        Column.hits,decide_true,Bool.true_and]
      congr 1
      apply List.countP_congr
      intro p _
      cases p <;> simp [Partner.wire]
    · simp only [Function.comp, Column.toRound, Column.gadget, Option.any,
        pick, decide_eq_false e, Bool.false_and]
      exact Bool.eq_false_iff.mpr fun h => e (Option.some.inj (hits_gadget h))

/-- After absorbing small checks into data errors, all remaining gadgets are
octagons. Their columns can move to any round with the same schedules. -/
private theorem transfer_columns {P : Plan} {L M N r : Nat} {x : Bool} (hr : r < N)
    (fixed : ∀ i a b, i < M → P.octagon i x a b = P.octagon r x a b)
    {A : List Column} (ok : ∀ k ∈ A, k.Valid P L M x) (silent : Silent A)
    {ys : TwoFlag.Chain.Points} (logical : Is L (total A) ys) :
    ∃ C : List Column, C.length ≤ A.length ∧
      (∀ k ∈ C, k.Valid P L N x ∧ ∀ g, k.gadget = some g → g.round = r) ∧
      Silent C ∧ ∃ zs, Is L (total C) zs := by
  obtain ⟨C, len, valid, quiet, zs, log⟩ := absorb _ A (Nat.le_refl _) ok silent ys logical
  have cn {k : Column} (hk : k ∈ C) (g : Gadget) (tag : k.gadget = some g)
      (on : g.On L M) (gx : g.isX = x) : P.cnots { g with round := r } = P.cnots g := by
    have sm := (valid k hk).2
    rw [Column.small, tag, octagon_gadget tag] at sm
    cases e : g.face with
    | octagon a b =>
      rw [← e, octagon_cnots P e, octagon_cnots P (g := { g with round := r }) e,
        gx, fixed g.round a b on.1]
    | _ => rw [e] at sm; cases sm
  refine ⟨C.map (Column.toRound r), by simpa using len, ?_, silent_toRound quiet r,
    zs, log.congr fun q => ?_⟩
  · intro k hk
    obtain ⟨k, mem, rfl⟩ := List.mem_map.mp hk
    have v := (valid k mem).1
    cases k with
    | data q => exact ⟨v, fun _ e => by cases e⟩
    | flag g _ | ancilla g _ =>
      refine ⟨⟨⟨hr, v.1.2⟩, v.2.1, ?_⟩, fun _ e => by cases e; rfl⟩
      rw [cn mem g rfl v.1 v.2.1]
      exact v.2.2
  · rw [total, total, List.map_map]
    refine congrArg xors (List.map_congr_left fun k _ => ?_)
    cases k with
    | data _ | flag _ _ => rfl
    | ancilla g ps =>
      simp only [Function.comp, Column.toRound, Column.hits]
      congr 1
      apply List.countP_congr
      intro p _
      cases p <;> simp [Partner.wire]

/-- If each octagon keeps its schedule, a memory error gives an error
of one round with at most as many faults. -/
theorem rounds_to_one {c₁ c : List Op} {P : Plan} {L R : Nat} (h₁ : Measures c₁ P L 1) (h : Measures c P L R) (hR : 0 < R)
    (x : Bool) (fixed : ∀ r a b, r < R → P.octagon r x a b = P.octagon 0 x a b) {F : List Fault} (hF : MemoryError L R x c F) :
    ∃ F₁, (RoundError L c₁ F₁ ∧ OddWeight (final c₁ F₁) x) ∧ cost F₁ ≤ cost F := by
  obtain ⟨C, costC, ok, silent, ys, log⟩ := memory_columns h hR hF
  obtain ⟨D, len, valid, quiet, zs, i⟩ :=
    transfer_columns (by decide : 0 < 1) fixed ok silent log
  obtain ⟨F₁, err, bound⟩ := error_of h₁ (fun k m => (valid k m).1) quiet i
  exact ⟨F₁, err, Nat.le_trans bound (Nat.le_trans len costC)⟩

/-- In a separate half of a round, an error of one round gives a memory
error with at most as many faults. -/
theorem one_to_rounds {c₁ c : List Op} {P : Plan} {L R r : Nat} (h₁ : Measures c₁ P L 1) (h : Measures c P L R) (hR : r < R)
    {x : Bool} (fixed : ∀ r a b, r < R → P.octagon r x a b = P.octagon 0 x a b) (sep : Separate c x r) {F₁ : List Fault}
    (hF : RoundError L c₁ F₁) (w : OddWeight (final c₁ F₁) x) : ∃ F, MemoryError L R x c F ∧ cost F ≤ cost F₁ := by
  obtain ⟨C, costC, ok, silent, ys, log⟩ := round_columns h₁ hF w
  have same : ∀ i a b, i < 1 → P.octagon i x a b = P.octagon r x a b := by
    intro i a b hi
    rw [show i = 0 by omega, fixed r a b hR]
  obtain ⟨D, len, valid, quiet, zs, i⟩ := transfer_columns hR same ok silent log
  obtain ⟨F, err, bound⟩ := halves h hR sep valid quiet i
  exact ⟨F, err, Nat.le_trans bound (Nat.le_trans len costC)⟩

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

theorem errors_slot (A : List Loc) (i : Sharp.Slot) : (errors A).atSlot i = effect A (.d (number i)) := by cases i <;> rfl

private theorem left_corners (a b : Nat) (A : List Loc) :
    left a b A = corners a b (errors A).atSlot := by
  change ((Sharp.slots.map number).filter fun k => odd (A.countP (·.hits (.d k)))).map (vertex a b) = _
  simp only [List.filter_map, List.map_map, Function.comp_def, odd_countP, corners, funext (errors_slot A), effect]

theorem mem_left (a b : Nat) (A : List Loc) (q : Qubit) : q ∈ left a b A ↔ hits (errors A) a b q = true := by
  rw [left_corners, hits_corners, decide_eq_true_eq]

theorem odd_left (a b : Nat) (A : List Loc) (q : Qubit) : odd ((left a b A).count q) = hits (errors A) a b q := by
  rw [left_corners, hits_corners, odd_count, ← total_data, total_nodup (corners_nodup _ _ _)]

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
    obtain ⟨at', e, own, quietAt, data, bits, count⟩ :=
      octagon_groups valid quiet (octagons L) (octagons_nodup L) fun _ => mem_octagons.mpr
    have locs (f : Nat × Nat) := locs_of (S := P.octagon 0 x f.1 f.2) (own f) (quietAt f) fun k hk g e => by
      obtain ⟨r, _, hr, hg, _⟩ := col_loc (own f k hk).1 (own f k hk).2
      rw [hg] at e; cases e
      obtain rfl : r = 0 := by omega
      rfl
    refine ⟨fun f => (locs f).choose, e, ys.map Sharp.xy, fun f _ =>
      ⟨(locs f).choose_spec.2.1, (locs f).choose_spec.2.2.1⟩, data, (is_logical log.1).2, fun q => ?_, ?_⟩
    · rw [← log.2 q, bits, together]
      simp only [fun f => (locs f).choose_spec.2.2.2]
    · simp only [fun f => (locs f).choose_spec.1]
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

end Spec
