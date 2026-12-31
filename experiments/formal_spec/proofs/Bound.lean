import Lower

/-! The octagons: from columns to the price tables of `Blocks.lean`. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points Move Mask Pays orient boundary Addr)

theorem silent_append {C D : List Column} (h : Silent D) : Silent (C ++ D) ↔ Silent C := by
  unfold Silent
  simp only [List.map_append, xors_append, h _ _, Bool.xor_false]

theorem silent_data (E : List Qubit) : Silent (E.map .data) := by
  intro g i
  exact xors_false (by simp [Column.hits])

/-- The columns of a set of gadgets are silent on their own. -/
theorem silent_part {C : List Column} (p : Column → Bool) (hs : Silent C)
    (h : ∀ k ∈ C, ∀ k' ∈ C, p k = true → p k' = false → ∀ g i, k.hits (.flag g i) = true → k'.hits (.flag g i) = false) :
    Silent (C.filter p) := by
  intro g i
  refine Bool.eq_false_iff.mpr fun t => ?_
  obtain ⟨k, hk, e⟩ := List.mem_map.mp (xors_true t)
  obtain ⟨m, a⟩ := List.mem_filter.mp hk
  rw [xors_drop p _ C (fun k' m' b => h k m k' m' a b g i e), hs g i] at t
  cases t

theorem hits_gadget {k : Column} {g : Gadget} {i : Nat} (h : k.hits (.flag g i) = true) : k.gadget = some g := by
  cases k with
  | data q => simp [Column.hits] at h
  | flag g' j => simp only [Column.hits, Wire.flag.injEq, decide_eq_true_eq] at h; rw [Column.gadget, h.1]
  | ancilla g' ps => rw [Column.gadget, (ancilla_flag h).1]

/-- Flags are local, so selecting or discarding whole gadgets preserves silence. -/
theorem silent_by_gadget {A : List Column} (h : Silent A) (f : Option Gadget → Bool) :
    Silent (A.filter fun k => f k.gadget) := by
  refine silent_part _ h fun _ _ _ _ a b _ _ hit => Bool.eq_false_iff.mpr fun hit' => ?_
  rw [hits_gadget hit] at a
  rw [hits_gadget hit', a] at b
  cases b

theorem octagon_gadget {k : Column} {g : Gadget} (h : k.gadget = some g) :
    k.octagon = match g.face with | .octagon a b => some (a, b) | _ => none := by
  cases k <;> cases h <;> rfl

/-- All weight-4 gadgets can be removed. -/
theorem absorb {P : Plan} {L R : Nat} {s : Bool} (n : Nat) : ∀ (C : List Column), (C.filter Column.small).length ≤ n →
    (∀ k ∈ C, k.Valid P L R s) → Silent C → ∀ ys, Is L (total C) ys →
    ∃ C', C'.length ≤ C.length ∧ (∀ k ∈ C', k.Valid P L R s ∧ k.small = false) ∧ Silent C' ∧ ∃ zs, Is L (total C') zs := by
  induction n using Nat.strongRecOn with
  | ind n ih =>
    intro C h v qu ys hy
    by_cases none : ∀ k ∈ C, k.small = false
    · exact ⟨C, Nat.le_refl _, fun k hk => ⟨v k hk, none k hk⟩, qu, ys, hy⟩
    simp only [Classical.not_forall, Bool.not_eq_false] at none
    obtain ⟨k, hk, sm⟩ := none
    obtain ⟨g, hg⟩ : ∃ g, k.gadget = some g := Option.isSome_iff_exists.mp (by simp [Column.small] at sm; exact sm.1)
    have ne : ∀ a b, g.face ≠ .octagon a b := by
      intro a b e
      simp [Column.small, octagon_gadget hg, e] at sm
    have on := ((v k hk).owned hg).1
    let pick (o : Option Gadget) := decide (o = some g)
    let p (k : Column) := pick k.gadget
    have qa := silent_by_gadget qu pick
    have qb := silent_by_gadget qu (fun o => !pick o)
    obtain ⟨E, c, e1, e2, e3⟩ := absorb_gadget on ne (C.filter p)
      (fun k hk => ⟨v k (List.mem_filter.mp hk).1, of_decide_eq_true (List.mem_filter.mp hk).2⟩) qa
    have len := split_length p C
    -- Replacing g by plain data removes at least k from the small columns.
    have small' : ((E.map Column.data ++ C.filter fun k => !p k).filter Column.small).length < n := by
      have swap : (C.filter fun k => !p k).filter Column.small = (C.filter Column.small).filter fun k => !p k := by
        rw [List.filter_filter, List.filter_filter]
        exact List.filter_congr fun k _ => Bool.and_comm _ _
      rw [List.filter_append, swap]
      have data : (E.map Column.data).filter Column.small = [] := by
        simp [List.filter_map, Function.comp_def, Column.small, Column.gadget]
      rw [data, List.nil_append]
      exact Nat.lt_of_lt_of_le (List.length_filter_lt_length_iff_exists.mpr
        ⟨k, List.mem_filter.mpr ⟨hk, sm⟩, by simp [p, pick, hg]⟩) h
    have valid : ∀ k ∈ E.map Column.data ++ C.filter fun k => !p k, k.Valid P L R s := by
      intro k hk
      rcases List.mem_append.mp hk with hk | hk
      · obtain ⟨q, hq, rfl⟩ := List.mem_map.mp hk
        exact ⟨g.face, on.2, e2 q hq⟩
      · exact v k (List.mem_filter.mp hk).1
    have new : ∃ zs, Is L (total (E.map Column.data ++ C.filter fun k => !p k)) zs := by
      have tot (q : Qubit) : total C q = (total (E.map Column.data ++ C.filter fun k => !p k) q ^^
          (c && decide (q ∈ g.face.qubits))) := by
        rw [total_filter p, e3, total_append, Bool.xor_right_comm]
      cases c with
      | false => exact ⟨ys, hy.1, fun q => by rw [← hy.2, tot]; simp⟩
      | true =>
        obtain ⟨zs, hz⟩ := hy.check on.2
        exact ⟨zs, hz.1, fun q => by rw [← hz.2]; simp [tot]⟩
    obtain ⟨zs, hz⟩ := new
    obtain ⟨C', c1, c2⟩ := ih _ small' _ (Nat.le_refl _) valid ((silent_append qb).mpr (silent_data E)) zs hz
    refine ⟨C', ?_, c2⟩
    simp only [List.length_append, List.length_map] at c1
    omega

/-! ### One octagon -/

/-- The data errors of a set of columns on the corners of an octagon. -/
def maskOf (C : List Column) (a b : Nat) : Mask :=
  ⟨total C (vertex a b 0), total C (vertex a b 1), total C (vertex a b 2), total C (vertex a b 3),
   total C (vertex a b 4), total C (vertex a b 5), total C (vertex a b 6), total C (vertex a b 7)⟩

theorem mask_slot (C : List Column) (a b : Nat) (i : Sharp.Slot) : (maskOf C a b).atSlot i = total C (vertex a b (number i)) := by
  cases i <;> rfl

/-- **The condition on one octagon**: the undetected faults of its gadgets of type `s`, in all rounds together,
are at least as many as the largest gain they can bring to a chain of data errors.  `Pays` is the test with the critical
patterns; the labels of the corners are reflected in every second row. -/
def Robust (P : Plan) (L R : Nat) (s : Bool) (a b : Nat) : Prop :=
  ∀ A : List Column, (∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) → Silent A →
    Pays (orient (a+b) (maskOf A a b)) A.length (boundary L (a+b))

/-- The corners `k` of octagon `(a,b)` with `p k`. -/
def corners (a b : Nat) (p : Sharp.Slot → Bool) : List Qubit := (Sharp.slots.filter p).map fun k => vertex a b (number k)

theorem mem_corners (a b : Nat) (p : Sharp.Slot → Bool) (k : Sharp.Slot) : vertex a b (number k) ∈ corners a b p ↔ p k = true := by
  rw [corners, List.mem_map]
  constructor
  · rintro ⟨j, hj, e⟩
    have := vertex_inj (number_lt j) (number_lt k) e
    have : j = k := by rw [← slot_number j, ← slot_number k, this]
    exact this ▸ (List.mem_filter.mp hj).2
  · exact fun h => ⟨k, List.mem_filter.mpr ⟨by cases k <;> decide, h⟩, rfl⟩

theorem corners_nodup (a b : Nat) (p : Sharp.Slot → Bool) : (corners a b p).Nodup :=
  ((by decide : Sharp.slots.Nodup).filter _).map _ fun j k ne e => ne (by
    have := vertex_inj (number_lt j) (number_lt k) e
    rw [← slot_number j, ← slot_number k, this])

theorem of_corner {a b : Nat} {q : Qubit} (h : q ∈ (Face.octagon a b).qubits) : ∃ k : Sharp.Slot, q = vertex a b (number k) := by
  obtain ⟨k, hk, rfl⟩ := List.mem_map.mp h
  have hk : k < 8 := by simp at hk; omega
  exact ⟨slot k, by rw [number_slot hk]⟩

theorem boundary_cast (L a b : Nat) : decide ((a : Int) + b + 1 = L) = boundary L (a+b) := by
  simp only [boundary, decide_eq_decide]
  omega

theorem chosen_mod (r : Nat) (n : Bool) (i : TwoFlag.Chain.Slot) (neg : Bool) :
    TwoFlag.Chain.chosen r n i neg = TwoFlag.Chain.chosen (r % 2) n i neg := by
  unfold TwoFlag.Chain.chosen Sharp.orient
  have : ((r : Int) + 0) % 2 = 0 ↔ (((r % 2 : Nat) : Int) + 0) % 2 = 0 := by omega
  simp only [this]

def hits (E : Mask) (a b : Nat) (q : Qubit) : Bool :=
  decide (q ∈ ((Sharp.slots.filter E.atSlot).map (Sharp.atOct a b)).map Sharp.xy)

theorem hits_corners (E : Mask) (a b : Nat) (q : Qubit) :
    hits E a b q = decide (q ∈ corners a b E.atSlot) := by
  simp only [hits, corners, List.map_map, Function.comp_def, xy_number]

theorem hits_slot (E : Mask) (a b : Nat) (i : Sharp.Slot) : hits E a b (vertex a b (number i)) = E.atSlot i := by
  rw [hits_corners, Bool.eq_iff_iff, decide_eq_true_eq, mem_corners]

private theorem at_octagon {P : Plan} {L R : Nat} {s : Bool} {k : Column} {f : Nat × Nat}
    (v : k.Valid P L R s) (e : k.octagon = some f) :
    f.1 + f.2 < L ∧ ∀ {q}, k.hits (.data q) = true → q ∈ (Face.octagon f.1 f.2).qubits := by
  obtain ⟨g, hg⟩ : ∃ g, k.gadget = some g := by cases k <;> simp [Column.gadget, Column.octagon] at e ⊢
  obtain ⟨⟨_, on⟩, data⟩ := v.owned hg
  rw [octagon_gadget hg] at e
  split at e
  · rename_i face; cases e
    rw [face] at on data
    exact ⟨on, data⟩
  · cases e

theorem octagon_total {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} {A : List Column}
    (h : ∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) (q : Qubit) : total A q = hits (maskOf A a b) a b q := by
  by_cases on : ∃ i, q = vertex a b (number i)
  · obtain ⟨i, rfl⟩ := on
    rw [hits_slot, mask_slot]
  rw [hits_corners, decide_eq_false (by
    intro hq
    obtain ⟨i, _, rfl⟩ := List.mem_map.mp hq
    exact on ⟨i, rfl⟩)]
  refine Bool.eq_false_iff.mpr fun t => on ?_
  obtain ⟨k, hk, hit⟩ := List.mem_map.mp (xors_true t)
  exact of_corner ((at_octagon (h k hk).1 (h k hk).2).2 hit)

/-! ### All octagons together -/

theorem act_bits (ms : List (Nat × Nat)) (v : Nat × Nat → Mask) (xs : Points) (q : Qubit) :
    decide (q ∈ (ms.foldl (fun ps f => Move.act ps ⟨f.1, f.2, v f⟩) xs).map Sharp.xy) =
      (decide (q ∈ xs.map Sharp.xy) ^^ xors (ms.map fun f => hits (v f) f.1 f.2 q)) := by
  induction ms generalizing xs with
  | nil => simp
  | cons f ms ih =>
    have h : decide (q ∈ (Move.act xs ⟨f.1, f.2, v f⟩).map Sharp.xy) =
        (decide (q ∈ xs.map Sharp.xy) ^^ hits (v f) f.1 f.2 q) := by
      unfold hits
      by_cases on : ∃ p, Sharp.xy p = q
      · obtain ⟨p, rfl⟩ := on
        have m (zs : Points) : decide (Sharp.xy p ∈ zs.map Sharp.xy) = decide (p ∈ zs) := decide_eq_decide.mpr mem_xy
        rw [m, m, m, Bool.eq_iff_iff, decide_eq_true_eq, Move.act, Sharp.xorBlock_mem]
        by_cases h : p ∈ xs <;> simp [h]
      · have no : ∀ zs : Points, q ∉ zs.map Sharp.xy := fun zs hm => by
          obtain ⟨p, _, e⟩ := List.mem_map.mp hm
          exact on ⟨p, e⟩
        simp only [no, decide_false, Bool.false_xor]
    rw [List.foldl_cons, ih, h, List.map_cons, xors_cons, Bool.xor_assoc]

/-- Cancel the octagon moves. Every remaining point must occur in the
data list, whose entries can therefore pay for the residual support. -/
theorem residual_length (keys : List (Nat × Nat)) (v : Nat × Nat → Mask) (ys : Points) (E : List Qubit)
    (nd : (keys.foldl (fun ps f => Move.act ps ⟨f.1, f.2, v f⟩) ys).Nodup)
    (bits : ∀ q, decide (q ∈ ys.map Sharp.xy) = (xors (E.map fun r => decide (q = r)) ^^
      xors (keys.map fun f => hits (v f) f.1 f.2 q))) :
    (keys.foldl (fun ps f => Move.act ps ⟨f.1, f.2, v f⟩) ys).length ≤ E.length := by
  rw [← List.length_map (f := Sharp.xy)]
  refine sub_length (xy_nodup nd) fun q hq => ?_
  have act := act_bits keys v ys q
  rw [decide_eq_true hq, bits, Bool.xor_assoc, Bool.xor_self, Bool.xor_false] at act
  obtain ⟨r, hr, e⟩ := List.mem_map.mp (xors_true act.symm)
  rw [of_decide_eq_true e]
  exact hr

/-- Grouping by a list of distinct keys permutes the selected columns.
The unlabelled group is retained even when there are no keys. -/
private theorem regroup {α β : Type} [DecidableEq β] (key : α → Option β) (C : List α) {keys : List β}
    (nd : keys.Nodup) : ((keys.flatMap fun b => C.filter fun k => decide (key k = some b)) ++
      C.filter fun k => (key k).isNone).Perm (C.filter fun k => decide (key k ∈ none :: keys.map some)) := by
  induction keys with
  | nil => simp [show ∀ o : Option β, decide (o = none) = o.isNone by intro o; cases o <;> simp]
  | cons b bs ih =>
    obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
    rw [List.flatMap_cons, List.append_assoc]
    refine (List.Perm.append_left _ (ih nd)).trans ?_
    have p := List.filter_append_perm (fun k => decide (key k = some b))
      (C.filter fun k => decide (key k ∈ none :: (b :: bs).map some))
    rw [List.filter_filter, List.filter_filter] at p
    apply List.Perm.trans _ p
    apply List.Perm.append <;> apply List.Perm.of_eq <;> apply List.filter_congr <;>
      intro k _ <;> by_cases e : key k = some b <;> simp [e, fresh]

theorem partition_bits {α β : Type} [DecidableEq β] (key : α → Option β) (keys : List β) (nd : keys.Nodup) (f : α → Bool)
    (C : List α) (h : ∀ k ∈ C, ∀ b, key k = some b → b ∈ keys) :
    xors (C.map f) = (xors ((C.filter fun k => (key k).isNone).map f) ^^
      xors (keys.map fun b => xors ((C.filter fun k => decide (key k = some b)).map f))) := by
  have full : C.filter (fun k => decide (key k ∈ none :: keys.map some)) = C :=
    List.filter_eq_self.mpr fun k hk => by
      cases e : key k with
      | none => simp
      | some b => simp [h k hk b e]
  have p := regroup key C nd
  rw [full] at p
  rw [← xors_perm (p.map f), List.map_append, xors_append, Bool.xor_comm]
  congr 1
  clear p full h nd
  induction keys <;> simp_all

theorem partition_length {α β : Type} [DecidableEq β] (key : α → Option β) (keys : List β) (nd : keys.Nodup)
    (C : List α) : (C.filter fun k => (key k).isNone).length +
      (keys.map fun b => (C.filter fun k => decide (key k = some b)).length).sum ≤ C.length := by
  have h := (regroup key C nd).length_eq
  rw [List.length_append, List.length_flatMap, Nat.add_comm] at h
  exact Nat.le_trans (Nat.le_of_eq h) (List.length_filter_le _ _)

theorem score_small (v : Mask) (n : Bool) (i : TwoFlag.Chain.Slot) :
    -4 ≤ TwoFlag.Chain.score v n i ∧ TwoFlag.Chain.score v n i ≤ 4 := by
  -- The score adds four bits and subtracts the four remaining bits.
  have unit (b : Bool) := And.intro (TwoFlag.Chain.bit_nonneg b) (TwoFlag.Chain.bit_le_one b)
  have := unit v.v0; have := unit v.v1; have := unit v.v2; have := unit v.v3
  have := unit v.v4; have := unit v.v5; have := unit v.v6; have := unit v.v7
  cases n <;> cases i <;>
    simp only [TwoFlag.Chain.score, TwoFlag.Chain.extra, Mask.weight,
      if_true, Bool.false_eq_true, if_false] <;> omega

theorem octagon_on {P : Plan} {L R : Nat} {s : Bool} {k : Column} (v : k.Valid P L R s) {f : Nat × Nat} (e : k.octagon = some f) :
    f.1 + f.2 < L := (at_octagon v e).1

/-- With no gadget owners, every column is a data column. -/
theorem data_of_none {C : List Column} (h : ∀ k ∈ C, k.gadget = none) :
    ∃ E : List Qubit, C = E.map .data := by
  let qubit : Column → Qubit := fun | .data q => q | _ => default
  refine ⟨C.map qubit, ?_⟩
  rw [List.map_map]
  refine (List.map_id _).symm.trans (List.map_congr_left fun k hk => ?_)
  have none := h k hk
  cases k <;> cases none <;> rfl

theorem only_data {C : List Column} (h : ∀ k ∈ C.filter fun k => k.octagon.isNone, k.small = false) :
    ∃ E : List Qubit, (C.filter fun k => k.octagon.isNone) = E.map .data := by
  refine data_of_none fun k hk => ?_
  have sm := h k hk
  simpa [Column.small, (List.mem_filter.mp hk).2] using sm

/-- Split the remaining errors into data sites and one silent list per
octagon. Both the distance bound and the exact reduction use this split. -/
theorem octagon_groups {P : Plan} {L R : Nat} {s : Bool} {C : List Column}
    (valid : ∀ k ∈ C, k.Valid P L R s ∧ k.small = false) (quiet : Silent C)
    (keys : List (Nat × Nat)) (nd : keys.Nodup) (all : ∀ j : Nat × Nat, j.1+j.2 < L → j ∈ keys) :
    ∃ (cols : Nat × Nat → List Column) (E : List Qubit),
      (∀ j, ∀ k ∈ cols j, k.Valid P L R s ∧ k.octagon = some j) ∧
      (∀ j, Silent (cols j)) ∧ (∀ q ∈ E, OnCode L q) ∧
      (∀ q, total C q = (xors (E.map fun r => decide (q = r)) ^^
        xors (keys.map fun j => hits (maskOf (cols j) j.1 j.2) j.1 j.2 q))) ∧
      E.length + (keys.map fun j => (cols j).length).sum ≤ C.length := by
  let cols (j : Nat × Nat) := C.filter fun k => decide (k.octagon = some j)
  have own : ∀ j, ∀ k ∈ cols j, k.Valid P L R s ∧ k.octagon = some j := fun _ k hk =>
    ⟨(valid k (List.mem_filter.mp hk).1).1, of_decide_eq_true (List.mem_filter.mp hk).2⟩
  obtain ⟨E, data⟩ := only_data (C := C) fun k hk => (valid k (List.mem_filter.mp hk).1).2
  refine ⟨cols, E, own, fun j => silent_part _ quiet ?_, ?_, fun q => ?_, ?_⟩
  · intro k _ k' _ a b g i e
    refine Bool.eq_false_iff.mpr fun e' => ?_
    rw [octagon_gadget (hits_gadget e)] at a
    rw [octagon_gadget (hits_gadget e'), a] at b
    cases b
  · intro q hq
    have h : Column.data q ∈ C.filter fun k => k.octagon.isNone := data.symm ▸ List.mem_map_of_mem hq
    exact (valid _ (List.mem_filter.mp h).1).1
  · have bits := partition_bits Column.octagon keys nd (·.hits (.data q)) C
      fun k hk j e => all j (octagon_on (valid k hk).1 e)
    rw [data] at bits
    change total C q = (total (E.map .data) q ^^ xors (keys.map fun j => total (cols j) q)) at bits
    simpa only [total_data, fun j => octagon_total (own j)] using bits
  · have count := partition_length Column.octagon keys nd C
    rwa [data, List.length_map] at count

open TwoFlag.Chain (Tables Legal Uniq allCells atFace cell cell_mem cells_nodup
  dist fold_valid normMask normMask_row)

/-- Only masks used by the moves need prices. At every other entry four
always suffices, because a score is a difference of two four-bit sums. -/
theorem selected_prices {L : Nat} {pays : Mask → Int → Bool → Prop}
    (ms : List Move) (n : Addr → Int) (four : ∀ v e, pays v 4 e)
    (paid : ∀ f, cell L f → pays (normMask f (atFace ms f)) (n f) (decide (f.1 + f.2 + 1 = (L : Int)))) :
    ∃ K : Tables, (∀ f, cell L f → ∀ v, pays (normMask f v) (K f v) (decide (f.1 + f.2 + 1 = (L : Int)))) ∧
      ∀ f, K f (atFace ms f) = n f := by
  classical
  refine ⟨fun f v => if v = atFace ms f then n f else 4, fun f hf v => ?_, fun _ => if_pos rfl⟩
  dsimp only
  split
  · subst v; exact paid f hf
  · exact four _ _

/-- With a common price function, sum the prices directly over moves. -/
theorem move_bound {L : Nat} (hL : 1 ≤ L) {ys : Points} {ms : List Move}
    (log : Sharp.logical L 0 ys) (legal : Legal L ms) (uniq : Uniq ms)
    (fee : Mask → Int) (zero : fee TwoFlag.Chain.zeroMask = 0)
    (paid : ∀ f, cell L f → atFace ms f ≠ TwoFlag.Chain.zeroMask →
      Pays (normMask f (atFace ms f)) (fee (atFace ms f)) (decide (f.1 + f.2 + 1 = (L : Int)))) :
    dist L ≤ ((ms.foldl Move.act ys).length : Int) + (ms.map fun u => fee u.error).sum := by
  have pay (f) (hf : cell L f) : Pays (normMask f (atFace ms f)) (fee (atFace ms f)) (decide (f.1 + f.2 + 1 = (L : Int))) := by
    by_cases e : atFace ms f = TwoFlag.Chain.zeroMask
    · rw [e, zero]
      intro n _ i
      unfold normMask
      split <;> cases n <;> cases i <;> decide
    · exact paid f hf e
  obtain ⟨K, ok, cost⟩ := selected_prices ms (fun f => fee (atFace ms f)) (fun _ _ _ _ _ => score_small _ _ _) pay
  have h := TwoFlag.Chain.bound_at hL K ok log legal uniq
  simpa only [cost, TwoFlag.Chain.cost_sum zero legal uniq _ (cells_nodup L) (cell_mem L)] using h

/-- Convert a bound on priced moves to a bound on physical columns.
Aggregate all rounds at each octagon. Its columns pay for a single move,
and the remaining data columns pay for the residual support. -/
theorem columns_bound_of {P : Plan} {L R : Nat} {s : Bool}
    (pays : Mask → Int → Bool → Prop) (target : Nat)
    (base : L = 0 → target ≤ 3)
    (four : ∀ v e, pays v 4 e)
    (bound : 1 ≤ L → ∀ K : Tables,
      (∀ f, cell L f → ∀ v, pays (normMask f v) (K f v) (decide (f.1 + f.2 + 1 = (L : Int)))) →
      ∀ {ys : Points} {ms : List Move}, Sharp.logical L 0 ys → Legal L ms → Uniq ms →
      (target : Int) ≤ ((ms.foldl Move.act ys).length : Int) +
        ((allCells L).map fun f => K f (atFace ms f)).sum)
    (hr : ∀ a b, a+b < L → ∀ A : List Column,
      (∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a,b)) → Silent A →
      pays (orient (a+b) (maskOf A a b)) A.length (boundary L (a+b)))
    {C : List Column} (valid : ∀ k ∈ C, k.Valid P L R s) (quiet : Silent C)
    {ys : Points} (log : Is L (total C) ys) : target ≤ C.length := by
  obtain ⟨C, len, valid, quiet, ys, log⟩ := absorb _ C (Nat.le_refl _) valid quiet ys log
  refine Nat.le_trans ?_ len
  -- Each octagon receives a single move recording its aggregate mask across rounds.
  let key (f : Addr) := (f.1.toNat, f.2.toNat)
  let keys := (allCells L).map key
  let addr (j : Nat × Nat) : Addr := (j.1, j.2)
  have back (f : Addr) (hf : cell L f) : addr (key f) = f :=
    Prod.ext (Int.toNat_of_nonneg hf.1) (Int.toNat_of_nonneg hf.2.1)
  have pos : keys.map addr = allCells L := by
    rw [List.map_map]
    exact (List.map_congr_left (g := id) fun f hf => back f ((cell_mem L f).mp hf)).trans (List.map_id _)
  have nd : keys.Nodup :=
    List.Pairwise.of_map addr (fun _ _ ne e => ne (congrArg _ e)) (pos ▸ cells_nodup L)
  obtain ⟨cols, E, own, silent, _, bits, count⟩ := octagon_groups valid quiet keys nd fun j h =>
    List.mem_map.mpr ⟨addr j, (cell_mem L _).mpr (by simp only [cell, addr]; omega), by simp [key, addr]⟩
  let v (j : Nat × Nat) := maskOf (cols j) j.1 j.2
  let move (j : Nat × Nat) : Move := ⟨j.1, j.2, v j⟩
  let ms := keys.map move
  have loc : ms.map Move.pos = allCells L := by rw [List.map_map]; exact pos
  have legal : Legal L ms := by
    intro u hu
    rw [← cell_mem, ← loc]
    exact List.mem_map_of_mem hu
  have uniq : Uniq ms := by rw [Uniq, loc]; exact cells_nodup L
  have atf (l : List (Nat × Nat)) (f : Addr) (hf : f ∈ l.map addr) :
      atFace (l.map move) f = v (key f) := by
    induction l with
    | nil => cases hf
    | cons j l ih =>
      rw [List.map_cons, atFace]
      split
      · rename_i e; subst f; simp [key, move, Move.pos]
      · rename_i ne; exact ih ((List.mem_cons.mp hf).resolve_left (Ne.symm ne))
  let n (f : Addr) := (cols (key f)).length
  have paid (f) (hf : cell L f) :
      pays (normMask f (atFace ms f)) (n f) (decide (f.1 + f.2 + 1 = (L : Int))) := by
    rw [atf keys f (by rw [pos, cell_mem]; exact hf), ← back f hf]
    simp only [key, addr, n, Int.toNat_natCast, normMask_row, boundary_cast]
    exact hr _ _ (by unfold cell at hf; omega) _ (own _) (silent _)
  have small : (ms.foldl Move.act ys).length ≤ E.length := by
    rw [List.foldl_map]
    refine residual_length keys v ys E ?_ fun q => ?_
    · simpa only [ms, move, List.foldl_map] using (fold_valid legal log.1.1 log.1.2.1).1
    · rw [← bits]
      exact Bool.eq_iff_iff.mpr (decide_eq_true_iff.trans (log.2 q).symm)
  simp only [keys, List.map_map, Function.comp_def] at count
  change E.length + ((allCells L).map n).sum ≤ C.length at count
  by_cases hL : L = 0
  · subst L
    have empty : allCells 0 = [] := rfl
    simp only [ms, keys, empty, List.map_nil, List.foldl_nil] at small
    have three := TwoFlag.Chain.logical_three (L := 0) log.1
    have goal := base rfl
    omega
  obtain ⟨K, fair, cost⟩ := selected_prices ms (fun f => n f) four paid
  have main := bound (by omega) K fair log.1 legal uniq
  have cast (fs : List Addr) : (fs.map fun f => (n f : Int)).sum = ((fs.map n).sum : Int) := by
    induction fs with
    | nil => rfl
    | cons _ _ ih => simp [ih]
  simp only [cost, cast] at main
  omega

/-- Robust octagons preserve the full distance `2L+3`. -/
theorem columns_bound {P : Plan} {L R : Nat} {s : Bool} (hr : ∀ a b, a+b < L → Robust P L R s a b)
    {C : List Column} (valid : ∀ k ∈ C, k.Valid P L R s) (quiet : Silent C) {ys : Points} (log : Is L (total C) ys) :
    2*L+3 ≤ C.length := by
  refine columns_bound_of Pays (2*L+3) (by omega) (fun _ _ _ _ _ => score_small _ _ _)
    ?_ hr valid quiet log
  intro hL K fair ys ms h legal uniq
  simpa [dist] using TwoFlag.Chain.bound_at hL K fair h legal uniq

end Spec
