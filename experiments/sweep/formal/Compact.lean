import CompactCases

/-!
# A fixed list of 41 toggle selections

Compare two ancilla-level histories. The Hamming distance of their ten
targets is bounded by the number of times their levels disagree. Starting
one history high complements all data bits and preserves both flags.
This lets any cheaper selection cover all the tests it dominates.
-/

namespace TwoFlag.Chain.Examples

open Sharp.Slot

private def dataDist (x y : Mask) : Int :=
  bit (x.v0 ^^ y.v0) + bit (x.v1 ^^ y.v1) + bit (x.v2 ^^ y.v2) + bit (x.v3 ^^ y.v3) +
  bit (x.v4 ^^ y.v4) + bit (x.v5 ^^ y.v5) + bit (x.v6 ^^ y.v6) + bit (x.v7 ^^ y.v7)

private abbrev Trace := Target → Bool

private def readMask (p : Trace) : Mask :=
  ⟨p (.data v0), p (.data v1), p (.data v2), p (.data v3),
   p (.data v4), p (.data v5), p (.data v6), p (.data v7)⟩

private def outputDist (p q : Trace) : Int :=
  dataDist (readMask p) (readMask q) + bit (p (.flag false) ^^ q (.flag false)) +
    bit (p (.flag true) ^^ q (.flag true))

private def act (e : Target) (a : Bool) (p : Trace) : Trace :=
  fun t => (a && decide (e = t)) ^^ p t

private theorem xorCost : ∀ a b u v : Bool,
    bit ((a ^^ u) ^^ (b ^^ v)) ≤ bit (a ^^ b) + bit (u ^^ v) := by decide

private theorem outputStep (e : Target) (a b : Bool) (p q : Trace) :
    outputDist (act e a p) (act e b q) ≤ bit (a ^^ b) + outputDist p q := by
  have h := xorCost a b (p e) (q e)
  cases e with
  | data i =>
    cases i <;> simp [outputDist, dataDist, readMask, act] at h ⊢ <;> omega
  | flag f =>
    cases f <;> simp [outputDist, dataDist, readMask, act] at h ⊢ <;> omega

private theorem output_bound (es : List Target) (bs cs : List Bool) (a b : Bool)
    (hb : bs.length = es.length) (hc : cs.length = es.length) :
    outputDist (Gadget.scan es bs a) (Gadget.scan es cs b) ≤ runDist bs cs a b := by
  induction es generalizing bs cs a b with
  | nil =>
    cases bs <;> cases cs <;> simp at hb hc
    exact Int.le_refl 0
  | cons e es ih =>
    cases bs with
    | nil => simp at hb
    | cons i bs =>
      cases cs with
      | nil => simp at hc
      | cons j cs =>
        have h := ih bs cs (a ^^ i) (b ^^ j) (by simpa using hb) (by simpa using hc)
        exact Int.le_trans (outputStep e (a ^^ i) (b ^^ j)
          (Gadget.scan es bs (a ^^ i)) (Gadget.scan es cs (b ^^ j)))
          (Int.add_le_add (Int.le_refl _) h)

private theorem suffix_count (es : List Target) (t : Target) :
    Gadget.suffix es t = decide (es.count t % 2 = 1) := by
  induction es with
  | nil => rfl
  | cons e es ih =>
    rw [Gadget.suffix, ih, List.count_cons]
    by_cases he : e = t
    · subst e
      apply Bool.eq_iff_iff.mpr
      simp
      omega
    · simp [he]

private theorem initial (es : List Target) (bs : List Bool) (a b : Bool) (t : Target)
    (hw : bs.length = es.length) :
    Gadget.scan es bs (a ^^ b) t =
      (Gadget.scan es bs a t ^^ (b && Gadget.suffix es t)) := by
  induction es generalizing bs a with
  | nil => cases bs <;> simp [Gadget.scan, Gadget.suffix]
  | cons e es ih =>
    cases bs with
    | nil => simp at hw
    | cons u bs =>
      rw [Gadget.scan, Gadget.scan, Gadget.suffix,
          show ((a ^^ b) ^^ u) = ((a ^^ u) ^^ b) by
            rw [Bool.xor_assoc, Bool.xor_comm b u, ← Bool.xor_assoc],
          ih bs (a ^^ u) (by simpa using hw)]
      exact (by decide : ∀ w b v c d : Bool,
        (((w ^^ b) && v) ^^ (c ^^ (b && d))) =
        (((w && v) ^^ c) ^^ (b && (v ^^ d)))) _ _ _ _ _

private theorem initial_flag (S : Gadget) (bs : List Bool) (hw : bs.length = S.events.length)
    (a f : Bool) : Gadget.scan S.events bs a (.flag f) = S.residual bs f := by
  have h := initial S.events bs false a (.flag f) hw
  simpa [suffix_count, S.flag_count, Gadget.residual] using h

private theorem initial_data (S : Gadget) (bs : List Bool) (hw : bs.length = S.events.length)
    (a : Bool) (i : Sharp.Slot) :
    Gadget.scan S.events bs a (.data i) = (Gadget.scan S.events bs false (.data i) ^^ a) := by
  have h := initial S.events bs false a (.data i) hw
  simpa [suffix_count, S.data_count] using h

private theorem initial_mask (S : Gadget) (bs : List Bool) (hw : bs.length = S.events.length)
    (a : Bool) : readMask (Gadget.scan S.events bs a) =
      if a then (S.mask bs).flip else S.mask bs := by
  unfold readMask
  simp only [initial_data S bs hw a]
  cases a <;> simp [Gadget.mask, Mask.flip]

private theorem bit_bound : ∀ a b : Bool,
    bit a - bit b ≤ bit (a ^^ b) ∧ bit b - bit a ≤ bit (a ^^ b) := by decide

/-- A target mismatch can change the signed score by at most one. -/
private theorem score_bound (x y : Mask) (n : Bool) (i : Slot) :
    score x n i - score y n i ≤ dataDist x y ∧
    score y n i - score x n i ≤ dataDist x y := by
  have h₀ := bit_bound x.v0 y.v0
  have h₁ := bit_bound x.v1 y.v1
  have h₂ := bit_bound x.v2 y.v2
  have h₃ := bit_bound x.v3 y.v3
  have h₄ := bit_bound x.v4 y.v4
  have h₅ := bit_bound x.v5 y.v5
  have h₆ := bit_bound x.v6 y.v6
  have h₇ := bit_bound x.v7 y.v7
  cases n <;> cases i <;>
    simp only [score, extra, Mask.weight, dataDist, Bool.false_eq_true, if_false, if_true] <;> omega

private theorem dist_orient (r : Nat) (x y : Mask) :
    dataDist (orient r x) (orient r y) = dataDist x y := by
  unfold orient
  split
  · rfl
  · simp only [dataDist, Mask.swap]
    omega

private theorem flip_pays {v : Mask} {r : Nat} {c : Int} {last : Bool}
    (a : Bool) (h : Pays (orient r v) c last) :
    Pays (orient r (if a then v.flip else v)) c last := by
  cases a
  · exact h
  · have e : orient r v.flip = (orient r v).flip := by
      unfold orient
      split <;> rfl
    intro n hn i
    rw [if_pos rfl, e, score_flip]
    have := h n hn i
    omega

variable {L : Nat} {S : Gadget} {bs cs : List Bool}

/-- A change in the two forced flag corrections costs at most the number
of flag mismatches. The remaining budget pays for the data Hamming distance. -/
private theorem paid_distance (S : Gadget)
    (hb : bs.length = S.events.length) (hc : cs.length = S.events.length)
    (a : Bool) (slack : Int) (h : runDist bs cs false a + Gadget.flips cs ≤ Gadget.flips bs + slack) :
    dataDist (S.mask bs) (if a then (S.mask cs).flip else S.mask cs) + S.toll cs ≤
      S.toll bs + slack := by
  have g := output_bound S.events bs cs false a hb hc
  unfold outputDist at g
  rw [initial_mask S cs hc a, initial_flag S cs hc a, initial_flag S cs hc a] at g
  change dataDist (S.mask bs) (if a then (S.mask cs).flip else S.mask cs) +
      bit (S.residual bs false ^^ S.residual cs false) +
      bit (S.residual bs true ^^ S.residual cs true) ≤ runDist bs cs false a at g
  have h₀ := bit_bound (S.residual bs false) (S.residual cs false)
  have h₁ := bit_bound (S.residual bs true) (S.residual cs true)
  unfold Gadget.toll
  omega

/-- Transfer a passing result to another selection. The loss in price
    is bounded by the extra level distance after crediting saved flips. -/
theorem compare {r : Nat} {last : Bool}
    (hb : bs.length = S.events.length) (hc : cs.length = S.events.length)
    (a : Bool) (slack : Int) (h : runDist bs cs false a + Gadget.flips cs ≤ Gadget.flips bs + slack)
    (good : Pays (orient r (S.mask cs)) (S.toll cs) last) :
    Pays (orient r (S.mask bs)) (S.toll bs + slack) last := by
  intro n hn i
  have f := flip_pays a good n hn i
  have g := paid_distance S hb hc a slack h
  have d := score_bound (orient r (S.mask bs))
    (orient r (if a then (S.mask cs).flip else S.mask cs)) n i
  rw [dist_orient] at d
  omega

theorem transfer {r : Nat} {last : Bool}
    (hb : bs.length = S.events.length) (hc : cs.length = S.events.length)
    (a : Bool) (h : runDist bs cs false a + Gadget.flips cs ≤ Gadget.flips bs)
    (good : Pays (orient r (S.mask cs)) (S.toll cs) last) :
    Pays (orient r (S.mask bs)) (S.toll bs) last := by
  simpa using compare hb hc a 0 (by simpa using h) good

/-- Evaluate exactly the fixed set of strings in CompactCases, with
short-circuiting allowed on failure. -/
def compact (L : Nat) (S : Gadget) : Bool := shortlist.all (accept L S)

theorem from_shortlist (h : ∀ cs ∈ shortlist, ∀ r, r < L →
    Pays (orient r (S.mask cs)) (S.toll cs) (boundary L r)) : criterion L (kappa S) := by
  intro r hr v
  obtain ⟨F,hv,hp⟩ := kappa_attained S (orient r v)
  rw [← hp, F.price_toll]
  have ok : Pays (orient r (S.mask F.selection)) (S.toll F.selection) (boundary L r) := by
    by_cases hc : 4 ≤ S.toll F.selection
    · exact accepted (by simp [accept, hc]) hr
    have low : Gadget.flips F.selection ≤ 3 := by
      unfold Gadget.toll at hc
      have h₀ := bit_nonneg (S.residual F.selection false)
      have h₁ := bit_nonneg (S.residual F.selection true)
      omega
    obtain ⟨cs, hm, a, hd⟩ := covers (F.width.trans S.width) low
    exact transfer F.width ((shortlist_width hm).trans S.width.symm) a hd (h cs hm r hr)
  unfold LocalFault.error at hv
  rw [hv] at ok
  have fixed : orient r (orient r v) = v := by
    unfold orient
    split <;> rfl
  rwa [fixed] at ok

theorem compact_sound (h : compact L S = true) : criterion L (kappa S) :=
  from_shortlist (fun cs hm _ hr => accepted (List.all_eq_true.mp h cs hm) hr)

theorem compact_iff_criterion (hl : 1 ≤ L) : compact L S = true ↔ criterion L (kappa S) := by
  refine ⟨compact_sound, fun h => List.all_eq_true.mpr ?_⟩
  intro bs hb
  exact accept_complete hl h bs ((shortlist_width hb).trans S.width.symm)

theorem compact_eq_test (hl : 1 ≤ L) : compact L S = test L S := by
  apply Bool.eq_iff_iff.mpr
  rw [compact_iff_criterion hl, test_iff_criterion hl]

theorem compact_stable (hl : 3 ≤ L) : compact L S = compact 3 S := by
  rw [compact_eq_test (by omega : 1 ≤ L), compact_eq_test (by decide : 1 ≤ 3), test_stable hl]

theorem compact_iff_exact (hl : 1 ≤ L) :
    compact L S = true ↔ localCosts S L (dist L) ∧ preserves L (localCosts S L) := by
  rw [compact_iff_criterion hl, ← test_iff_criterion hl, test_iff_exact hl]

theorem compact_counterexample (h : compact L S = false) :
    ∃ bs ∈ shortlist, bs.length = 12 ∧ S.toll bs ≤ 3 ∧ accept L S bs = false := by
  apply Classical.byContradiction
  intro hn
  have ok : compact L S = true := by
    apply List.all_eq_true.mpr
    intro bs hb
    by_cases high : 4 ≤ S.toll bs
    · simp [accept, high]
    cases he : accept L S bs with
    | true => rfl
    | false => exact (hn ⟨bs, hb, shortlist_width hb, by omega, he⟩).elim
  rw [h] at ok
  contradiction

end TwoFlag.Chain.Examples
