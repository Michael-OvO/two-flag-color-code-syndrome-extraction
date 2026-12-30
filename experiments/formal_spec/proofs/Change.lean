import Cheap
import Closure
import Counts
import NoGo

/-! Different schedules in different rounds. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary)

/-! ### The fault patterns of one gadget -/

theorem columns_hot (es : List TwoFlag.Chain.Target) (t : TwoFlag.Chain.Target) : ∀ j m, j < es.length →
    TwoFlag.Chain.Gadget.columns es (List.replicate j false ++ true :: List.replicate m false) t =
      TwoFlag.Chain.Gadget.suffix (es.drop j) t := by
  have none : ∀ (es : List TwoFlag.Chain.Target) m, TwoFlag.Chain.Gadget.columns es (List.replicate m false) t = false := by
    intro es
    induction es with
    | nil => intro m; cases m <;> rfl
    | cons e es ih =>
      intro m
      cases m with
      | zero => rfl
      | succ m => rw [List.replicate_succ, TwoFlag.Chain.Gadget.columns, ih]; rfl
  induction es with
  | nil => intro j m h; cases h
  | cons e es ih =>
    intro j m h
    cases j with
    | zero =>
      rw [List.replicate_zero, List.nil_append, TwoFlag.Chain.Gadget.columns, none, Bool.true_and, Bool.xor_false]; rfl
    | succ j =>
      rw [List.replicate_succ, List.cons_append, TwoFlag.Chain.Gadget.columns, ih j m (by simpa using h), Bool.false_and, Bool.false_xor]; rfl

theorem single_fault {S : Schedule} (h : S.flags = 2) (v : S.Valid 2) {st : List Step} (hs : st <:+ S.steps)
    (quiet : ∀ i, odd (st.count (.f i)) = false) : split (errors [.ancilla st]) = false := by
  -- it is enough to consider the schedules of the article
  have listed : ∀ S : Schedule, S.Listed → S.Valid 2 → ∀ st, st <:+ S.steps → (∀ i, odd (st.count (.f i)) = false) →
      split (errors [.ancilla st]) = false := by
    intro S hS v st hs quiet
    obtain ⟨h, adm⟩ := hS
    by_cases em : st = []
    · subst em; decide
    have ok : ∀ s ∈ S.steps, s.Ok := fun s hs => steps_ok h hs
    let G := S.pair h
    have hG : G ∈ TwoFlag.Chain.Census.gadgets := (TwoFlag.Chain.Census.mem_gadgets G).mpr (by rw [listed_pair]; exact adm)
    obtain ⟨P, hP, hk⟩ := List.mem_flatMap.mp hG
    obtain ⟨k, hk, e⟩ := List.mem_map.mp hk
    have hk := List.mem_range.mp hk
    have good : TwoFlag.Chain.Examples.compact21 2 G = true := (valid_two S h (by decide)).mp v
    have twelve : S.steps.length = 12 := by rw [S.complete.length_eq, h]; rfl
    obtain ⟨u, hu⟩ := hs
    have len : u.length + st.length = 12 := by rw [← List.length_append, hu, twelve]
    have pos : 0 < st.length := List.length_pos_iff.mpr em
    let j := u.length
    have hj : j < 12 := by omega
    have width : (hot j).length = G.events.length := by
      rw [G.width]; simp only [hot, List.length_append, List.length_replicate, List.length_cons]; omega
    have drop : G.events.drop j = st.map Step.target := by
      change (S.steps.map Step.target).drop j = _
      rw [← hu, List.map_append, List.drop_append_of_le_length (by simp [j])]
      simp [j]
    have okst : ∀ s ∈ st, s.Ok := fun s hs => ok s (by rw [← hu]; exact List.mem_append.mpr (.inr hs))
    have scan {t : Step} (ht : t.Ok) : TwoFlag.Chain.Gadget.scan G.events (hot j) false t.target = odd (st.count t) := by
      rw [TwoFlag.Chain.Gadget.scan_suffix _ _ width, hot, columns_hot _ _ _ _ (by rw [G.width]; exact hj), drop, suffix_target okst ht]
    have mask : G.mask (hot j) = errors [.ancilla st] := by
      have eff (i : Nat) (hi : i < 8) : TwoFlag.Chain.Gadget.scan G.events (hot j) false (.data (slot i)) = effect [.ancilla st] (.d i) := by
        have := scan (t := .d i) hi
        simpa [effect, Loc.hits] using this
      unfold errors
      rw [← eff 0 (by decide), ← eff 1 (by decide), ← eff 2 (by decide), ← eff 3 (by decide), ← eff 4 (by decide), ← eff 5 (by decide),
        ← eff 6 (by decide), ← eff 7 (by decide)]
      rfl
    have flips : TwoFlag.Chain.Gadget.flips (hot j) = 1 := by
      rw [flips_count, hot]; simp [List.count_append, List.count_replicate]
    have toll : G.toll (hot j) = 1 := by
      have r (i : Nat) (hi : i < 2) : G.residual (hot j) (i == 1) = false := (scan (t := .f i) hi).trans (quiet i)
      have r0 := r 0 (by decide)
      have r1 := r 1 (by decide)
      simp only [Nat.reduceBEq] at r0 r1
      rw [TwoFlag.Chain.Gadget.toll, flips, show G.residual (hot j) false = false from r0, show G.residual (hot j) true = false from r1]
      rfl
    have c := List.all_eq_true.mp (List.all_eq_true.mp clean_all P hP) j (List.mem_range.mpr hj)
    rw [← TwoFlag.Chain.Census.rename_toll (TwoFlag.Chain.Census.unrank k), e, toll] at c
    simp only [bne_self_eq_false, Bool.false_or, beq_iff_eq] at c
    have b := congrArg (Nat.testBit · k) c
    simp only [Nat.testBit_and, Nat.zero_testBit, splitWord_bit hk] at b
    rw [TwoFlag.Chain.Census.screen_bit 2 P k hk, e, good, Bool.true_and, ← TwoFlag.Chain.Census.rename_mask, e, mask] at b
    exact b
  obtain ⟨T, hT, e | e⟩ := complete h (by decide) v
  · have : T = S := by
      obtain ⟨n, l, p⟩ := T
      obtain ⟨n', l', p'⟩ := S
      have := hT.1
      simp only at h e this
      subst h this e; rfl
    exact listed S (this ▸ hT) v st hs quiet
  · have v' : T.Valid 2 := (valid_rename h hT.1 e 2).mpr v
    have okst : ∀ s ∈ st, s.Ok := fun s m => steps_ok h (hs.subset m)
    have cnt {t t' : Step} (h : ∀ s : Step, s.Ok → (s.exchange = t ↔ s = t')) : (st.map Step.exchange).count t = st.count t' := by
      rw [List.count, List.count, List.countP_map]
      apply List.countP_congr
      intro s hs
      simp only [Function.comp, beq_iff_eq]
      exact h s (okst s hs)
    have c := listed T hT v' (st.map Step.exchange) (by obtain ⟨u, hu⟩ := hs; exact ⟨u.map Step.exchange, by rw [e, ← hu, List.map_append]⟩)
      (fun i => by
        by_cases hi : i < 2
        · rw [cnt (t' := .f (1-i))]
          · exact quiet _
          · intro s hs
            cases s with
            | d k => simp [Step.exchange]
            | f j => simp only [Step.Ok] at hs; simp only [Step.exchange, Step.f.injEq]; omega
        · have : (st.map Step.exchange).count (.f i) = 0 := List.count_eq_zero.mpr fun m => by
            obtain ⟨s, hs, e⟩ := List.mem_map.mp m
            cases s with
            | d k => cases e
            | f j => simp only [Step.exchange, Step.f.injEq] at e; omega
          rw [this]; rfl)
    have d (k : Nat) : (st.map Step.exchange).count (.d k) = st.count (.d k) := cnt fun s _ => by cases s <;> simp [Step.exchange]
    have : errors [.ancilla (st.map Step.exchange)] = errors [.ancilla st] := by
      simp only [errors, effect, List.map_cons, List.map_nil, Loc.hits, d]
    rwa [this] at c

/-! ### Adding rounds -/

theorem fine_large (last : Bool) {n : Nat} (hn : 4 ≤ n) (v : Mask) : fine last n v = true := by
  have p (v : Mask) (l : Bool) : pays v n l = true := (pays_iff v n l).mpr fun m _ i => by
    have := score_small v m i; omega
  simp only [fine, p, Bool.true_and, Bool.or_eq_true, decide_eq_true_eq]
  omega

theorem fine_plus {last : Bool} {n m : Nat} {u v : Mask} (hu : fine last n u = true) (hv : fine last m v = true) :
    fine last (n+m) (plus u v) = true := by
  have small {n m : Nat} {u v : Mask} (hu : fine last n u = true) (hv : fine last m v = true)
      (mem : (n, m) ∈ [(0,0),(0,1),(0,2),(0,3),(1,1),(1,2)]) : fine last (n+m) (plus u v) = true :=
    List.all_eq_true.mp (List.all_eq_true.mp (closed_small last _ mem) u (List.mem_filter.mpr ⟨mem_all u, hu⟩)) v
      (List.mem_filter.mpr ⟨mem_all v, hv⟩)
  by_cases large : 4 ≤ n+m
  · exact fine_large last large _
  · by_cases le : n ≤ m
    · exact small hu hv (by simp only [List.mem_cons, Prod.mk.injEq, List.not_mem_nil, or_false]; omega)
    · rw [plus_comm, Nat.add_comm]
      exact small hv hu (by simp only [List.mem_cons, Prod.mk.injEq, List.not_mem_nil, or_false]; omega)

theorem fine_sum {last : Bool} (l : List (Nat × Mask)) (h : ∀ x ∈ l, fine last x.1 x.2 = true) :
    fine last (l.map (·.1)).sum (l.foldr (fun x v => plus x.2 v) TwoFlag.Chain.zeroMask) = true := by
  induction l with
  | nil => cases last <;> decide
  | cons x l ih =>
    rw [List.map_cons, List.sum_cons, List.foldr_cons]
    exact fine_plus (h x (by simp)) (ih fun y hy => h y (List.mem_cons_of_mem _ hy))

/-- the last octagon of the condition at distance `2L+3` -/
theorem valid_fine {S : Schedule} (h : S.flags = 2) {L : Nat} (hL : 2 ≤ L) (v : S.Valid L) {A : List Loc} (on : ∀ k ∈ A, k.On S)
    (quiet : ∀ i, effect A (.f i) = false) : fine (decide (L = 2)) A.length (errors A) = true := by
  have p := (valid_passes S L).mp v
  have p0 := p 0 (by omega) A on quiet
  have p1 := p 1 (by omega) A on quiet
  rw [show boundary L 0 = false by simp [boundary]; omega] at p0
  rw [show boundary L 1 = decide (L = 2) by simp only [boundary]; exact decide_eq_decide.mpr (by omega)] at p1
  have q0 : pays (errors A) A.length false = true := (pays_iff _ _ _).mpr p0
  have q1 : pays (errors A).swap A.length (decide (L = 2)) = true := (pays_iff _ _ _).mpr p1
  rw [fine, q0, q1, Bool.true_and, Bool.true_and, Bool.or_eq_true, decide_eq_true_eq, Bool.not_eq_true']
  by_cases two : 2 ≤ A.length
  · exact .inl two
  · right
    have v2 : S.Valid 2 := by
      by_cases e : L = 2
      · exact e ▸ v
      · exact valid_nested S ((same_from_nine S (by omega)).mp v)
    match A, two with
    | [], _ => decide
    | [.flag i], _ =>
      have := quiet i
      simp [effect, Loc.hits] at this
    | [.ancilla st], _ =>
      refine single_fault h v2 (on (.ancilla st) (by simp)) fun i => ?_
      have := quiet i
      simpa [effect, Loc.hits] using this
    | _ :: _ :: _, t => simp at t

theorem fine_pays {L r : Nat} (hr : r < L) {n : Nat} {v : Mask} (h : fine (decide (L = 2)) n v = true) :
    Pays (orient r v) n (boundary L r) := by
  rw [fine, Bool.and_eq_true, Bool.and_eq_true] at h
  have h0 := (pays_iff _ _ _).mp h.1.1
  have h1 := (pays_iff _ _ _).mp h.1.2
  unfold orient
  split
  · exact fun m _ i => h0 m (by intro e; cases e) i
  · refine fun m hm i => h1 m (fun e => hm ?_) i
    simp only [boundary, decide_eq_true_eq] at e ⊢
    omega

/-- **Changing schedules** (from `d = 7` on): the rounds together leave no error too cheaply. -/
theorem changing_robust {P : Plan} {L R : Nat} {s : Bool} {a b : Nat} (hL : 2 ≤ L) (hl : a+b < L)
    (h : ∀ r, r < R → (P.octagon r s a b).flags = 2 ∧ (P.octagon r s a b).Valid L) : Robust P L R s a b := by
  intro A own quiet
  let g (r : Nat) : Gadget := ⟨r, s, .octagon a b⟩
  let part (r : Nat) : List Column := A.filter fun k => decide (k.gadget = some (g r))
  have inside : ∀ k ∈ A, ∀ x, k.gadget = some x → x ∈ (List.range R).map g := by
    intro k hk x e
    obtain ⟨v, o⟩ := own k hk
    have : ∀ y : Gadget, y.On L R → y.isX = s → (match y.face with | .octagon a b => some (a, b) | _ => none) = some (a, b) →
        y ∈ (List.range R).map g := by
      intro y on t f
      split at f
      · rename_i fe
        cases f
        obtain ⟨r, x, F⟩ := y
        simp only at t fe; subst t fe
        exact List.mem_map.mpr ⟨r, List.mem_range.mpr on.1, rfl⟩
      · cases f
    cases k with
    | data q => cases o
    | flag y i => cases e; exact this x v.1 v.2.1 o
    | ancilla y ps => cases e; exact this x v.1 v.2.1 o
  have nd : ((List.range R).map g).Nodup := List.nodup_range.map _ fun i j ne e => ne (by cases e; rfl)
  have has : ∀ k ∈ A, k.gadget.isNone = false := by
    intro k hk
    have o := (own k hk).2
    cases k with
    | data q => cases o
    | flag y i => rfl
    | ancilla y ps => rfl
  have empty : A.filter (fun k => k.gadget.isNone) = [] := List.filter_eq_nil_iff.mpr fun k hk => by simp [has k hk]
  -- one round
  have one (r : Nat) (hr : r < R) : fine (decide (L = 2)) (part r).length (maskOf (part r) a b) = true := by
    obtain ⟨h2, hv⟩ := h r hr
    have quiet' : Silent (part r) := silent_part _ quiet fun k _ k' _ p p' y i e => Bool.eq_false_iff.mpr fun e' => by
      have p := of_decide_eq_true p
      have p' := of_decide_eq_false p'
      rw [hits_gadget e] at p; rw [hits_gadget e'] at p'
      exact p' p
    obtain ⟨B, len, on, q, m⟩ := locs_of (S := P.octagon r s a b) (fun k hk => own k (List.mem_filter.mp hk).1) quiet' fun k hk y e => by
      have := of_decide_eq_true (List.mem_filter.mp hk).2
      rw [this] at e; cases e; rfl
    rw [← m, ← len]
    exact valid_fine h2 hL hv on q
  -- all rounds
  have sum := fine_sum ((List.range R).map fun r => ((part r).length, maskOf (part r) a b)) (by
    intro x hx
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp hx
    exact one r (List.mem_range.mp hr))
  have len : (((List.range R).map fun r => ((part r).length, maskOf (part r) a b)).map (·.1)).sum ≤ A.length := by
    have := partition_length Column.gadget ((List.range R).map g) nd A
    rw [empty, List.map_map] at this
    rw [List.map_map]
    exact Nat.le_trans (Nat.le_add_left _ _) this
  have mask : ((List.range R).map fun r => ((part r).length, maskOf (part r) a b)).foldr (fun x v => plus x.2 v) TwoFlag.Chain.zeroMask =
      maskOf A a b := by
    have bits (q : Qubit) : total A q = xors ((List.range R).map fun r => total (part r) q) := by
      have := partition_bits Column.gadget ((List.range R).map g) nd (·.hits (.data q)) A inside
      rw [empty, List.map_nil, xors_nil, Bool.false_xor, List.map_map] at this
      exact this
    unfold maskOf
    simp only [bits]
    generalize List.range R = rs
    induction rs with
    | nil => rfl
    | cons r rs ih =>
      rw [List.map_cons, List.foldr_cons, ih]
      simp only [List.map_cons, xors_cons, plus]
  rw [mask] at sum
  have p := fine_pays hl sum
  intro n hn i
  have := p n hn i
  omega

/-- Reversing a schedule preserves the distances. -/
theorem valid_reverse {S : Schedule} {L : Nat} (h : S.Valid L) : S.reverse.Valid L :=
  (valid_passes _ L).mpr fun r hr => passes_reverse ((valid_passes _ L).mp h r hr)

/-- **Changing schedules**: from `d = 7` on, every gadget in every round may use a valid schedule of its own. -/
theorem changing_schedules {c : List Op} {P : Plan} {L R : Nat} (hL : 2 ≤ L) (h : Measures c P L R) (hR : 0 < R)
    (prep : Prepares L c) (x : Bool)
    (valid : ∀ r a b, r < R → a+b < L → (P.octagon r x a b).flags = 2 ∧ (P.octagon r x a b).Valid L) :
    Distance (MemoryError L R x c) (2*L+3) :=
  memory_robust h hR prep x fun a b hl => changing_robust hL hl fun r hr => valid r a b hr hl

end Spec
