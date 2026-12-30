import Distance

/-! The list of the critical patterns. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary Move zeroMask)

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

theorem chosen_mod (r : Nat) (n : Bool) (i : TwoFlag.Chain.Slot) (neg : Bool) :
    TwoFlag.Chain.chosen r n i neg = TwoFlag.Chain.chosen (r % 2) n i neg := by
  unfold TwoFlag.Chain.chosen Sharp.orient
  have : ((r : Int) + 0) % 2 = 0 ↔ (((r % 2 : Nat) : Int) + 0) % 2 = 0 := by omega
  simp only [this]

theorem orient_mod (r : Nat) (v : Mask) : orient r v = orient (r % 2) v := by
  unfold orient; simp only [Nat.mod_mod]

/-- Four corners with a score above two are a shape. -/
theorem score_four : ∀ r ∈ [0, 1], ∀ n, ∀ i ∈ [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last], ∀ a b c d e f g h : Bool,
    (Sharp.slots.filter (Mask.mk a b c d e f g h).atSlot).length = 4 →
      (2 < TwoFlag.Chain.score (orient r ⟨a,b,c,d,e,f,g,h⟩) n i →
        Sharp.slots.all fun k => (Mask.mk a b c d e f g h).atSlot k == TwoFlag.Chain.chosen r n i false k) ∧
      (TwoFlag.Chain.score (orient r ⟨a,b,c,d,e,f,g,h⟩) n i < -2 →
        Sharp.slots.all fun k => (Mask.mk a b c d e f g h).atSlot k == TwoFlag.Chain.chosen r n i true k) := by
  decide +kernel

theorem score_shape {r : Nat} {v : Mask} {n : Bool} {i : TwoFlag.Chain.Slot} (four : (Sharp.slots.filter v.atSlot).length = 4)
    (h : ¬ (-2 ≤ TwoFlag.Chain.score (orient r v) n i ∧ TwoFlag.Chain.score (orient r v) n i ≤ 2)) :
    ∃ neg, ∀ k, v.atSlot k = TwoFlag.Chain.chosen r n i neg k := by
  obtain ⟨a,b,c,d,e,f,g,k⟩ := v
  have hr : r % 2 ∈ [0, 1] := by have := Nat.mod_two_eq_zero_or_one r; simpa using this
  have hi : i ∈ [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last] := by cases i <;> simp
  have := score_four (r % 2) hr n i hi a b c d e f g k four
  rw [← orient_mod] at this
  have all (p : Sharp.Slot → Bool) (h : Sharp.slots.all p = true) (k : Sharp.Slot) : p k = true :=
    List.all_eq_true.mp h k (by cases k <;> decide)
  by_cases p : 2 < TwoFlag.Chain.score (orient r ⟨a,b,c,d,e,f,g,k⟩) n i
  · exact ⟨false, fun j => by rw [chosen_mod]; simpa using all _ (this.1 p) j⟩
  · exact ⟨true, fun j => by rw [chosen_mod]; simpa using all _ (this.2 (by omega)) j⟩

theorem sum_one {α : Type} (l : List α) (nd : l.Nodup) (g : α → Int) (x : α) (w : Int) (hw : 0 ≤ w) (hx : g x ≤ w)
    (h : ∀ y ∈ l, y ≠ x → g y = 0) : (l.map g).sum ≤ w := by
  induction l with
  | nil => simpa using hw
  | cons y l ih =>
    obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
    rw [List.map_cons, List.sum_cons]
    by_cases e : y = x
    · subst e
      have : l.map g = l.map fun _ => 0 := List.map_congr_left fun z hz => h z (List.mem_cons_of_mem _ hz) fun e => fresh (e ▸ hz)
      rw [this]
      have : ∀ l : List α, (l.map fun _ => (0 : Int)).sum = 0 := by
        intro l; induction l with
        | nil => rfl
        | cons _ _ ih => simp [ih]
      rw [this]; omega
    · rw [h y (by simp) e]
      have := ih nd fun z hz => h z (List.mem_cons_of_mem _ hz)
      omega

/-- The critical patterns are exactly the shapes of the condition. -/
theorem critical_iff {L a b : Nat} (hl : a+b < L) {Y : List Qubit} (nd : Y.Nodup) :
    Critical L a b Y ↔ ∃ n i neg, (boundary L (a+b) = true → n = true) ∧
      ∀ q, q ∈ Y ↔ q ∈ corners a b (TwoFlag.Chain.chosen (a+b) n i neg) := by
  constructor
  · rintro ⟨_, four, e, log, len, mem⟩
    let v : Mask := ⟨decide (vertex a b 0 ∈ Y), decide (vertex a b 1 ∈ Y), decide (vertex a b 2 ∈ Y), decide (vertex a b 3 ∈ Y),
      decide (vertex a b 4 ∈ Y), decide (vertex a b 5 ∈ Y), decide (vertex a b 6 ∈ Y), decide (vertex a b 7 ∈ Y)⟩
    have vs (k : Sharp.Slot) : v.atSlot k = decide (vertex a b (number k) ∈ Y) := by cases k <;> rfl
    have inY (q : Qubit) : q ∈ Y ↔ q ∈ corners a b v.atSlot := by
      constructor
      · intro h
        obtain ⟨k, rfl⟩ := of_corner ((mem q).mp h).2
        rw [mem_corners, vs, decide_eq_true_eq]; exact h
      · intro h
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp h
        have := (List.mem_filter.mp hk).2
        rwa [vs, decide_eq_true_eq] at this
    have fourv : (Sharp.slots.filter v.atSlot).length = 4 := by
      have := same_length nd (corners_nodup a b v.atSlot) inY
      rw [corners, List.length_map] at this
      omega
    apply Classical.byContradiction
    intro no
    have small : Pays (orient (a+b) v) 2 (boundary L (a+b)) := by
      intro n hn i
      apply Classical.byContradiction
      intro h
      obtain ⟨neg, h⟩ := score_shape fourv h
      refine no ⟨n, i, neg, hn, fun q => ?_⟩
      rw [inY, show v.atSlot = _ from funext h]
    -- one octagon with toll two
    obtain ⟨ys, i⟩ := logical_is log
    let u : Move := ⟨a, b, v⟩
    let K : TwoFlag.Chain.Tables := fun f w => open Classical in
      if w = zeroMask then 0 else if f = u.pos ∧ w = v then 2 else 4
    have cell : TwoFlag.Chain.cell L u.pos := by simp only [TwoFlag.Chain.cell, Move.pos, u]; omega
    have fair : ∀ f, TwoFlag.Chain.cell L f → TwoFlag.Chain.fair L (K f) f := by
      intro f _ w n hn i
      simp only [K]
      split
      · rename_i e; subst e
        have : TwoFlag.Chain.normMask f zeroMask = zeroMask := by unfold TwoFlag.Chain.normMask; split <;> rfl
        rw [this]
        cases n <;> cases i <;> decide
      · split
        · rename_i _ e
          obtain ⟨rfl, rfl⟩ := e
          have : TwoFlag.Chain.normMask u.pos v = orient (a+b) v := TwoFlag.Chain.normMask_row a b v
          rw [this]
          refine small n (fun h => hn ?_) i
          simp only [boundary, decide_eq_true_eq, u, Move.pos] at h ⊢
          omega
        · exact score_small _ n i
    have bound := TwoFlag.Chain.bound_at (by omega) K fair i.1 (ms := [u]) (by
      intro w hw; simp only [List.mem_singleton] at hw; exact hw ▸ cell) (by simp [TwoFlag.Chain.Uniq])
    have price : ((TwoFlag.Chain.allCells L).map fun f => K f (TwoFlag.Chain.atFace [u] f)).sum ≤ 2 := by
      refine sum_one _ (TwoFlag.Chain.cells_nodup L) _ u.pos 2 (by decide) ?_ fun f _ ne => ?_
      · simp only [K]; split
        · decide
        · split
          · decide
          · rename_i h; exact absurd ⟨rfl, by simp [TwoFlag.Chain.atFace, u]⟩ h
      · have : TwoFlag.Chain.atFace [u] f = zeroMask := by
          unfold TwoFlag.Chain.atFace
          rw [if_neg (Ne.symm ne)]; rfl
        simp [K, this]
    have left : (Move.act ys u).length ≤ (e.filter fun q => !decide (q ∈ Y)).length := by
      have n1 : (Move.act ys u).Nodup := by
        have := (TwoFlag.Chain.effect_valid (ms := [u]) (qs := []) (by
          intro w hw; simp only [List.mem_singleton] at hw; exact hw ▸ cell) (by simp) i.1.1 i.1.2.1).1
        simpa only [TwoFlag.Chain.effect, List.foldl_nil, List.foldl_cons] using this
      rw [← List.length_map (f := Sharp.xy)]
      refine sub_length (xy_nodup n1) fun q hq => ?_
      have h2 : decide (q ∈ (Move.act ys u).map Sharp.xy) = true := decide_eq_true hq
      have h1 : true = _ := h2.symm.trans (act_bits [(a, b)] (fun _ => v) ys q)
      have h3 : decide (q ∈ ys.map Sharp.xy) = decide (q ∈ e) := decide_eq_decide.mpr ((i.2 q).symm.trans decide_eq_true_iff)
      have h4 : hits v a b q = decide (q ∈ Y) := by
        by_cases on : q ∈ (Face.octagon a b).qubits
        · obtain ⟨k, rfl⟩ := of_corner on
          rw [hits_slot, vs]
        · have : q ∉ Y := fun h => on ((mem q).mp h).2
          rw [decide_eq_false this, hits, decide_eq_false_iff_not]
          intro hm
          rw [List.map_map] at hm
          obtain ⟨k, _, rfl⟩ := List.mem_map.mp hm
          apply on
          simp only [Function.comp, xy_number]
          exact List.mem_map.mpr ⟨number k, by have := number_lt k; simp; omega, rfl⟩
      rw [h3] at h1
      simp only [List.map_cons, List.map_nil, xors_cons, xors_nil, Bool.xor_false, h4] at h1
      rw [List.mem_filter]
      by_cases hY : q ∈ Y
      · have := ((mem q).mp hY).1
        simp [hY, this] at h1
      · simp only [hY, decide_false, Bool.xor_false] at h1
        exact ⟨of_decide_eq_true h1.symm, by simp [hY]⟩
    have count := rest_length log.1 nd fun q hq => ((mem q).mp hq).1
    simp only [List.foldl_cons, List.foldl_nil, TwoFlag.Chain.dist] at bound
    omega
  · rintro ⟨n, i, neg, hn, h⟩
    obtain ⟨ys, hy, len, meets, _⟩ := TwoFlag.Chain.sharp_at hl zeroMask n i neg hn
    refine ⟨nd, ?_, ys.map Sharp.xy, (is_logical hy).2, ?_, fun q => ?_⟩
    · have := same_length nd (corners_nodup a b _) h
      rw [this, corners, List.length_map]
      exact shape_four _ _ _ _
    · simp only [TwoFlag.Chain.dist] at len; rw [List.length_map]; omega
    · rw [h]
      constructor
      · intro hq
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hq
        have := (meets k).mpr (List.mem_filter.mp hk).2
        rw [← mem_xy, xy_number] at this
        exact ⟨this, List.mem_map.mpr ⟨number k, by have := number_lt k; simp; omega, rfl⟩⟩
      · rintro ⟨h1, h2⟩
        obtain ⟨k, rfl⟩ := of_corner h2
        rw [← xy_number, mem_xy] at h1
        exact (mem_corners _ _ _ _).mpr ((meets _).mp h1)

/-! ### The numbers of critical patterns -/

def every : List (Bool × TwoFlag.Chain.Slot × Bool) :=
  [true, false].flatMap fun n => [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last].flatMap fun i => [(n, i, true), (n, i, false)]

def test (r : Nat) (last : Bool) (p : List Nat) : Bool :=
  every.any fun x => (!last || x.1) && Sharp.slots.all fun k => decide (number k ∈ p) == TwoFlag.Chain.chosen r x.1 x.2.1 x.2.2 k

theorem test_iff {L a b : Nat} (hl : a+b < L) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔ test ((a+b) % 2) (boundary L (a+b)) p = true := by
  have lt : ∀ k ∈ p, k < 8 := fun k hk => by have := hp.subset hk; simp at this; omega
  have nd : (p.map (vertex a b)).Nodup := by
    refine List.pairwise_map.mpr (List.Pairwise.imp_of_mem ?_ ((by decide : [0,1,2,3,4,5,6,7].Nodup).sublist hp))
    exact fun hj hk ne e => ne (vertex_inj (lt _ hj) (lt _ hk) e)
  have mem (k : Sharp.Slot) : vertex a b (number k) ∈ p.map (vertex a b) ↔ number k ∈ p := by
    rw [List.mem_map]
    constructor
    · rintro ⟨j, hj, e⟩; rwa [← vertex_inj (lt j hj) (number_lt k) e]
    · exact fun h => ⟨_, h, rfl⟩
  rw [critical_iff hl nd]
  have same (n i neg) : (∀ q, q ∈ p.map (vertex a b) ↔ q ∈ corners a b (TwoFlag.Chain.chosen (a+b) n i neg)) ↔
      ∀ k, decide (number k ∈ p) = TwoFlag.Chain.chosen ((a+b) % 2) n i neg k := by
    rw [← chosen_mod]
    constructor
    · intro h k
      have := h (vertex a b (number k))
      rw [mem, mem_corners] at this
      rw [Bool.eq_iff_iff, decide_eq_true_eq]; exact this
    · intro h q
      have (k : Sharp.Slot) : vertex a b (number k) ∈ p.map (vertex a b) ↔
          vertex a b (number k) ∈ corners a b (TwoFlag.Chain.chosen (a+b) n i neg) := by
        rw [mem, mem_corners, ← h k, decide_eq_true_eq]
      constructor
      · intro hq
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hq
        rw [← number_slot (lt k hk)]
        rw [← this, number_slot (lt k hk)]; exact List.mem_map.mpr ⟨k, hk, rfl⟩
      · intro hq
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hq
        exact (this k).mpr hq
  simp only [same, test, List.any_eq_true, Bool.and_eq_true, Bool.or_eq_true, Bool.not_eq_true', List.all_eq_true, beq_iff_eq]
  constructor
  · rintro ⟨n, i, neg, hn, h⟩
    refine ⟨(n, i, neg), by cases n <;> cases i <;> cases neg <;> simp [every], ?_, fun k _ => h k⟩
    cases e : boundary L (a+b) with
    | false => exact .inl rfl
    | true => exact .inr (hn e)
  · rintro ⟨⟨n, i, neg⟩, _, hn, h⟩
    refine ⟨n, i, neg, fun e => ?_, fun k => h k (by cases k <;> decide)⟩
    rcases hn with hn | hn
    · rw [e] at hn; cases hn
    · exact hn

def subs : List Nat → List (List Nat)
  | [] => [[]]
  | x :: l => (subs l).map (x :: ·) ++ subs l

theorem mem_subs {p l : List Nat} : p ∈ subs l ↔ p.Sublist l := by
  induction l generalizing p with
  | nil => simp [subs]
  | cons x l ih =>
    rw [subs, List.mem_append, List.mem_map, List.sublist_cons_iff]
    simp only [ih]
    constructor
    · rintro (⟨r, hr, rfl⟩ | h)
      · exact .inr ⟨r, rfl, hr⟩
      · exact .inl h
    · rintro (h | ⟨r, rfl, hr⟩)
      · exact .inr h
      · exact .inl ⟨r, hr, rfl⟩

def list (t : List Nat → Bool) : List (List Nat) := (subs [0,1,2,3,4,5,6,7]).filter fun p => decide (0 ∈ p) && t p

theorem mem_list (t : List Nat → Bool) (p : List Nat) : p ∈ list t ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ t p = true := by
  rw [list, List.mem_filter, mem_subs, Bool.and_eq_true, decide_eq_true_eq]

/-- **The critical patterns**: 5 at `d = 5`, 12 at `d = 7`, and the same 14 at all larger distances, each set contained
in the next.  A pattern is given by its labels in increasing order; of a pattern and its complement, the one with corner 0
is counted. -/
theorem pattern_counts : ∃ A B C : List (List Nat), A.Nodup ∧ B.Nodup ∧ C.Nodup ∧
    A.length = 5 ∧ B.length = 12 ∧ C.length = 14 ∧ (∀ p ∈ A, p ∈ B) ∧ (∀ p ∈ B, p ∈ C) ∧
    (∀ p, p ∈ A ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < 1 ∧ Critical 1 a b (p.map (vertex a b))) ∧
    (∀ p, p ∈ B ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < 2 ∧ Critical 2 a b (p.map (vertex a b))) ∧
    ∀ L, 3 ≤ L → ∀ p, p ∈ C ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < L ∧ Critical L a b (p.map (vertex a b)) := by
  refine ⟨list (test 0 true), list (fun p => test 0 false p || test 1 true p), list (fun p => test 0 false p || test 1 false p),
    by decide +kernel, by decide +kernel, by decide +kernel, by decide +kernel, by decide +kernel, by decide +kernel, by decide +kernel,
    by decide +kernel, fun p => ?_, fun p => ?_, fun L hL p => ?_⟩
  · rw [mem_list]
    refine and_congr_right fun hp => and_congr_right fun _ => ?_
    constructor
    · exact fun h => ⟨0, 0, by decide, (test_iff (by decide) hp).mpr h⟩
    · rintro ⟨a, b, hl, h⟩
      have := (test_iff hl hp).mp h
      rwa [show a+b = 0 by omega] at this
  · rw [mem_list]
    refine and_congr_right fun hp => and_congr_right fun _ => ?_
    rw [Bool.or_eq_true]
    constructor
    · rintro (h | h)
      · exact ⟨0, 0, by decide, (test_iff (by decide) hp).mpr h⟩
      · exact ⟨1, 0, by decide, (test_iff (by decide) hp).mpr h⟩
    · rintro ⟨a, b, hl, h⟩
      have := (test_iff hl hp).mp h
      have e : a+b = 0 ∨ a+b = 1 := by omega
      rcases e with e | e <;> rw [e] at this
      · exact .inl this
      · exact .inr this
  · rw [mem_list]
    refine and_congr_right fun hp => and_congr_right fun _ => ?_
    rw [Bool.or_eq_true]
    have weaker {r : Nat} {last : Bool} (h : test r last p = true) : test r false p = true := by
      unfold test at h ⊢
      rw [List.any_eq_true] at h ⊢
      obtain ⟨x, hx, h⟩ := h
      rw [Bool.and_eq_true] at h
      exact ⟨x, hx, by rw [h.2]; rfl⟩
    constructor
    · rintro (h | h)
      · refine ⟨0, 0, by omega, (test_iff (by omega) hp).mpr ?_⟩
        rw [show boundary L (0+0) = false by simp [boundary]; omega]; exact h
      · refine ⟨1, 0, by omega, (test_iff (by omega) hp).mpr ?_⟩
        rw [show boundary L (1+0) = false by simp [boundary]; omega]; exact h
    · rintro ⟨a, b, hl, h⟩
      have := weaker ((test_iff hl hp).mp h)
      rcases Nat.mod_two_eq_zero_or_one (a+b) with e | e <;> rw [e] at this
      · exact .inl this
      · exact .inr this

/-! ### Reflected labels, boundary and interior octagons -/

/-- The reflection of the labels exchanges 0 with 1, 2 with 3, 4 with 5 and 6 with 7. -/
def reflect (p : List Nat) : List Nat := [0,1,2,3,4,5,6,7].filter fun k => decide ((if k % 2 = 0 then k+1 else k-1) ∈ p)

theorem test_reflect : ∀ p ∈ subs [0,1,2,3,4,5,6,7], ∀ last,
    test 0 last p = test 1 last (reflect p) ∧ test 1 last p = test 0 last (reflect p) := by
  decide +kernel

/-- In rows with odd `a+b` the labels are reflected. -/
theorem critical_reflect {L L' a b a' b' : Nat} (h : a+b < L) (h' : a'+b' < L') (side : a+b+1 = L ↔ a'+b'+1 = L')
    (par : (a+b) % 2 ≠ (a'+b') % 2) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔ Critical L' a' b' ((reflect p).map (vertex a' b')) := by
  have last : boundary L (a+b) = boundary L' (a'+b') := by simpa [boundary] using side
  rw [test_iff h hp, test_iff h' (p := reflect p) List.filter_sublist, last]
  have := test_reflect p (mem_subs.mpr hp) (boundary L' (a'+b'))
  rcases Nat.mod_two_eq_zero_or_one (a+b) with e | e <;> rcases Nat.mod_two_eq_zero_or_one (a'+b') with e' | e'
  · omega
  · rw [e, e', this.1]
  · rw [e, e', this.2]
  · omega

theorem test_complement : ∀ p ∈ subs [0,1,2,3,4,5,6,7], ∀ r ∈ [0, 1], ∀ last,
    test r last p = test r last ([0,1,2,3,4,5,6,7].filter fun k => decide (k ∉ p)) := by decide +kernel

/-- The complement of a critical pattern on the octagon is critical. -/
theorem critical_complement {L a b : Nat} (h : a+b < L) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔
      Critical L a b (([0,1,2,3,4,5,6,7].filter fun k => decide (k ∉ p)).map (vertex a b)) := by
  rw [test_iff h hp, test_iff h (p := [0,1,2,3,4,5,6,7].filter fun k => decide (k ∉ p)) List.filter_sublist]
  rw [test_complement p (mem_subs.mpr hp) ((a+b) % 2) (by have := Nat.mod_lt (a+b) (show 0 < 2 by omega); simp; omega)]

/-- A boundary octagon has five critical patterns; an interior octagon with the same orientation of the labels has these five and
four more. -/
theorem pattern_kinds (r : Nat) (hr : r < 2) : ∃ A B : List (List Nat), A.Nodup ∧ B.Nodup ∧ A.length = 5 ∧ B.length = 5+4 ∧ (∀ p ∈ A, p ∈ B) ∧
    ∀ L a b, a+b < L → (a+b) % 2 = r → ∀ p,
      (a+b+1 = L → (p ∈ A ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ Critical L a b (p.map (vertex a b)))) ∧
      (a+b+1 < L → (p ∈ B ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ Critical L a b (p.map (vertex a b)))) := by
  have facts : ∀ r ∈ [0, 1], (list (test r true)).Nodup ∧ (list (test r false)).Nodup ∧ (list (test r true)).length = 5 ∧
      (list (test r false)).length = 5+4 ∧ ∀ p ∈ list (test r true), p ∈ list (test r false) := by
    decide +kernel
  obtain ⟨h1, h2, h3, h4, h5⟩ := facts r (by simp; omega)
  refine ⟨_, _, h1, h2, h3, h4, h5, fun L a b hl e p => ⟨fun h => ?_, fun h => ?_⟩⟩
  · rw [mem_list]
    refine and_congr_right fun hp => and_congr_right fun _ => ?_
    rw [test_iff hl hp, e, show boundary L (a+b) = true by simpa [boundary] using h]
  · rw [mem_list]
    refine and_congr_right fun hp => and_congr_right fun _ => ?_
    rw [test_iff hl hp, e, show boundary L (a+b) = false by simp [boundary]; omega]

end Spec
