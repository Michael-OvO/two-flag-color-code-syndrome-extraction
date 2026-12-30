import Attain

/-!
# The distance of a circuit

One round: the distance is `2L+3` if and only if every octagon is robust, and if and only if no critical pattern is left by
fewer than four faults.  Repeated rounds: robust octagons are enough.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points Move Mask Pays orient boundary)

/-! ### Logical operators -/

theorem total_nodup {E : List Qubit} (nd : E.Nodup) (q : Qubit) : total (E.map .data) q = decide (q ∈ E) := by
  rw [total_data]
  induction E with
  | nil => rfl
  | cons r E ih =>
    obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
    rw [List.map_cons, xors_cons, ih nd]
    by_cases h : q = r
    · subst h; simp [fresh]
    · simp [h]

theorem logical_is {L : Nat} {e : List Qubit} (h : Logical L e) : ∃ ys, Is L (fun q => decide (q ∈ e)) ys := by
  obtain ⟨nd, w, on, even⟩ := h
  exact is_of_odd (fun q hq => on q (of_decide_eq_true hq)) even ⟨e, nd, fun q => decide_eq_true_iff.symm, w⟩

theorem is_logical {L : Nat} {ys : Points} (h : Sharp.logical L 0 ys) :
    Is L (fun q => decide (q ∈ ys.map Sharp.xy)) ys ∧ Logical L (ys.map Sharp.xy) := by
  have i : Is L (fun q => decide (q ∈ ys.map Sharp.xy)) ys := ⟨h, fun q => decide_eq_true_iff⟩
  refine ⟨i, xy_nodup h.1, by simp [odd, h.2.2.1], fun q hq => ?_, fun a ha => i.even ha⟩
  obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hq
  exact on_code.mpr ⟨p, h.2.1 p hp, rfl⟩

theorem Is.congr {L : Nat} {T T' : Qubit → Bool} {ys : Points} (h : Is L T ys) (e : ∀ q, T' q = T q) : Is L T' ys :=
  ⟨h.1, fun q => by rw [e]; exact h.2 q⟩

/-- A plan without octagon faults: every plan. -/
theorem code_bound {L : Nat} {ys : Points} (h : Sharp.logical L 0 ys) : 2*L+3 ≤ ys.length := by
  by_cases hL : L = 0
  · subst hL; have := TwoFlag.Chain.logical_three (L := 0) h; omega
  have := TwoFlag.Chain.bound_at (L := L) (by omega) (fun _ w => open Classical in if w = TwoFlag.Chain.zeroMask then 0 else 4) (by
    intro f _ w n _ i
    dsimp only
    split
    · rename_i e; subst e
      unfold TwoFlag.Chain.normMask
      split <;> cases n <;> cases i <;> decide
    · exact score_small _ _ _) (ys := ys) (ms := []) h (by intro u hu; cases hu) List.nodup_nil
  have z : ∀ l : List TwoFlag.Chain.Addr, (l.map fun _ => (0 : Int)).sum = 0 := by
    intro l
    induction l with
    | nil => rfl
    | cons f l ih => rw [List.map_cons, List.sum_cons, ih]; rfl
  simp only [TwoFlag.Chain.atFace, if_true, z, TwoFlag.Chain.dist, List.foldl_nil] at this
  omega

theorem shortest (L : Nat) : ∃ ys, Sharp.logical L 0 ys ∧ ys.length = 2*L+3 := by
  by_cases hL : L = 0
  · subst hL
    obtain ⟨ps, ms, h, legal, _, w⟩ := (TwoFlag.Chain.distance_three fun _ => 0).1
    have : ms = [] := List.eq_nil_iff_forall_not_mem.mpr fun u hu => by have := legal u hu; omega
    subst this
    refine ⟨ps, h, ?_⟩
    simp [TwoFlag.Chain.dist] at w
    omega
  · obtain ⟨ys, h, len, _⟩ := TwoFlag.Chain.sharp_at (L := L) (a := 0) (b := 0) (by omega) TwoFlag.Chain.zeroMask true .zero false
      fun _ => rfl
    refine ⟨ys, h, ?_⟩
    simp only [TwoFlag.Chain.dist] at len
    omega

/-- **The code has distance `2L+3`.** -/
theorem code_distance (L : Nat) : (∃ e, Logical L e ∧ e.length = 2*L+3) ∧ ∀ e, Logical L e → 2*L+3 ≤ e.length := by
  constructor
  · obtain ⟨ys, h, len⟩ := shortest L
    exact ⟨_, (is_logical h).2, by rw [List.length_map, len]⟩
  · intro e h
    obtain ⟨ys, i⟩ := logical_is h
    have : ys.length = e.length := by
      rw [← List.length_map (f := Sharp.xy)]
      exact same_length (xy_nodup i.1.1) h.1 fun q => (i.2 q).symm.trans decide_eq_true_iff
    rw [← this]
    exact code_bound i.1

/-! ### One round -/

theorem round_zero {P : Plan} {L : Nat} {s : Bool} {k : Column} (v : k.Valid P L 1 s) : ∀ g, k.gadget = some g → g.round = 0 := by
  intro g e
  cases k with
  | data q => cases e
  | flag g i => cases e; have := v.1.1; omega
  | ancilla g ps => cases e; have := v.1.1; omega

theorem error_of {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) {s : Bool} {C : List Column}
    (valid : ∀ k ∈ C, k.Valid P L 1 s) (quiet : Silent C) {ys : Points} (log : Is L (total C) ys) :
    ∃ F, (RoundError L c F ∧ OddWeight (final c F) s) ∧ cost F ≤ C.length := by
  obtain ⟨F, f1, f2, _, f3, f4⟩ := realize (r := 0) (by decide) s (fun a ha => h.planned _ ⟨by simp, ha⟩) C
    fun k hk => ⟨valid k hk, round_zero (valid k hk)⟩
  have dat (q : Qubit) : (final c F (.data q)).part s = total C q := f4 _ trivial
  suffices weight : OddWeight (final c F) s by
    refine ⟨F, ⟨⟨f1, fun g i _ => ?_, fun a x ha => ?_, s, weight⟩, weight⟩, f2⟩
    · unfold raised
      by_cases t : g.isX = s
      · rw [t, f4 (.flag g i) t]; exact quiet g i
      · have : g.isX = !s := by cases s <;> simpa using t
        rw [this]; exact f3 _
    · unfold parity
      by_cases t : x = s
      · subst t; simp only [dat]; exact log.even ha
      · have : x = !s := by cases s <;> cases x <;> simp_all
        rw [this]
        simp only [f3]
        rw [List.countP_eq_zero.mpr (by simp)]; rfl
  obtain ⟨e, nd, mem, w⟩ := log.weight
  exact ⟨e, nd, fun q => by rw [dat]; exact mem q, w⟩

theorem round_columns {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) {F : List Fault} (hF : RoundError L c F)
    {s : Bool} (odd : OddWeight (final c F) s) :
    ∃ C : List Column, C.length ≤ cost F ∧ (∀ k ∈ C, k.Valid P L 1 s) ∧ Silent C ∧ ∃ ys, Is L (total C) ys := by
  obtain ⟨len, quiet, even, _⟩ := hF
  obtain ⟨e, nd, mem, w⟩ := odd
  obtain ⟨C, c1, c2, c3, c4⟩ := circuit_columns h len s fun g i on _ => quiet g i on
  exact ⟨C, c1, c2, c3, is_of_odd (L := L) (T := total C) (fun q => total_on c2)
    (fun a ha => by rw [show total C = _ from funext c4]; exact even a s ha) ⟨e, nd, fun q => by rw [c4]; exact mem q, w⟩⟩

theorem round_lower {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1)
    (hr : ∀ s a b, a+b < L → Robust P L 1 s a b) {F : List Fault} (hF : RoundError L c F) : 2*L+3 ≤ cost F := by
  obtain ⟨s, w⟩ := hF.2.2.2
  obtain ⟨C, c1, c2, c3, ys, log⟩ := round_columns h hF w
  exact Nat.le_trans (columns_bound (hr s) c2 c3 log) c1

theorem data_valid {P : Plan} {L R : Nat} {s : Bool} {E : List Qubit} (h : ∀ q ∈ E, OnCode L q) :
    ∀ k ∈ E.map Column.data, k.Valid P L R s := by
  intro k hk
  obtain ⟨q, hq, rfl⟩ := List.mem_map.mp hk
  exact h q hq

theorem round_upper {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) : ∃ F, RoundError L c F ∧ cost F ≤ 2*L+3 := by
  obtain ⟨ys, hy, len⟩ := shortest L
  obtain ⟨F, h1, h2⟩ := error_of h (s := true) (data_valid (is_logical hy).2.2.2.1) (silent_data _)
    ((is_logical hy).1.congr (total_nodup (xy_nodup hy.1)))
  exact ⟨F, h1.1, by simpa [len] using h2⟩

theorem distance_of {E : List Fault → Prop} {d : Nat} (h : ∃ F, E F ∧ cost F ≤ d) (l : ∀ F, E F → d ≤ cost F) :
    Distance E d := by
  obtain ⟨F, h1, h2⟩ := h
  exact ⟨⟨F, h1, Nat.le_antisymm h2 (l F h1)⟩, l⟩

/-- The set of four corners behind a value of the score. -/
def shape (r : Nat) (n : Bool) (i : TwoFlag.Chain.Slot) (neg : Bool) : List Sharp.Slot :=
  Sharp.slots.filter (TwoFlag.Chain.chosen r n i neg)

theorem shape_four (r : Nat) (n : Bool) (i : TwoFlag.Chain.Slot) (neg : Bool) : (shape r n i neg).length = 4 := by
  have : TwoFlag.Chain.chosen r n i neg = TwoFlag.Chain.chosen (r % 2) n i neg := by
    unfold TwoFlag.Chain.chosen Sharp.orient
    have : ((r : Int) + 0) % 2 = 0 ↔ (((r % 2 : Nat) : Int) + 0) % 2 = 0 := by omega
    simp only [this]
  rw [shape, this]
  rcases Nat.mod_two_eq_zero_or_one r with h | h <;> rw [h] <;> cases n <;> cases i <;> cases neg <;> decide

theorem not_pays {v : Mask} {w : Nat} {last : Bool} (h : ¬ Pays v w last) :
    ∃ (n : Bool) (i : TwoFlag.Chain.Slot) (neg : Bool), (last = true → n = true) ∧
      (w : Int) < if neg then -TwoFlag.Chain.score v n i else TwoFlag.Chain.score v n i := by
  simp only [Pays, Classical.not_forall] at h
  obtain ⟨n, hn, i, h⟩ := h
  by_cases p : (w : Int) < TwoFlag.Chain.score v n i
  · exact ⟨n, i, false, hn, by simpa using p⟩
  · exact ⟨n, i, true, hn, by simp only [if_true]; omega⟩

/-- If `w` faults leave the pattern `E` and this violates the condition, then with fewer than `4-w` data errors they leave a
critical pattern. -/
theorem near_pattern {L a b : Nat} (hl : a+b < L) {E : Mask} {w : Nat} (h : ¬ Pays (orient (a+b) E) w (boundary L (a+b))) :
    ∃ Y D : List Qubit, Critical L a b Y ∧ D.Nodup ∧ (∀ q ∈ D, q ∈ (Face.octagon a b).qubits) ∧
      (∀ q, decide (q ∈ Y) = (hits E a b q ^^ decide (q ∈ D))) ∧ w + D.length < 4 := by
  obtain ⟨n, i, neg, hn, lt⟩ := not_pays h
  obtain ⟨ys, hy, len, meets, _⟩ := TwoFlag.Chain.sharp_at hl E n i neg hn
  let at' (k : Sharp.Slot) : Qubit := vertex a b (number k)
  have inj : ∀ j k, at' j = at' k → j = k := fun j k e => by
    have := vertex_inj (number_lt j) (number_lt k) e
    rw [← slot_number j, ← slot_number k, this]
  let m := TwoFlag.Chain.chosen (a+b) n i neg
  let Y := (shape (a+b) n i neg).map at'
  have sn : (Sharp.slots).Nodup := by decide
  have ndY : Y.Nodup := (sn.filter _).map _ fun _ _ ne e => ne (inj _ _ e)
  let D := (Sharp.slots.filter fun k => E.atSlot k ^^ m k).map at'
  have ndD : D.Nodup := (sn.filter _).map _ fun _ _ ne e => ne (inj _ _ e)
  have all : ∀ k : Sharp.Slot, k ∈ Sharp.slots := by intro k; cases k <;> decide
  have corner (k : Sharp.Slot) : at' k ∈ (Face.octagon a b).qubits :=
    List.mem_map.mpr ⟨number k, by have := number_lt k; simp; omega, rfl⟩
  have mem (p : Sharp.Slot → Bool) (k : Sharp.Slot) : at' k ∈ (Sharp.slots.filter p).map at' ↔ p k = true := by
    rw [List.mem_map]
    constructor
    · rintro ⟨j, hj, e⟩; rw [← inj _ _ e]; exact (List.mem_filter.mp hj).2
    · exact fun h => ⟨k, List.mem_filter.mpr ⟨all k, h⟩, rfl⟩
  have bits (p : Sharp.Slot → Bool) (k : Sharp.Slot) : decide (at' k ∈ (Sharp.slots.filter p).map at') = p k :=
    Bool.eq_iff_iff.mpr (decide_eq_true_iff.trans (mem p k))
  refine ⟨Y, D, ⟨ndY, by rw [List.length_map]; exact shape_four _ _ _ _, ys.map Sharp.xy, (is_logical hy).2, ?_, ?_⟩,
    ndD, ?_, ?_, ?_⟩
  · simp only [TwoFlag.Chain.dist] at len; rw [List.length_map]; omega
  · intro q
    constructor
    · intro hq
      obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hq
      refine ⟨?_, corner k⟩
      have := (meets k).mpr (List.mem_filter.mp hk).2
      rw [← mem_xy, xy_number] at this
      exact this
    · rintro ⟨h1, h2⟩
      obtain ⟨k, hk, rfl⟩ := List.mem_map.mp h2
      have hk : k < 8 := by simp at hk; omega
      rw [← number_slot hk] at h1 ⊢
      rw [← xy_number, mem_xy] at h1
      exact (mem m (slot k)).mpr ((meets _).mp h1)
  · intro q hq
    obtain ⟨k, _, rfl⟩ := List.mem_map.mp hq
    exact corner k
  · intro q
    by_cases on : ∃ k, at' k = q
    · obtain ⟨k, rfl⟩ := on
      have h1 : decide (at' k ∈ Y) = m k := bits m k
      have h2 : decide (at' k ∈ D) = (E.atSlot k ^^ m k) := bits _ k
      rw [hits_slot, h1, h2]
      cases E.atSlot k <;> cases m k <;> rfl
    · have no (p : Sharp.Slot → Bool) : q ∉ (Sharp.slots.filter p).map at' := fun hm => by
        obtain ⟨k, _, e⟩ := List.mem_map.mp hm; exact on ⟨k, e⟩
      have h1 : hits E a b q = false := by
        rw [hits, List.map_map, decide_eq_false_iff_not]
        intro hm
        obtain ⟨k, _, e⟩ := List.mem_map.mp hm
        exact on ⟨k, by rw [← e]; exact (xy_number a b k).symm⟩
      have h2 : decide (q ∈ D) = false := decide_eq_false (no _)
      have h3 : decide (q ∈ Y) = false := decide_eq_false (no _)
      rw [h1, h2, h3]; rfl
  · have sc := TwoFlag.Chain.score_bridge (a+b) (orient (a+b) E) n i neg
    rw [TwoFlag.Chain.orient_twice] at sc
    rw [← sc] at lt
    have count : ((Sharp.slots.filter fun k => E.atSlot k ^^ m k).length : Int) = 4 - Sharp.score m E.atSlot := by
      unfold Sharp.score
      have four : (Sharp.slots.filter m).length = 4 := shape_four (a+b) n i neg
      rw [List.filter_filter]
      have : ∀ l : List Sharp.Slot, ((l.filter fun k => E.atSlot k ^^ m k).length : Int) =
          (l.filter m).length - (2 * (l.filter fun k => m k && E.atSlot k).length - (l.filter E.atSlot).length) := by
        intro l
        induction l with
        | nil => rfl
        | cons k l ih =>
          simp only [List.filter_cons]
          cases E.atSlot k <;> cases m k <;> simp <;> omega
      rw [this, four]; rfl
    rw [List.length_map]
    change (w : Int) < Sharp.score m E.atSlot at lt
    omega

/-- An octagon that is not robust has a critical pattern that at most three columns leave. -/
theorem pattern_of {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} (hl : a+b < L) (h : ¬ Robust P L R s a b) :
    ∃ (Y : List Qubit) (C : List Column), Critical L a b Y ∧ (∀ k ∈ C, k.Valid P L R s) ∧ Silent C ∧
      (∀ q, total C q = decide (q ∈ Y)) ∧ C.length < 4 := by
  simp only [Robust, Classical.not_forall] at h
  obtain ⟨A, own, quiet, h⟩ := h
  obtain ⟨Y, D, crit, ndD, on, tot, lt⟩ := near_pattern hl h
  refine ⟨Y, A ++ D.map .data, crit, fun k hk => ?_, (silent_append (silent_data D)).mpr quiet, fun q => ?_, by simpa using lt⟩
  · rcases List.mem_append.mp hk with hk | hk
    · exact (own k hk).1
    · exact data_valid (E := D) (fun q hq => ⟨.octagon a b, hl, on q hq⟩) k hk
  · rw [total_append, octagon_total own, total_nodup ndD, tot]

theorem rest_length {Y e : List Qubit} (he : e.Nodup) (hY : Y.Nodup) (h : ∀ q ∈ Y, q ∈ e) :
    Y.length + (e.filter fun q => !decide (q ∈ Y)).length = e.length := by
  have h2 : (e.filter fun q => decide (q ∈ Y)).length = Y.length := same_length (he.filter _) hY fun q => by
    simp only [List.mem_filter, decide_eq_true_eq]
    exact ⟨fun h => h.2, fun m => ⟨h q m, m⟩⟩
  rw [← h2]
  exact split_length (fun q => decide (q ∈ Y)) e

/-- Four qubits of a logical operator of weight `2L+3` cannot be left by fewer than four columns if the distance is `2L+3`. -/
theorem robust_of {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1)
    (d : ∀ F, RoundError L c F → 2*L+3 ≤ cost F) (s : Bool) {a b : Nat} (hl : a+b < L) : Robust P L 1 s a b := by
  refine Classical.byContradiction fun no => ?_
  obtain ⟨Y, C, ⟨nd, four, e, log, len, mem⟩, valid, quiet, tot, lt⟩ := pattern_of hl no
  let Z := e.filter fun q => !decide (q ∈ Y)
  have ndZ : Z.Nodup := log.1.filter _
  have count : Y.length + Z.length = e.length := rest_length log.1 nd fun q hq => ((mem q).mp hq).1
  obtain ⟨ys, i⟩ := logical_is log
  obtain ⟨F, f1, f2⟩ := error_of h (s := s) (C := C ++ Z.map .data) (ys := ys) (fun k hk => by
      rcases List.mem_append.mp hk with hk | hk
      · exact valid k hk
      · exact data_valid (E := Z) (fun q hq => log.2.2.1 q (List.mem_filter.mp hq).1) k hk)
    ((silent_append (silent_data Z)).mpr quiet) (i.congr fun q => by
      rw [total_append, tot, total_nodup ndZ]
      by_cases hY : q ∈ Y
      · simp [hY, ((mem q).mp hY).1, Z]
      · simp [hY, Z])
  have := d F f1.1
  rw [List.length_append, List.length_map] at f2
  omega

/-- One round has distance `2L+3` if and only if every octagon is robust. -/
theorem round_iff {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) :
    Distance (RoundError L c) (2*L+3) ↔ ∀ s a b, a+b < L → Robust P L 1 s a b :=
  ⟨fun d s _ _ hl => robust_of h d.2 s hl, fun hr => distance_of (round_upper h) fun _ => round_lower h hr⟩

/-- **Critical patterns decide the distance**, with a schedule of its own for every octagon and type of check. -/
theorem critical_patterns {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) :
    Distance (RoundError L c) (2*L+3) ↔
      ∀ a b Y, a+b < L → Critical L a b Y → ∀ x F, Leaves L c F x Y → 4 ≤ cost F := by
  rw [round_iff h]
  constructor
  · intro hr a b Y _ ⟨nd, four, e, log, len, mem⟩ x F ⟨f1, f2, f3⟩
    obtain ⟨C, c1, c2, c3, c4⟩ := circuit_columns h f1 x fun g i on _ => f2 g i on
    let Z := e.filter fun q => !decide (q ∈ Y)
    have ndZ : Z.Nodup := log.1.filter _
    have count : Y.length + Z.length = e.length := rest_length log.1 nd fun q hq => ((mem q).mp hq).1
    obtain ⟨ys, i⟩ := logical_is log
    have tot (q : Qubit) : total C q = decide (q ∈ Y) := by
      rw [c4, Bool.eq_iff_iff, decide_eq_true_eq]; exact f3 q
    have := columns_bound (hr x) (C := C ++ Z.map .data) (ys := ys) (fun k hk => by
        rcases List.mem_append.mp hk with hk | hk
        · exact c2 k hk
        · exact data_valid (E := Z) (fun q hq => log.2.2.1 q (List.mem_filter.mp hq).1) k hk)
      ((silent_append (silent_data Z)).mpr c3) (i.congr fun q => by
        rw [total_append, tot, total_nodup ndZ]
        by_cases hY : q ∈ Y
        · simp [hY, ((mem q).mp hY).1, Z]
        · simp [hY, Z])
    rw [List.length_append, List.length_map] at this
    omega
  · intro hc s a b hl
    refine Classical.byContradiction fun no => ?_
    obtain ⟨Y, C, crit, valid, quiet, tot, lt⟩ := pattern_of hl no
    obtain ⟨F, f1, f2, _, f3, f4⟩ := realize (r := 0) (by decide) s (fun a ha => h.planned _ ⟨by simp, ha⟩) C
      fun k hk => ⟨valid k hk, round_zero (valid k hk)⟩
    have := hc a b Y hl crit s F ⟨f1, fun g i _ => ?_, fun q => ?_⟩
    · omega
    · unfold raised
      by_cases t : g.isX = s
      · rw [t, f4 (.flag g i) t]; exact quiet g i
      · have : g.isX = !s := by cases s <;> simpa using t
        rw [this]; exact f3 _
    · rw [f4 (.data q) trivial, ← decide_eq_true_iff (p := q ∈ Y), ← tot]; exact Iff.rfl

end Spec
