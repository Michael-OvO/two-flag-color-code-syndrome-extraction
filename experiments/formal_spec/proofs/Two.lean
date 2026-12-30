import Valid
import Census

/-! Two flags: the condition of `Valid.lean` is the test of `../../sweep/formal`, so the counts there are counts of schedules. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask Pays orient boundary Target LocalFault kappa criterion)
abbrev Pair := TwoFlag.Chain.Gadget

def Step.target : Step → Target
  | .d k => .data (slot k)
  | .f i => .flag (i == 1)

/-- a step of a schedule with two flags -/
def Step.Ok : Step → Prop
  | .d k => k < 8
  | .f i => i < 2

theorem target_inj {s t : Step} (hs : s.Ok) (ht : t.Ok) (h : s.target = t.target) : s = t := by
  cases s with
  | d j =>
    cases t with
    | d k =>
      simp only [Step.target, Target.data.injEq] at h
      rw [← number_slot hs, ← number_slot ht, h]
    | f i => cases h
  | f i =>
    cases t with
    | d k => cases h
    | f j =>
      simp only [Step.target, Target.flag.injEq] at h
      simp only [Step.Ok] at hs ht
      have : i = 0 ∨ i = 1 := by omega
      have : j = 0 ∨ j = 1 := by omega
      rcases ‹i = 0 ∨ i = 1› with rfl | rfl <;> rcases ‹j = 0 ∨ j = 1› with rfl | rfl <;> first | rfl | cases h

theorem steps_ok {S : Schedule} (h : S.flags = 2) {t : Step} (m : t ∈ S.steps) : t.Ok := by
  cases t with
  | d k => exact steps_corner S m
  | f i => have := (steps_flag S).mp m; rw [h] at this; exact this

/-- a schedule with two flags in the form of the other files -/
def Schedule.pair (S : Schedule) (h : S.flags = 2) : Pair :=
  ⟨S.steps.map Step.target, (S.complete.map _).trans (by rw [h]; decide)⟩

theorem suffix_target {l : List Step} (hl : ∀ s ∈ l, s.Ok) {t : Step} (ht : t.Ok) :
    TwoFlag.Chain.Gadget.suffix (l.map Step.target) t.target = odd (l.count t) := by
  induction l with
  | nil => rfl
  | cons s l ih =>
    rw [List.map_cons, TwoFlag.Chain.Gadget.suffix, ih fun s h => hl s (List.mem_cons_of_mem _ h), List.count_cons, odd_add]
    by_cases e : s = t
    · subst e; simp [odd]
    · have : ¬ s.target = t.target := fun h => e (target_inj (hl s (by simp)) ht h)
      simp [e, this, odd]

/-- the ends of the gadget, longest first -/
def ends : List Step → List Loc
  | [] => []
  | s :: l => .ancilla (s :: l) :: ends l

theorem ends_length (l : List Step) : (ends l).length = l.length := by
  induction l with
  | nil => rfl
  | cons s l ih => simp [ends, ih]

theorem ends_mem {l st : List Step} (h : st <:+ l) : st = [] ∨ Loc.ancilla st ∈ ends l := by
  induction l with
  | nil => left; simpa using h
  | cons s l ih =>
    rcases List.suffix_cons_iff.mp h with rfl | h
    · right; simp [ends]
    · rcases ih h with h | h
      · exact .inl h
      · right; simp [ends, h]

theorem ends_on {S : Schedule} {l : List Step} (h : l <:+ S.steps) : ∀ k ∈ ends l, k.On S := by
  induction l with
  | nil => intro k hk; cases hk
  | cons s l ih =>
    intro k hk
    rcases List.mem_cons.mp hk with rfl | hk
    · exact h
    · exact ih ((List.suffix_cons s l).trans h) k hk

theorem columns_ends {l : List Step} (hl : ∀ s ∈ l, s.Ok) {t : Step} (ht : t.Ok) : ∀ bs : List Bool,
    TwoFlag.Chain.Gadget.columns (l.map Step.target) bs t.target = xors (List.zipWith (fun b u => b && u.hits t) bs (ends l)) := by
  induction l with
  | nil => intro bs; cases bs <;> rfl
  | cons s l ih =>
    intro bs
    cases bs with
    | nil => rfl
    | cons b bs =>
      rw [ends, List.zipWith_cons_cons, xors_cons, ← ih (fun s h => hl s (List.mem_cons_of_mem _ h)), Loc.hits,
        ← suffix_target hl ht]
      rfl

theorem flips_count (bs : List Bool) : TwoFlag.Chain.Gadget.flips bs = (bs.count true : Int) := by
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    unfold TwoFlag.Chain.Gadget.flips at ih ⊢
    rw [List.map_cons, List.sum_cons, ih]
    cases b <;> simp [TwoFlag.Chain.bit] <;> omega

def pick (bs : List Bool) (U : List Loc) : List Loc := ((bs.zip U).filter (·.1)).map (·.2)

theorem pick_effect (bs : List Bool) (U : List Loc) (t : Step) :
    effect (pick bs U) t = xors (List.zipWith (fun b u => b && u.hits t) bs U) := by
  induction bs generalizing U with
  | nil => rfl
  | cons b bs ih =>
    cases U with
    | nil => rfl
    | cons u U =>
      have := ih U
      unfold effect pick at this ⊢
      rw [List.map_map] at this
      cases b <;> simp [this]

theorem pick_length : ∀ (bs : List Bool) (U : List Loc), bs.length = U.length → (pick bs U).length = bs.count true := by
  intro bs
  induction bs with
  | nil => intro U _; rfl
  | cons b bs ih =>
    intro U h
    cases U with
    | nil => cases h
    | cons u U =>
      have := ih U (by simpa using h)
      unfold pick at this ⊢
      cases b <;> simpa using this

theorem mask_of {S : Schedule} (h : S.flags = 2) (F : LocalFault (S.pair h)) (B : List Loc)
    (e : ∀ j, j < 8 → effect B (.d j) = xors (List.zipWith (fun b u => b && u.hits (.d j)) F.selection (ends S.steps))) :
    errors B = F.error := by
  have m (j : Nat) (hj : j < 8) : effect B (.d j) = F.error.atSlot (slot j) := by
    rw [e j hj, F.data_columns]
    exact (columns_ends (fun s hs => steps_ok h hs) (t := .d j) hj _).symm
  unfold errors
  rw [m 0 (by decide), m 1 (by decide), m 2 (by decide), m 3 (by decide), m 4 (by decide), m 5 (by decide), m 6 (by decide),
    m 7 (by decide)]
  rfl

theorem passes_two (S : Schedule) (h : S.flags = 2) (r : Nat) (last : Bool) :
    Passes S r last ↔ ∀ v, Pays (orient r v) (kappa (S.pair h) v) last := by
  have ok : ∀ s ∈ S.steps, s.Ok := fun s hs => steps_ok h hs
  have flag (F : LocalFault (S.pair h)) (i : Nat) (hi : i < 2) :
      xors (List.zipWith (fun b u => b && u.hits (.f i)) F.selection (ends S.steps)) = F.correction (i == 1) := by
    rw [F.flag_columns]
    exact (columns_ends ok (t := .f i) hi _).symm
  constructor
  · intro H v
    obtain ⟨F, hv, hp⟩ := TwoFlag.Chain.kappa_attained (S.pair h) v
    have width : F.selection.length = (ends S.steps).length := by
      rw [ends_length, F.width]; exact List.length_map _
    let A := pick F.selection (ends S.steps) ++ pick [F.correction false, F.correction true] [.flag 0, .flag 1]
    have eff (t : Step) : effect A t = (xors (List.zipWith (fun b u => b && u.hits t) F.selection (ends S.steps)) ^^
        ((F.correction false && decide (t = .f 0)) ^^ (F.correction true && decide (t = .f 1)))) := by
      have : effect A t = (effect (pick F.selection (ends S.steps)) t ^^
          effect (pick [F.correction false, F.correction true] [.flag 0, .flag 1]) t) := by
        simp [effect, A]
      rw [this, pick_effect, pick_effect]
      simp [Loc.hits]
    have on : ∀ k ∈ A, k.On S := by
      intro k hk
      rcases List.mem_append.mp hk with hk | hk
      · obtain ⟨x, hx, rfl⟩ := List.mem_map.mp hk
        exact ends_on (List.suffix_refl _) _ (List.of_mem_zip (List.mem_filter.mp hx).1).2
      · obtain ⟨x, hx, rfl⟩ := List.mem_map.mp hk
        have := (List.of_mem_zip (List.mem_filter.mp hx).1).2
        simp only [List.mem_cons, List.not_mem_nil, or_false] at this
        rcases this with e | e <;> rw [e] <;> simp [Loc.On, h]
    have quiet : ∀ i, effect A (.f i) = false := by
      intro i
      by_cases hi : i < 2
      · rw [eff, flag F i hi]
        have : i = 0 ∨ i = 1 := by omega
        rcases this with rfl | rfl <;> simp
      · apply xors_false
        intro b hb
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hb
        have := on k hk
        cases k with
        | flag j => simp only [Loc.On, h] at this; simp [Loc.hits]; omega
        | ancilla st =>
          have no : .f i ∉ st := fun m => hi (by have := (steps_flag S).mp (this.subset m); omega)
          simp [Loc.hits, List.count_eq_zero.mpr no, odd]
    have m : errors A = v := by
      rw [← hv]
      exact mask_of h F A fun j _ => by rw [eff]; simp
    have len : (A.length : Int) = kappa (S.pair h) v := by
      rw [← hp, LocalFault.price, flips_count, List.length_append, pick_length _ _ width, pick_length _ _ rfl]
      cases F.correction false <;> cases F.correction true <;> simp [TwoFlag.Chain.bit] <;> omega
    have := H A on quiet
    rwa [m, len] at this
  · intro H A on quiet
    obtain ⟨bs, b1, b2, b3⟩ := to_bits (ends S.steps ++ [.ancilla [], .flag 0, .flag 1]) A (by
      intro k hk
      have := on k hk
      cases k with
      | flag i =>
        simp only [Loc.On, h] at this
        have : i = 0 ∨ i = 1 := by omega
        rcases this with rfl | rfl <;> simp
      | ancilla st =>
        rcases ends_mem this with e | e
        · subst e; simp
        · exact List.mem_append.mpr (.inl e))
    obtain ⟨cs, ds, rfl, len⟩ : ∃ cs ds, bs = cs ++ ds ∧ cs.length = (ends S.steps).length :=
      ⟨bs.take (ends S.steps).length, bs.drop (ends S.steps).length, (List.take_append_drop _ _).symm, by simp at b1 ⊢; omega⟩
    have dl : ds.length = 3 := by simp at b1; omega
    match ds, dl with
    | [z, x, y], _ =>
    have eff (t : Step) : effect A t = (xors (List.zipWith (fun b u => b && u.hits t) cs (ends S.steps)) ^^
        ((x && decide (t = .f 0)) ^^ (y && decide (t = .f 1)))) := by
      unfold effect
      rw [b3, List.zipWith_append len, xors_append]
      simp [Loc.hits, odd]
    have width : cs.length = (S.pair h).events.length := by rw [len, ends_length]; exact (List.length_map _).symm
    let F : LocalFault (S.pair h) := ⟨cs, width, fun b => if b then y else x, by
      intro b
      rw [TwoFlag.Chain.Gadget.residual, TwoFlag.Chain.Gadget.scan_suffix _ _ width]
      have q (i : Nat) (hi : i < 2) := (columns_ends ok (t := .f i) hi cs).symm
      cases b with
      | false =>
        have := quiet 0
        rw [eff, q 0 (by decide)] at this
        simpa using this
      | true =>
        have := quiet 1
        rw [eff, q 1 (by decide)] at this
        simpa using this⟩
    have m : errors A = F.error := mask_of h F A fun j _ => by rw [eff]; simp [F]
    have low := TwoFlag.Chain.kappa_lower F
    have price : F.price ≤ A.length := by
      rw [LocalFault.price, flips_count]
      simp only [List.count_append] at b2
      change (cs.count true : Int) + TwoFlag.Chain.bit x + TwoFlag.Chain.bit y ≤ _
      cases x <;> cases y <;> cases z <;> simp [TwoFlag.Chain.bit] at b2 ⊢ <;> omega
    intro n hn i
    have := H F.error n hn i
    rw [m]
    omega

/-- The schedules with two flags: `Valid` is the criterion of `../../sweep/formal`. -/
theorem valid_two (S : Schedule) (h : S.flags = 2) {L : Nat} (hL : 1 ≤ L) :
    S.Valid L ↔ TwoFlag.Chain.Examples.compact21 L (S.pair h) = true := by
  rw [TwoFlag.Chain.Examples.compact21_iff_criterion hL, valid_passes]
  refine forall_congr' fun r => imp_congr_right fun _ => ?_
  rw [passes_two S h]
  constructor
  · intro H v
    have := H (orient r v)
    rwa [TwoFlag.Chain.orient_twice] at this
  · intro H v
    have := H (orient r v)
    rwa [TwoFlag.Chain.orient_twice] at this

end Spec
