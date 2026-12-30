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
  apply xors_false
  intro b hb
  simp only [List.map_map, List.mem_map, Function.comp] at hb
  obtain ⟨q, _, rfl⟩ := hb
  rfl

/-- The columns of a set of gadgets are silent on their own. -/
theorem silent_part {C : List Column} (p : Column → Bool) (hs : Silent C)
    (h : ∀ k ∈ C, ∀ k' ∈ C, p k = true → p k' = false → ∀ g i, k.hits (.flag g i) = true → k'.hits (.flag g i) = false) :
    Silent (C.filter p) := by
  intro g i
  have all := hs g i
  rw [xors_filter p] at all
  refine Bool.eq_false_iff.mpr fun t => ?_
  rw [t] at all
  have t' : xors ((C.filter fun k => !p k).map (·.hits (.flag g i))) = true := by
    revert all; cases xors _ <;> decide
  obtain ⟨k, hk, e⟩ := List.mem_map.mp (xors_true t)
  obtain ⟨k', hk', e'⟩ := List.mem_map.mp (xors_true t')
  obtain ⟨m, a⟩ := List.mem_filter.mp hk
  obtain ⟨m', a'⟩ := List.mem_filter.mp hk'
  rw [h k m k' m' a (by simpa using a') g i e] at e'
  cases e'

theorem hits_gadget {k : Column} {g : Gadget} {i : Nat} (h : k.hits (.flag g i) = true) : k.gadget = some g := by
  cases k with
  | data q => simp [Column.hits] at h
  | flag g' j => simp only [Column.hits, Wire.flag.injEq, decide_eq_true_eq] at h; rw [Column.gadget, h.1]
  | ancilla g' ps => rw [Column.gadget, (ancilla_flag h).1]

theorem octagon_gadget {k : Column} {g : Gadget} (h : k.gadget = some g) :
    k.octagon = match g.face with | .octagon a b => some (a, b) | _ => none := by
  cases k with
  | data q => cases h
  | flag g' j => cases h; rfl
  | ancilla g' ps => cases h; rfl

/-- All weight-4 gadgets can be removed. -/
theorem absorb {P : Plan} {L R : Nat} {s : Bool} (n : Nat) : ∀ (C : List Column), (C.filter Column.small).length ≤ n →
    (∀ k ∈ C, k.Valid P L R s) → Silent C → ∀ ys, Is L (total C) ys →
    ∃ C', C'.length ≤ C.length ∧ (∀ k ∈ C', k.Valid P L R s ∧ k.small = false) ∧ Silent C' ∧ ∃ zs, Is L (total C') zs := by
  induction n with
  | zero =>
    intro C h v q ys hy
    refine ⟨C, Nat.le_refl _, fun k hk => ⟨v k hk, ?_⟩, q, ys, hy⟩
    refine Bool.eq_false_iff.mpr fun e => ?_
    have := List.length_pos_of_mem (List.mem_filter.mpr ⟨hk, e⟩)
    omega
  | succ n ih =>
    intro C h v qu ys hy
    by_cases none : ∀ k ∈ C, k.small = false
    · exact ⟨C, Nat.le_refl _, fun k hk => ⟨v k hk, none k hk⟩, qu, ys, hy⟩
    simp only [Classical.not_forall, Bool.not_eq_false] at none
    obtain ⟨k, hk, sm⟩ := none
    obtain ⟨g, hg⟩ : ∃ g, k.gadget = some g := Option.isSome_iff_exists.mp (by simp [Column.small] at sm; exact sm.1)
    have ne : ∀ a b, g.face ≠ .octagon a b := by
      intro a b e
      have : k.octagon.isNone = true := by simp [Column.small] at sm; simp [sm.2]
      rw [octagon_gadget hg, e] at this
      cases this
    have on : g.On L R := by
      have := v k hk
      cases k with
      | data q => cases hg
      | flag g' i => cases hg; exact this.1
      | ancilla g' ps => cases hg; exact this.1
    let p : Column → Bool := fun k => decide (k.gadget = some g)
    have qa : Silent (C.filter p) := silent_part p qu (by
      intro k _ k' _ a b h i e
      refine Bool.eq_false_iff.mpr fun e' => ?_
      have := hits_gadget e
      have := hits_gadget e'
      simp_all [p])
    have qb : Silent (C.filter fun k => !p k) := silent_part (fun k => !p k) qu (by
      intro k _ k' _ a b h i e
      refine Bool.eq_false_iff.mpr fun e' => ?_
      have := hits_gadget e
      have := hits_gadget e'
      simp_all [p])
    obtain ⟨E, c, e1, e2, e3⟩ := absorb_gadget on ne (C.filter p)
      (fun k hk => ⟨v k (List.mem_filter.mp hk).1, by simpa [p] using (List.mem_filter.mp hk).2⟩) qa
    have len := split_length p C
    have small' : ((E.map Column.data ++ C.filter fun k => !p k).filter Column.small).length ≤ n := by
      have a : (E.map Column.data).filter Column.small = [] := by
        rw [List.filter_eq_nil_iff]
        intro x hx
        obtain ⟨q, _, rfl⟩ := List.mem_map.mp hx
        simp [Column.small, Column.gadget]
      have b : ((C.filter fun k => !p k).filter Column.small).length < (C.filter Column.small).length := by
        have swap : (C.filter fun k => !p k).filter Column.small = (C.filter Column.small).filter fun k => !p k := by
          rw [List.filter_filter, List.filter_filter]
          exact List.filter_congr fun k _ => Bool.and_comm _ _
        rw [swap]
        have := split_length p (C.filter Column.small)
        have : 0 < ((C.filter Column.small).filter p).length :=
          List.length_pos_of_mem (List.mem_filter.mpr ⟨List.mem_filter.mpr ⟨hk, sm⟩, by simp [p, hg]⟩)
        omega
      rw [List.filter_append, a, List.nil_append]
      omega
    have valid : ∀ k ∈ E.map Column.data ++ C.filter fun k => !p k, k.Valid P L R s := by
      intro k hk
      rcases List.mem_append.mp hk with hk | hk
      · obtain ⟨q, hq, rfl⟩ := List.mem_map.mp hk
        exact ⟨g.face, on.2, e2 q hq⟩
      · exact v k (List.mem_filter.mp hk).1
    have new : ∃ zs, Is L (total (E.map Column.data ++ C.filter fun k => !p k)) zs := by
      have tot (q : Qubit) : total C q = (total (E.map Column.data ++ C.filter fun k => !p k) q ^^
          (c && decide (q ∈ g.face.qubits))) := by
        rw [total_filter p, e3, total_append]
        generalize total _ q = u
        generalize total _ q = w
        generalize decide (q ∈ g.face.qubits) = z
        cases u <;> cases w <;> cases z <;> cases c <;> rfl
      cases c with
      | false => exact ⟨ys, hy.1, fun q => by rw [← hy.2, tot]; simp⟩
      | true =>
        obtain ⟨zs, hz⟩ := hy.check on.2
        refine ⟨zs, hz.1, fun q => ?_⟩
        rw [← hz.2]
        dsimp only
        rw [tot]
        simp
    obtain ⟨zs, hz⟩ := new
    obtain ⟨C', c1, c2⟩ := ih _ small' valid ((silent_append qb).mpr (silent_data E)) zs hz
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

def hits (E : Mask) (a b : Nat) (q : Qubit) : Bool :=
  decide (q ∈ ((Sharp.slots.filter E.atSlot).map (Sharp.atOct a b)).map Sharp.xy)

theorem hits_slot (E : Mask) (a b : Nat) (i : Sharp.Slot) : hits E a b (vertex a b (number i)) = E.atSlot i := by
  unfold hits
  rw [Bool.eq_iff_iff, decide_eq_true_eq, ← xy_number, mem_xy, List.mem_map]
  constructor
  · rintro ⟨j, hj, e⟩
    rw [← Sharp.slot_inj a b _ _ e]
    exact (List.mem_filter.mp hj).2
  · intro h
    exact ⟨i, List.mem_filter.mpr ⟨by cases i <;> decide, h⟩, rfl⟩

theorem octagon_total {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} {A : List Column}
    (h : ∀ k ∈ A, k.Valid P L R s ∧ k.octagon = some (a, b)) (q : Qubit) : total A q = hits (maskOf A a b) a b q := by
  by_cases on : ∃ i, vertex a b (number i) = q
  · obtain ⟨i, rfl⟩ := on
    rw [hits_slot, mask_slot]
  · have r : hits (maskOf A a b) a b q = false := by
      rw [hits, decide_eq_false_iff_not]
      intro hm
      obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hm
      obtain ⟨i, _, rfl⟩ := List.mem_map.mp hp
      exact on ⟨i, (xy_number a b i).symm⟩
    rw [r]
    refine Bool.eq_false_iff.mpr fun t => on ?_
    obtain ⟨k, hk, e⟩ := List.mem_map.mp (xors_true t)
    obtain ⟨v, o⟩ := h k hk
    cases k with
    | data r => cases o
    | flag g i => simp [Column.hits] at e
    | ancilla g ps =>
      have m := cnots_data (v.2.2.subset (ancilla_data e))
      have f : g.face = .octagon a b := by
        simp only [Column.octagon] at o
        split at o
        · rename_i f; simp only [Option.some.injEq, Prod.mk.injEq] at o; rw [f, o.1, o.2]
        · cases o
      rw [f] at m
      obtain ⟨k, hk, rfl⟩ := List.mem_map.mp m
      have hk : k < 8 := by simp at hk; omega
      exact ⟨slot k, by rw [number_slot hk]⟩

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
        by_cases h1 : p ∈ xs <;>
          by_cases h2 : p ∈ (Sharp.slots.filter (v f).atSlot).map (Sharp.atOct f.1 f.2) <;>
          simp only [h1, h2, decide_true, decide_false, not_true, not_false_eq_true] <;> decide
      · have no : ∀ zs : Points, q ∉ zs.map Sharp.xy := fun zs hm => by
          obtain ⟨p, _, e⟩ := List.mem_map.mp hm
          exact on ⟨p, e⟩
        simp only [no, decide_false, Bool.false_xor]
    rw [List.foldl_cons, ih, h, List.map_cons, xors_cons, Bool.xor_assoc]

theorem partition_bits {α β : Type} [DecidableEq β] (key : α → Option β) (keys : List β) (nd : keys.Nodup) (f : α → Bool)
    (C : List α) (h : ∀ k ∈ C, ∀ b, key k = some b → b ∈ keys) :
    xors (C.map f) = (xors ((C.filter fun k => (key k).isNone).map f) ^^
      xors (keys.map fun b => xors ((C.filter fun k => decide (key k = some b)).map f))) := by
  induction C with
  | nil => simp only [List.map_nil, List.filter_nil, xors_nil, Bool.false_xor]; exact (xors_false (by simp)).symm
  | cons k C ih =>
    have ih := ih fun k hk => h k (List.mem_cons_of_mem _ hk)
    rw [List.map_cons, xors_cons, ih]
    cases e : key k with
    | none =>
      simp [e]
    | some b =>
      have mem := h k (by simp) b e
      have one : ∀ ks : List β, ks.Nodup → xors (ks.map fun c => xors (((k :: C).filter fun k => decide (key k = some c)).map f)) =
          ((decide (b ∈ ks) && f k) ^^ xors (ks.map fun c => xors ((C.filter fun k => decide (key k = some c)).map f))) := by
        intro ks nd
        induction ks with
        | nil => simp
        | cons c ks ih =>
          obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
          rw [List.map_cons, xors_cons, ih nd, List.map_cons, xors_cons]
          by_cases ec : b = c
          · subst ec
            simp [e, fresh]
          · simp [e, ec]
            cases decide (b ∈ ks) && f k <;> cases xors ((C.filter fun k => decide (key k = some c)).map f) <;> simp
      rw [one keys nd]
      simp [e, mem]
      cases f k <;> cases xors ((C.filter fun k => (key k).isNone).map f) <;> simp

theorem partition_length {α β : Type} [DecidableEq β] (key : α → Option β) (keys : List β) (nd : keys.Nodup)
    (C : List α) : (C.filter fun k => (key k).isNone).length +
      (keys.map fun b => (C.filter fun k => decide (key k = some b)).length).sum ≤ C.length := by
  induction C with
  | nil =>
    have : ∀ ks : List β, (ks.map fun _ => 0).sum = 0 := by intro ks; induction ks <;> simp_all
    simp [this]
  | cons k C ih =>
    cases e : key k with
    | none => simp [e]; omega
    | some b =>
      have one : ∀ ks : List β, ks.Nodup → (ks.map fun c => ((k :: C).filter fun k => decide (key k = some c)).length).sum =
          (if b ∈ ks then 1 else 0) + (ks.map fun c => (C.filter fun k => decide (key k = some c)).length).sum := by
        intro ks nd
        induction ks with
        | nil => simp
        | cons c ks ih =>
          obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
          rw [List.map_cons, List.sum_cons, ih nd, List.map_cons, List.sum_cons]
          by_cases ec : b = c
          · subst ec
            simp [e, fresh]; omega
          · simp [e, ec]; omega
      rw [one keys nd]
      simp only [List.filter_cons, e, Option.isNone_some, Bool.false_eq_true, if_false, List.length_cons]
      split <;> omega

theorem score_small (v : Mask) (n : Bool) (i : TwoFlag.Chain.Slot) :
    -4 ≤ TwoFlag.Chain.score v n i ∧ TwoFlag.Chain.score v n i ≤ 4 := by
  obtain ⟨a,b,c,d,e,f,g,h⟩ := v
  cases n <;> cases i <;> revert a b c d e f g h <;> decide

theorem octagon_on {P : Plan} {L R : Nat} {s : Bool} {k : Column} (v : k.Valid P L R s) {f : Nat × Nat} (e : k.octagon = some f) :
    f.1 + f.2 < L := by
  have go : ∀ g : Gadget, g.On L R → (match g.face with | .octagon a b => some (a, b) | _ => none) = some f → f.1+f.2 < L := by
    intro g on e
    have on := on.2
    split at e
    · rename_i h; rw [h] at on; cases e; exact on
    · cases e
  cases k with
  | data q => cases e
  | flag g i => exact go g v.1 e
  | ancilla g ps => exact go g v.1 e

theorem only_data {C : List Column} (h : ∀ k ∈ C.filter fun k => k.octagon.isNone, k.small = false) :
    ∃ E : List Qubit, (C.filter fun k => k.octagon.isNone) = E.map .data := by
  have : ∀ k ∈ C.filter fun k => k.octagon.isNone, ∃ q, k = .data q := by
    intro k hk
    have o := (List.mem_filter.mp hk).2
    have sm := h k hk
    cases k with
    | data q => exact ⟨q, rfl⟩
    | flag g i => rw [Column.small, o] at sm; cases sm
    | ancilla g ps => rw [Column.small, o] at sm; cases sm
  revert this
  generalize C.filter (fun k => k.octagon.isNone) = D
  intro this
  induction D with
  | nil => exact ⟨[], rfl⟩
  | cons k D ih =>
    obtain ⟨E, rfl⟩ := ih fun k hk => this k (List.mem_cons_of_mem _ hk)
    obtain ⟨q, rfl⟩ := this k (by simp)
    exact ⟨q :: E, rfl⟩

/-- **The lower bound.**  If every octagon is robust, an undetected logical error needs at least `2L+3` columns. -/
theorem columns_bound {P : Plan} {L R : Nat} {s : Bool} (hr : ∀ a b, a+b < L → Robust P L R s a b)
    {C : List Column} (valid : ∀ k ∈ C, k.Valid P L R s) (quiet : Silent C) {ys : Points} (log : Is L (total C) ys) :
    2*L+3 ≤ C.length := by
  obtain ⟨C, len, valid, quiet, ys, log⟩ := absorb _ C (Nat.le_refl _) valid quiet ys log
  refine Nat.le_trans ?_ len
  clear len
  -- the octagons and their columns
  let keys : List (Nat × Nat) := (TwoFlag.Chain.allCells L).map fun f => (f.1.toNat, f.2.toNat)
  have mem (f : Nat × Nat) : f ∈ keys ↔ f.1 + f.2 < L := by
    simp only [keys, List.mem_map, TwoFlag.Chain.cell_mem, TwoFlag.Chain.cell]
    constructor
    · rintro ⟨g, h, rfl⟩; dsimp only; omega
    · intro h; exact ⟨((f.1 : Int), (f.2 : Int)), by dsimp only; omega, by simp⟩
  have nd : keys.Nodup := by
    refine List.pairwise_map.mpr (List.Pairwise.imp_of_mem ?_ (TwoFlag.Chain.cells_nodup L))
    intro f g hf hg ne e
    have hf := (TwoFlag.Chain.cell_mem L f).mp hf
    have hg := (TwoFlag.Chain.cell_mem L g).mp hg
    simp only [TwoFlag.Chain.cell] at hf hg
    simp only [Prod.mk.injEq] at e
    exact ne (Prod.ext (by omega) (by omega))
  let at' (f : Nat × Nat) : List Column := C.filter fun k => decide (k.octagon = some f)
  have own : ∀ f, ∀ k ∈ at' f, k.Valid P L R s ∧ k.octagon = some (f.1, f.2) := fun f k hk =>
    ⟨(valid k (List.mem_filter.mp hk).1).1, by simpa using (List.mem_filter.mp hk).2⟩
  have inside : ∀ k ∈ C, ∀ f, k.octagon = some f → f ∈ keys := fun k hk f e => (mem f).mpr (octagon_on (valid k hk).1 e)
  have pay (f : Nat × Nat) (hf : f ∈ keys) :
      Pays (orient (f.1+f.2) (maskOf (at' f) f.1 f.2)) (at' f).length (boundary L (f.1+f.2)) := by
    refine hr f.1 f.2 ((mem f).mp hf) _ (own f) (silent_part _ quiet ?_)
    intro k _ k' _ a b g i e
    refine Bool.eq_false_iff.mpr fun e' => ?_
    have h1 := octagon_gadget (hits_gadget e)
    have h2 := octagon_gadget (hits_gadget e')
    rw [h1] at a; rw [h2, a] at b
    cases b
  -- the errors on data qubits outside gadgets
  let D : List Column := C.filter fun k => k.octagon.isNone
  have dat : ∃ E : List Qubit, D = E.map .data := only_data fun k hk => (valid k (List.mem_filter.mp hk).1).2
  obtain ⟨E, hE⟩ := dat
  let v (f : Nat × Nat) : Mask := maskOf (at' f) f.1 f.2
  let act (ps : Points) (f : Nat × Nat) : Points := Move.act ps ⟨f.1, f.2, v f⟩
  -- what is left after the patterns on the octagons are removed
  have rest (q : Qubit) : decide (q ∈ (keys.foldl act ys).map Sharp.xy) = total D q := by
    have h1 := act_bits keys v ys q
    have h2 := partition_bits Column.octagon keys nd (·.hits (.data q)) C inside
    have h3 : decide (q ∈ ys.map Sharp.xy) = total C q := by
      rw [Bool.eq_iff_iff, decide_eq_true_eq]; exact (log.2 q).symm
    have h4 : (keys.map fun f => xors ((at' f).map (·.hits (.data q)))) = keys.map fun f => hits (v f) f.1 f.2 q :=
      List.map_congr_left fun f _ => octagon_total (own f) q
    change total C q = (total D q ^^ xors (keys.map fun f => xors ((at' f).map (·.hits (.data q))))) at h2
    rw [h4] at h2
    change decide (q ∈ (keys.foldl act ys).map Sharp.xy) = _ at h1
    rw [h1, h3, h2]
    simp
  have count := partition_length Column.octagon keys nd C
  change D.length + (keys.map fun f => (at' f).length).sum ≤ C.length at count
  have small : (keys.foldl act ys).length ≤ D.length := by
    have n1 : (keys.foldl act ys).Nodup := by
      have := (TwoFlag.Chain.effect_valid (ms := keys.map fun f => ⟨f.1, f.2, v f⟩) (qs := [])
        (by
          intro u hu
          obtain ⟨f, hf, rfl⟩ := List.mem_map.mp hu
          have := (mem f).mp hf
          simp only [TwoFlag.Chain.cell, Move.pos]
          omega) (by simp) log.1.1 log.1.2.1).1
      simpa only [TwoFlag.Chain.effect, List.foldl_nil, List.foldl_map] using this
    rw [← List.length_map (f := Sharp.xy) (as := keys.foldl act ys), hE, List.length_map (f := Column.data)]
    refine sub_length (xy_nodup n1) fun q hq => ?_
    have : total D q = true := by rw [← rest, decide_eq_true_eq]; exact hq
    rw [hE, total_data] at this
    obtain ⟨r, hr, e⟩ := List.mem_map.mp (xors_true this)
    rw [of_decide_eq_true e]; exact hr
  by_cases hL : L = 0
  · subst hL
    have none : keys = [] := List.eq_nil_iff_forall_not_mem.mpr fun f hf => by have := (mem f).mp hf; omega
    rw [none] at small
    have := TwoFlag.Chain.logical_three (L := 0) log.1
    simp only [List.foldl_nil] at small
    omega
  -- the chains
  let ms : List Move := keys.map fun f => ⟨f.1, f.2, v f⟩
  let K : TwoFlag.Chain.Tables := fun f w => open Classical in
    if w = v (f.1.toNat, f.2.toNat) then ((at' (f.1.toNat, f.2.toNat)).length : Int) else 4
  have atf : ∀ l : List (Nat × Nat), ∀ f ∈ l,
      TwoFlag.Chain.atFace (l.map fun f => ⟨f.1, f.2, v f⟩) ((f.1 : Int), (f.2 : Int)) = v f := by
    intro l
    induction l with
    | nil => intro f hf; cases hf
    | cons g l ih =>
      intro f hf
      rw [List.map_cons]
      unfold TwoFlag.Chain.atFace
      by_cases e : g = f
      · subst e; simp [Move.pos]
      · have : ¬ (Move.pos ⟨g.1, g.2, v g⟩ = ((f.1 : Int), (f.2 : Int))) := by
          simp only [Move.pos, Prod.mk.injEq]
          intro h; exact e (Prod.ext (by omega) (by omega))
        rw [if_neg this]
        exact ih f ((List.mem_cons.mp hf).resolve_left fun h => e h.symm)
  have cast : ∀ f ∈ TwoFlag.Chain.allCells L, (((f.1.toNat : Nat) : Int), ((f.2.toNat : Nat) : Int)) = f := by
    intro f hf
    have := (TwoFlag.Chain.cell_mem L f).mp hf
    simp only [TwoFlag.Chain.cell] at this
    exact Prod.ext (by dsimp only; omega) (by dsimp only; omega)
  have main := TwoFlag.Chain.bound_at (L := L) (by omega) K (by
    intro f hf w n hn i
    have ks : (f.1.toNat, f.2.toNat) ∈ keys := by
      rw [mem]; simp only [TwoFlag.Chain.cell] at hf; dsimp only; omega
    have back := cast f ((TwoFlag.Chain.cell_mem L f).mpr hf)
    simp only [K]
    split
    · rename_i e
      subst e
      have p := pay _ ks n (by
        intro h
        apply hn
        simp only [boundary, decide_eq_true_eq] at h ⊢
        simp only [TwoFlag.Chain.cell] at hf
        omega) i
      rw [← TwoFlag.Chain.normMask_row] at p
      dsimp only at p
      rw [back] at p
      exact p
    · exact score_small _ _ _) (ys := ys) (ms := ms) log.1 (by
    intro u hu
    obtain ⟨f, hf, rfl⟩ := List.mem_map.mp hu
    have := (mem f).mp hf
    simp only [TwoFlag.Chain.cell, Move.pos]
    omega) (by
    unfold TwoFlag.Chain.Uniq
    rw [List.map_map]
    refine List.pairwise_map.mpr (List.Pairwise.imp ?_ nd)
    intro f g ne e
    simp only [Function.comp, Move.pos, Prod.mk.injEq] at e
    exact ne (Prod.ext (by omega) (by omega)))
  have fold : ms.foldl Move.act ys = keys.foldl act ys := by
    simp only [ms, List.foldl_map]; rfl
  have sum : ((TwoFlag.Chain.allCells L).map fun f => K f (TwoFlag.Chain.atFace ms f)).sum =
      (((keys.map fun f => (at' f).length).sum : Nat) : Int) := by
    have : ((TwoFlag.Chain.allCells L).map fun f => K f (TwoFlag.Chain.atFace ms f)) =
        (TwoFlag.Chain.allCells L).map fun f => ((at' (f.1.toNat, f.2.toNat)).length : Int) := by
      apply List.map_congr_left
      intro f hf
      have := atf keys (f.1.toNat, f.2.toNat) (List.mem_map.mpr ⟨f, hf, rfl⟩)
      dsimp only at this
      rw [cast f hf] at this
      simp only [K, ms, this, if_true]
    rw [this]
    simp only [keys, List.map_map]
    generalize TwoFlag.Chain.allCells L = l
    induction l with
    | nil => rfl
    | cons f l ih => simp only [List.map_cons, List.sum_cons, Int.natCast_add, ih]; rfl
  rw [fold, sum] at main
  simp only [TwoFlag.Chain.dist] at main
  omega

end Spec
