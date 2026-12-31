import Distance

/-! The list of the critical patterns. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary Move zeroMask atFace normMask normMask_row)

/-- The critical patterns are exactly the shapes of the condition. -/
theorem critical_iff {L a b : Nat} (hl : a+b < L) {Y : List Qubit} (nd : Y.Nodup) :
    Critical L a b Y ↔ ∃ n i neg, (boundary L (a+b) = true → n = true) ∧
      ∀ q, q ∈ Y ↔ q ∈ corners a b (TwoFlag.Chain.chosen (a+b) n i neg) := by
  constructor
  · rintro ⟨_, four, e, log, len, mem⟩
    let v := maskOf (Y.map Column.data) a b
    have vs (k : Sharp.Slot) : v.atSlot k = decide (vertex a b (number k) ∈ Y) := by
      rw [mask_slot, total_nodup nd]
    have inY (q : Qubit) : q ∈ Y ↔ q ∈ corners a b v.atSlot := by
      by_cases on : q ∈ (Face.octagon a b).qubits
      · obtain ⟨k, rfl⟩ := of_corner on
        rw [mem_corners, vs, decide_eq_true_eq]
      · exact ⟨fun h => False.elim (on ((mem q).mp h).2), fun h => False.elim (on (corners_on h))⟩
    -- If three fails to pay, the symmetric difference has size below one.
    by_cases paid : Pays (orient (a+b) v) 3 (boundary L (a+b))
    case neg =>
      obtain ⟨n, i, neg, hn, cheap⟩ := cheap_shape (w := 3) paid
      let m := TwoFlag.Chain.chosen (a+b) n i neg
      have no : (Sharp.slots.filter fun k => v.atSlot k ^^ m k) = [] :=
        List.eq_nil_of_length_eq_zero (by unfold m; omega)
      have eq : Sharp.slots.filter v.atSlot = Sharp.slots.filter m :=
        List.filter_congr fun k hk => by simpa using List.filter_eq_nil_iff.mp no k hk
      exact ⟨n, i, neg, hn, fun q => by rw [inY, corners, eq]; rfl⟩
    -- Conversely, paying three for these four corners would beat the distance.
    exfalso
    obtain ⟨ys, i⟩ := logical_is log
    let u : Move := ⟨a, b, v⟩
    have legal : TwoFlag.Chain.Legal L [u] := by
      simp only [TwoFlag.Chain.Legal, List.mem_singleton, forall_eq, u, TwoFlag.Chain.cell, Move.pos]
      omega
    have uniq : TwoFlag.Chain.Uniq [u] := by simp [TwoFlag.Chain.Uniq]
    classical
    let fee (w : Mask) : Int := if w = zeroMask then 0 else 3
    have bound := move_bound (by omega) i.1 legal uniq fee (by simp [fee]) (by
      intro f _ nz
      have pos : u.pos = f := Classical.byContradiction fun ne =>
        nz (by rw [atFace, if_neg ne]; rfl)
      subst f
      rw [show fee (atFace [u] u.pos) = 3 by simp [fee, nz]]
      simpa only [atFace, if_true, u, Move.pos, normMask_row, boundary_cast] using paid)
    have price : fee u.error ≤ 3 := by unfold fee; split <;> decide
    have left : (Move.act ys u).length ≤ (e.filter fun q => !decide (q ∈ Y)).length := by
      refine residual_length [(a,b)] (fun _ => v) ys _ (TwoFlag.Chain.fold_valid legal i.1.1 i.1.2.1).1 fun q => ?_
      rw [← total_data, total_nodup (log.1.filter _)]
      rw [Bool.eq_iff_iff, decide_eq_true_eq, ← i.2]
      by_cases h : q ∈ Y
      · simp [hits_corners, ← inY, h, ((mem q).mp h).1]
      · simp [hits_corners, ← inY, h]
    have count := rest_length log.1 nd fun q hq => ((mem q).mp hq).1
    simp [TwoFlag.Chain.dist] at bound
    omega
  · rintro ⟨n, i, neg, hn, h⟩
    obtain ⟨nd', four, e, log, len, mem⟩ := chosen_critical hl n i neg hn
    exact ⟨nd, (same_length nd nd' h).trans four, e, log, len, fun q => (h q).trans (mem q)⟩

/-! ### The numbers of critical patterns -/

def every : List (Bool × TwoFlag.Chain.Slot × Bool) :=
  [true, false].flatMap fun n => [TwoFlag.Chain.Slot.zero,.one,.two,.four,.last].flatMap fun i => [(n, i, true), (n, i, false)]

-- Generate the 20 signed shapes directly, keeping just ten at the boundary.
private def codes (r : Nat) (last : Bool) : List (List Nat) :=
  (every.filter fun x => !last || x.1).map fun x =>
    [0,1,2,3,4,5,6,7].filter fun j => TwoFlag.Chain.chosen r x.1 x.2.1 x.2.2 (slot j)

-- An increasing list of labels is determined by its eight membership bits.
private theorem filter_labels {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) (f : Nat → Bool)
    (h : ∀ k, decide (number k ∈ p) = f (number k)) : [0,1,2,3,4,5,6,7].filter f = p := by
  have eq (j : Nat) (hj : j ∈ [0,1,2,3,4,5,6,7]) : decide (j ∈ p) = f j := by
    have lt : j < 8 := by simp at hj; omega
    simpa only [number_slot lt] using h (slot j)
  rw [← List.filter_congr eq]
  have sub := hp.filter fun j => decide (j ∈ p)
  rw [List.filter_eq_self.mpr (fun j hj => decide_eq_true hj)] at sub
  exact (sub.eq_of_length_le (sub_length ((by decide : [0,1,2,3,4,5,6,7].Nodup).filter _)
    fun _ hj => of_decide_eq_true (List.mem_filter.mp hj).2)).symm

private theorem critical_codes {L a b : Nat} (hl : a+b < L) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔ p ∈ codes ((a+b) % 2) (boundary L (a+b)) := by
  have nd : (p.map (vertex a b)).Nodup :=
    (qubits_nodup (a := .octagon a b) (L := L) hl).sublist (hp.map _)
  have mem (k : Sharp.Slot) : vertex a b (number k) ∈ p.map (vertex a b) ↔ number k ∈ p := by
    rw [List.mem_map]
    constructor
    · rintro ⟨j, hj, e⟩
      have lt : j < 8 := by have := hp.subset hj; simp at this; omega
      rwa [← vertex_inj lt (number_lt k) e]
    · exact fun h => ⟨_, h, rfl⟩
  rw [critical_iff hl nd, codes, List.mem_map]
  have allowed (last n : Bool) : (!last || n) = true ↔ (last = true → n = true) := by
    cases last <;> simp
  constructor
  · rintro ⟨n, i, neg, hn, h⟩
    refine ⟨(n, i, neg), List.mem_filter.mpr ⟨List.mem_flatMap.mpr
      ⟨n, by cases n <;> decide, List.mem_flatMap.mpr ⟨i, by cases i <;> simp, by cases neg <;> simp⟩⟩,
      (allowed _ _).mpr hn⟩, filter_labels hp _ fun k => ?_⟩
    have := h (vertex a b (number k))
    rw [mem, mem_corners, chosen_mod] at this
    rw [slot_number, Bool.eq_iff_iff, decide_eq_true_eq]
    exact this
  · rintro ⟨⟨n, i, neg⟩, hx, rfl⟩
    refine ⟨n, i, neg, (allowed _ _).mp (List.mem_filter.mp hx).2, fun q => ?_⟩
    change q ∈ ((Sharp.slots.map number).filter fun j =>
      TwoFlag.Chain.chosen ((a+b)%2) n i neg (slot j)).map (vertex a b) ↔ _
    simp only [List.filter_map, List.map_map, Function.comp_def, slot_number, corners, ← chosen_mod]

-- Use the representative containing label 0 from each complementary pair.
-- Different choices may coincide, so insert each representative once.
private def reps (xs : List (List Nat)) : List (List Nat) :=
  (xs.filter fun p => decide (0 ∈ p)).foldr (fun p ps => ps.insert p) []

private theorem codes_sub {r : Nat} {last : Bool} {p : List Nat} (h : p ∈ codes r last) :
    p.Sublist [0,1,2,3,4,5,6,7] := by
  obtain ⟨_, _, rfl⟩ := List.mem_map.mp h
  exact List.filter_sublist

private theorem mem_reps {xs : List (List Nat)} {p : List Nat} (sub : p ∈ xs → p.Sublist [0,1,2,3,4,5,6,7]) :
    p ∈ reps xs ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ p ∈ xs := by
  have keep (ys : List (List Nat)) :
      p ∈ ys.foldr (fun q qs => qs.insert q) [] ↔ p ∈ ys := by
    induction ys with
    | nil => rfl
    | cons y ys ih => simp only [List.foldr_cons, List.mem_insert_iff, ih, List.mem_cons]
  rw [reps, keep, List.mem_filter, decide_eq_true_eq]
  exact ⟨fun h => ⟨sub h.1, h.2, h.1⟩, fun h => h.2.symm⟩

-- Only the first occurrence of each row parity is needed. A later row
-- has the same labels, and can only impose an extra boundary restriction.
private def patterns (L : Nat) : List (List Nat) :=
  reps ((List.range (min L 2)).flatMap fun r => codes r (boundary L r))

private theorem mem_patterns (L : Nat) (p : List Nat) :
    p ∈ patterns (min L 3) ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧
      ∃ a b, a+b < L ∧ Critical L a b (p.map (vertex a b)) := by
  rw [patterns, Nat.min_assoc, show min 3 2 = 2 by decide, mem_reps (fun h => by
    obtain ⟨_, _, h⟩ := List.mem_flatMap.mp h
    exact codes_sub h), List.mem_flatMap]
  refine and_congr_right fun hp => and_congr_right fun _ => ?_
  constructor
  · rintro ⟨r, hr, h⟩
    have ⟨inside, bit⟩ := Nat.lt_min.mp (List.mem_range.mp hr)
    refine ⟨r, 0, inside, (critical_codes inside hp).mpr ?_⟩
    rwa [Nat.add_zero, Nat.mod_eq_of_lt bit,
      show boundary L r = boundary (min L 3) r by simp [boundary]; omega]
  · rintro ⟨a, b, hl, h⟩
    have first := Nat.lt_of_le_of_lt (Nat.mod_le (a+b) 2) hl
    refine ⟨(a+b)%2, List.mem_range.mpr (Nat.lt_min.mpr ⟨first, Nat.mod_lt _ (by decide)⟩), ?_⟩
    obtain ⟨x, hx, rfl⟩ := List.mem_map.mp ((critical_codes hl hp).mp h)
    obtain ⟨mem, ok⟩ := List.mem_filter.mp hx
    refine List.mem_map.mpr ⟨x, List.mem_filter.mpr ⟨mem, ?_⟩, rfl⟩
    simp only [Bool.or_eq_true, Bool.not_eq_true', boundary, decide_eq_false_iff_not] at ok ⊢
    exact ok.imp_left fun _ => by omega

/-- **The critical patterns**: 5 at `d = 5`, 12 at `d = 7`, and the same 14 at all larger distances, each set contained
in the next.  A pattern is given by its labels in increasing order; of a pattern and its complement, the one with corner 0
is counted. -/
theorem pattern_counts : ∃ A B C : List (List Nat), A.Nodup ∧ B.Nodup ∧ C.Nodup ∧
    A.length = 5 ∧ B.length = 12 ∧ C.length = 14 ∧ (∀ p ∈ A, p ∈ B) ∧ (∀ p ∈ B, p ∈ C) ∧
    (∀ p, p ∈ A ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < 1 ∧ Critical 1 a b (p.map (vertex a b))) ∧
    (∀ p, p ∈ B ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < 2 ∧ Critical 2 a b (p.map (vertex a b))) ∧
    ∀ L, 3 ≤ L → ∀ p, p ∈ C ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ ∃ a b, a+b < L ∧ Critical L a b (p.map (vertex a b)) := by
  refine ⟨patterns 1, patterns 2, patterns 3, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_,
    mem_patterns 1, mem_patterns 2, fun L hL p => ?_⟩ <;> try decide +kernel
  simpa only [Nat.min_eq_right hL] using mem_patterns L p

/-! ### Reflected labels, boundary and interior octagons -/

/-- The reflection of the labels exchanges 0 with 1, 2 with 3, 4 with 5 and 6 with 7. -/
def reflect (p : List Nat) : List Nat := [0,1,2,3,4,5,6,7].filter fun k => decide ((if k % 2 = 0 then k+1 else k-1) ∈ p)

-- It suffices to check a symmetry on the generated shapes. Applying it
-- twice gives the reverse implication for any increasing list of labels.
private theorem symmetry {A B : List (List Nat)} {f : List Nat → List Nat} {p : List Nat}
    (inv : f (f p) = p) (forward : ∀ a ∈ A, f a ∈ B) (back : ∀ b ∈ B, f b ∈ A) :
    p ∈ A ↔ f p ∈ B :=
  ⟨forward _, fun h => by simpa only [inv] using back _ h⟩

/-- In rows with odd `a+b` the labels are reflected. -/
theorem critical_reflect {L L' a b a' b' : Nat} (h : a+b < L) (h' : a'+b' < L') (side : a+b+1 = L ↔ a'+b'+1 = L')
    (par : (a+b) % 2 ≠ (a'+b') % 2) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔ Critical L' a' b' ((reflect p).map (vertex a' b')) := by
  have last : boundary L (a+b) = boundary L' (a'+b') := by simpa [boundary] using side
  rw [critical_codes h hp, critical_codes h' (p := reflect p) List.filter_sublist, last]
  have inv : reflect (reflect p) = p := by
    rw [reflect]
    apply filter_labels hp
    intro k
    rw [Bool.eq_iff_iff, decide_eq_true_eq, decide_eq_true_eq, reflect, List.mem_filter, decide_eq_true_eq]
    cases k <;> simp [number]
  have step : ∀ r ∈ [0,1], ∀ s ∈ [0,1], r ≠ s → ∀ l, ∀ a ∈ codes r l, reflect a ∈ codes s l := by
    decide +kernel
  have bit (j : Nat) : j % 2 ∈ [0,1] := by simp; omega
  exact symmetry inv (step _ (bit _) _ (bit _) par _) (step _ (bit _) _ (bit _) par.symm _)

/-- The complement of a critical pattern on the octagon is critical. -/
theorem critical_complement {L a b : Nat} (h : a+b < L) {p : List Nat} (hp : p.Sublist [0,1,2,3,4,5,6,7]) :
    Critical L a b (p.map (vertex a b)) ↔
      Critical L a b (([0,1,2,3,4,5,6,7].filter fun k => decide (k ∉ p)).map (vertex a b)) := by
  rw [critical_codes h hp, critical_codes h (p := [0,1,2,3,4,5,6,7].filter fun k => decide (k ∉ p)) List.filter_sublist]
  let flip (q : List Nat) := [0,1,2,3,4,5,6,7].filter fun k => decide (k ∉ q)
  have inv : flip (flip p) = p := by
    unfold flip
    apply filter_labels hp
    intro k
    rw [Bool.eq_iff_iff]
    simp [show number k ∈ [0,1,2,3,4,5,6,7] by cases k <;> decide]
  have closed : ∀ j ∈ [0,1], ∀ l, ∀ a ∈ codes j l, flip a ∈ codes j l := by
    unfold flip
    decide +kernel
  have step := closed ((a+b)%2) (by simp; omega) (boundary L (a+b))
  exact symmetry inv step step

/-- A boundary octagon has five critical patterns; an interior octagon with the same orientation of the labels has these five and
four more. -/
theorem pattern_kinds (r : Nat) (hr : r < 2) : ∃ A B : List (List Nat), A.Nodup ∧ B.Nodup ∧ A.length = 5 ∧ B.length = 5+4 ∧ (∀ p ∈ A, p ∈ B) ∧
    ∀ L a b, a+b < L → (a+b) % 2 = r → ∀ p,
      (a+b+1 = L → (p ∈ A ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ Critical L a b (p.map (vertex a b)))) ∧
      (a+b+1 < L → (p ∈ B ↔ p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ Critical L a b (p.map (vertex a b)))) := by
  have facts : ∀ r ∈ [0, 1], (reps (codes r true)).Nodup ∧ (reps (codes r false)).Nodup ∧
      (reps (codes r true)).length = 5 ∧ (reps (codes r false)).length = 5+4 ∧
      ∀ p ∈ reps (codes r true), p ∈ reps (codes r false) := by
    decide +kernel
  obtain ⟨h1, h2, h3, h4, h5⟩ := facts r (by simp; omega)
  refine ⟨_, _, h1, h2, h3, h4, h5, fun L a b hl e p => ?_⟩
  have side (last : Bool) (h : boundary L (a+b) = last) : p ∈ reps (codes r last) ↔
      p.Sublist [0,1,2,3,4,5,6,7] ∧ 0 ∈ p ∧ Critical L a b (p.map (vertex a b)) := by
    rw [mem_reps codes_sub]
    refine and_congr_right fun hp => and_congr_right fun _ => ?_
    rw [critical_codes hl hp, e, h]
  exact ⟨fun h => side true (decide_eq_true h), fun h => side false (decide_eq_false (by omega))⟩

end Spec
