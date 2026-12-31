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
  have bound := move_bound (by omega) h (ms := []) (by simp [TwoFlag.Chain.Legal]) List.nodup_nil
    (fun _ => 0) rfl (by simp [TwoFlag.Chain.atFace])
  simp [TwoFlag.Chain.dist] at bound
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
  exact Nat.eq_zero_of_le_zero (Nat.le_of_lt_succ (v.owned e).1.1)

/-- In one round every silent list can be implemented without raising
a flag or introducing any error in the other component. -/
private theorem realize_silent {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1)
    {s : Bool} {C : List Column} (valid : ∀ k ∈ C, k.Valid P L 1 s) (quiet : Silent C) :
    ∃ F, F.length = c.length ∧ cost F ≤ C.length ∧ (∀ g i, raised (final c F) g i = false) ∧
      (∀ w, (final c F w).part (!s) = false) ∧ ∀ q, (final c F (.data q)).part s = total C q := by
  obtain ⟨F, len, cost, _, clean, hit⟩ := realize (r := 0) (by decide) s
    (fun a ha => h.planned _ ⟨by simp, ha⟩) C fun k hk => ⟨valid k hk, round_zero (valid k hk)⟩
  refine ⟨F, len, cost, fun g i => ?_, clean, fun _ => hit _ trivial⟩
  unfold raised
  by_cases t : g.isX = s
  · rw [t, hit (.flag g i) t]; exact quiet g i
  · rw [Bool.eq_not_of_ne t]; exact clean _

theorem error_of {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) {s : Bool} {C : List Column}
    (valid : ∀ k ∈ C, k.Valid P L 1 s) (quiet : Silent C) {ys : Points} (log : Is L (total C) ys) :
    ∃ F, (RoundError L c F ∧ OddWeight (final c F) s) ∧ cost F ≤ C.length := by
  obtain ⟨F, len, cost, flags, clean, dat⟩ := realize_silent h valid quiet
  obtain ⟨e, nd, mem, w⟩ := log.weight
  have weight : OddWeight (final c F) s := ⟨e, nd, fun q => by rw [dat]; exact mem q, w⟩
  refine ⟨F, ⟨⟨len, fun g i _ => flags g i, fun a x ha => ?_, s, weight⟩, weight⟩, cost⟩
  unfold parity
  by_cases t : x = s
  · subst t; simp only [dat]; exact log.even ha
  · rw [Bool.eq_not_of_ne t]; simp [clean, odd]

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
  rw [List.forall_mem_map]
  exact h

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
  rw [shape, chosen_mod]
  rcases Nat.mod_two_eq_zero_or_one r with h | h <;> rw [h] <;> cases n <;> cases i <;> cases neg <;> decide

theorem corners_on {a b : Nat} {p : Sharp.Slot → Bool} {q : Qubit}
    (hq : q ∈ corners a b p) : q ∈ (Face.octagon a b).qubits := by
  obtain ⟨k, _, rfl⟩ := List.mem_map.mp hq
  exact List.mem_map.mpr ⟨number k, by have := number_lt k; simp; omega, rfl⟩

/-- Every allowed shape occurs on a minimum logical operator. -/
theorem chosen_critical {L a b : Nat} (hl : a+b < L) (n : Bool) (i : TwoFlag.Chain.Slot) (neg : Bool)
    (hn : boundary L (a+b) = true → n = true) :
    Critical L a b (corners a b (TwoFlag.Chain.chosen (a+b) n i neg)) := by
  obtain ⟨ys, hy, len, meets, _⟩ := TwoFlag.Chain.sharp_at hl TwoFlag.Chain.zeroMask n i neg hn
  refine ⟨corners_nodup _ _ _, ?_, ys.map Sharp.xy, (is_logical hy).2, ?_, fun q => ?_⟩
  · rw [corners, List.length_map]; exact shape_four _ _ _ _
  · simp only [TwoFlag.Chain.dist] at len; rw [List.length_map]; omega
  · by_cases on : q ∈ (Face.octagon a b).qubits
    · obtain ⟨k, rfl⟩ := of_corner on
      rw [mem_corners, and_iff_left on, ← xy_number, mem_xy]
      exact (meets k).symm
    · exact ⟨fun h => False.elim (on (corners_on h)), fun h => False.elim (on h.2)⟩

theorem not_pays {v : Mask} {w : Nat} {last : Bool} (h : ¬ Pays v w last) :
    ∃ (n : Bool) (i : TwoFlag.Chain.Slot) (neg : Bool), (last = true → n = true) ∧
      (w : Int) < if neg then -TwoFlag.Chain.score v n i else TwoFlag.Chain.score v n i := by
  simp only [Pays, Classical.not_forall] at h
  obtain ⟨n, hn, i, h⟩ := h
  by_cases p : (w : Int) < TwoFlag.Chain.score v n i
  · exact ⟨n, i, false, hn, p⟩
  · exact ⟨n, i, true, hn, by simp only [if_true]; omega⟩

/-- The score is the number of saved data errors when a pulse is
completed to the chosen four-set by its symmetric difference. -/
private theorem shape_cost (m v : Sharp.Slot → Bool) :
    ((Sharp.slots.filter fun k => v k ^^ m k).length : Int) =
      (Sharp.slots.filter m).length - Sharp.score m v := by
  unfold Sharp.score
  rw [List.filter_filter]
  generalize Sharp.slots = l
  induction l with
  | nil => rfl
  | cons k l ih =>
    simp only [List.filter_cons]
    cases v k <;> cases m k <;> simp <;> omega

/-- A failed price test means that completing some allowed shape costs less than four. -/
theorem cheap_shape {r : Nat} {E : Mask} {w : Nat} {last : Bool} (h : ¬ Pays (orient r E) w last) :
    ∃ n i neg, (last = true → n = true) ∧
      w + (Sharp.slots.filter fun k => E.atSlot k ^^ TwoFlag.Chain.chosen r n i neg k).length < 4 := by
  obtain ⟨n, i, neg, hn, lt⟩ := not_pays h
  refine ⟨n, i, neg, hn, ?_⟩
  have sc := TwoFlag.Chain.score_bridge r (orient r E) n i neg
  rw [TwoFlag.Chain.orient_twice] at sc
  rw [← sc] at lt
  have count := shape_cost (TwoFlag.Chain.chosen r n i neg) E.atSlot
  have four := shape_four r n i neg
  unfold shape at four
  omega

/-- If `w` faults leave the pattern `E` and this violates the condition, then with fewer than `4-w` data errors they leave a
critical pattern. -/
theorem near_pattern {L a b : Nat} (hl : a+b < L) {E : Mask} {w : Nat} (h : ¬ Pays (orient (a+b) E) w (boundary L (a+b))) :
    ∃ Y D : List Qubit, Critical L a b Y ∧ D.Nodup ∧ (∀ q ∈ D, q ∈ (Face.octagon a b).qubits) ∧
      (∀ q, decide (q ∈ Y) = (hits E a b q ^^ decide (q ∈ D))) ∧ w + D.length < 4 := by
  obtain ⟨n, i, neg, hn, lt⟩ := cheap_shape h
  let m := TwoFlag.Chain.chosen (a+b) n i neg
  refine ⟨corners a b m, corners a b (fun k => E.atSlot k ^^ m k),
    chosen_critical hl n i neg hn, corners_nodup _ _ _, fun _ h => corners_on h, ?_, ?_⟩
  · intro q
    by_cases on : q ∈ (Face.octagon a b).qubits
    · obtain ⟨k, rfl⟩ := of_corner on
      rw [hits_slot]
      have bit (p : Sharp.Slot → Bool) : decide (vertex a b (number k) ∈ corners a b p) = p k :=
        Bool.eq_iff_iff.mpr (decide_eq_true_iff.trans (mem_corners _ _ _ _))
      rw [bit, bit]; simp
    · have no (p) : q ∉ corners a b p := fun h => on (corners_on h)
      simp [hits_corners, no]
  · simpa [corners, m] using lt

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

/-- Counting a subset of a duplicate-free list just gives its size. -/
theorem count_subset {u v : List Qubit} (hu : u.Nodup) (hv : v.Nodup) (sub : v ⊆ u) :
    u.countP (fun q => decide (q ∈ v)) = v.length := by
  rw [List.countP_eq_length_filter]
  refine same_length (hu.filter _) hv fun q => ?_
  simp [and_iff_right_of_imp (show q ∈ v → q ∈ u from fun h => sub h)]

theorem rest_length {Y e : List Qubit} (he : e.Nodup) (hY : Y.Nodup) (h : ∀ q ∈ Y, q ∈ e) :
    Y.length + (e.filter fun q => !decide (q ∈ Y)).length = e.length := by
  rw [← count_subset he hY (fun _ => h _), List.countP_eq_length_filter]
  exact split_length (fun q => decide (q ∈ Y)) e

/-- Complete the same four-set in any experiment. The extra columns
are data errors on the remaining qubits of a shortest logical operator. -/
theorem Critical.complete {P : Plan} {L R a b : Nat} {s : Bool} {Y : List Qubit} {C : List Column}
    (crit : Critical L a b Y) (valid : ∀ k ∈ C, k.Valid P L R s)
    (quiet : Silent C) (tot : ∀ q, total C q = decide (q ∈ Y)) :
    ∃ (Z : List Qubit) (ys : Points), (C ++ Z.map Column.data).length + 4 = 2*L+3 + C.length ∧
      (∀ k ∈ C ++ Z.map .data, k.Valid P L R s) ∧ Silent (C ++ Z.map .data) ∧
      Is L (total (C ++ Z.map .data)) ys := by
  obtain ⟨nd, four, e, log, len, mem⟩ := crit
  let Z := e.filter fun q => !decide (q ∈ Y)
  have ndZ : Z.Nodup := log.1.filter _
  obtain ⟨ys, i⟩ := logical_is log
  refine ⟨Z, ys, ?_, ?_, (silent_append (silent_data Z)).mpr quiet, i.congr fun q => ?_⟩
  · have count : Y.length + Z.length = e.length := rest_length log.1 nd fun q hq => ((mem q).mp hq).1
    rw [List.length_append, List.length_map]; omega
  · rw [List.forall_mem_append]
    exact ⟨valid, data_valid fun q hq => log.2.2.1 q (List.mem_filter.mp hq).1⟩
  · rw [total_append, tot, total_nodup ndZ]
    by_cases hit : q ∈ Y
    · simp [hit, ((mem q).mp hit).1, Z]
    · simp [hit, Z]

/-- Four qubits of a logical operator of weight `2L+3` cannot be left by fewer than four columns if the distance is `2L+3`. -/
private theorem critical_cost {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1)
    (d : ∀ F, RoundError L c F → 2*L+3 ≤ cost F) {s : Bool} {a b : Nat}
    {Y : List Qubit} {C : List Column} (crit : Critical L a b Y)
    (valid : ∀ k ∈ C, k.Valid P L 1 s) (quiet : Silent C)
    (tot : ∀ q, total C q = decide (q ∈ Y)) : 4 ≤ C.length := by
  obtain ⟨Z, ys, count, ok, silent, log⟩ := crit.complete valid quiet tot
  obtain ⟨F, err, bound⟩ := error_of h ok silent log
  have := d F err.1
  omega

theorem robust_of {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1)
    (d : ∀ F, RoundError L c F → 2*L+3 ≤ cost F) (s : Bool) {a b : Nat} (hl : a+b < L) : Robust P L 1 s a b := by
  refine Classical.byContradiction fun no => ?_
  obtain ⟨Y, C, crit, valid, quiet, tot, lt⟩ := pattern_of hl no
  exact Nat.not_le.mpr lt (critical_cost h d crit valid quiet tot)

/-- One round has distance `2L+3` if and only if every octagon is robust. -/
theorem round_iff {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) :
    Distance (RoundError L c) (2*L+3) ↔ ∀ s a b, a+b < L → Robust P L 1 s a b :=
  ⟨fun d s _ _ hl => robust_of h d.2 s hl, fun hr => distance_of (round_upper h) fun _ => round_lower h hr⟩

/-- **Critical patterns decide the distance**, with a schedule of its own for every octagon and type of check. -/
theorem critical_patterns {c : List Op} {P : Plan} {L : Nat} (h : Measures c P L 1) :
    Distance (RoundError L c) (2*L+3) ↔
      ∀ a b Y, a+b < L → Critical L a b Y → ∀ x F, Leaves L c F x Y → 4 ≤ cost F := by
  constructor
  · intro hd a b Y _ crit x F ⟨len, flags, bits⟩
    obtain ⟨C, bound, valid, quiet, data⟩ := circuit_columns h len x fun g i on _ => flags g i on
    refine Nat.le_trans (critical_cost h hd.2 crit valid quiet ?_) bound
    intro q
    rw [data, Bool.eq_iff_iff, decide_eq_true_eq]; exact bits q
  · intro hc
    refine (round_iff h).mpr (fun s a b hl => Classical.byContradiction fun no => ?_)
    obtain ⟨Y, C, crit, valid, quiet, tot, lt⟩ := pattern_of hl no
    obtain ⟨F, len, bound, flags, _, data⟩ := realize_silent h valid quiet
    have := hc a b Y hl crit s F ⟨len, fun g i _ => flags g i, fun q => by rw [data, tot, decide_eq_true_eq]⟩
    omega

end Spec
