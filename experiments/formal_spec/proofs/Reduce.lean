import Transfer
import Counts

/-! The single-octagon test and the column formulation of distance. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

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
  let Z := y.filter fun q => !decide (q ∈ Y)
  have count : Y.length + Z.length = y.length := rest_length log.1 nd fun q hq => ((mem q).mp hq).1
  have ndZ : Z.Nodup := log.1.filter _
  have := H A (e ++ Z) y ok (fun q hq => by
      rcases List.mem_append.mp hq with hq | hq
      · exact one q hq
      · exact log.2.2.1 q (List.mem_filter.mp hq).1) log <| by
    intro q
    have hY : odd ((left a b A ++ e).count q) = decide (q ∈ Y) := by
      rw [Bool.eq_iff_iff, decide_eq_true_eq]
      exact (add q).symm
    rw [← List.append_assoc, List.count_append, odd_add, hY, odd_count, ← total_data, total_nodup ndZ]
    by_cases h : q ∈ Y
    · simp [Z, h, ((mem q).mp h).1]
    · simp [Z, h]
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
