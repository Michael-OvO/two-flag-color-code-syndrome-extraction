import Flags
import Two

/-! Two useful flags on every octagon are necessary, and the set of schedules of the article is complete. -/
set_option autoImplicit false
namespace Spec

/-- **Necessity of two flags**: if one gadget of one octagon has at most one flag, or only one flag with a data
coupling between its couplings, fewer than `d` faults cause a logical error.  The other gadgets are arbitrary. -/
theorem useful_flags {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1) {x : Bool} {a b : Nat} (hl : a+b < L) (i : Nat)
    (h : ∀ j, j < (P.octagon 0 x a b).flags → j ≠ i → (P.octagon 0 x a b).opens j = false) :
    ∃ F, RoundError L c F ∧ cost F < 2*L+3 := by
  apply Classical.byContradiction
  intro no
  have low : ∀ F, RoundError L c F → 2*L+3 ≤ cost F := fun F hF => Nat.le_of_not_lt fun lt => no ⟨F, hF, lt⟩
  exact useless_flags i h _ _ (robust_passes hl (by decide) ((round_iff hc).mp (distance_of (round_upper hc) low) x a b hl))

theorem one_flag {c : List Op} {P : Plan} {L : Nat} (hc : Measures c P L 1) {x : Bool} {a b : Nat} (hl : a+b < L)
    (h : (P.octagon 0 x a b).flags ≤ 1) : ∃ F, RoundError L c F ∧ cost F < 2*L+3 :=
  useful_flags hc (x := x) hl 0 fun j hj ne => absurd hj (by omega)

theorem valid_opens {S : Schedule} {L : Nat} (hL : 1 ≤ L) (h : S.Valid L) (i : Nat) : ∃ j, j < S.flags ∧ j ≠ i ∧ S.opens j = true := by
  apply Classical.byContradiction
  intro no
  refine useless_flags i (fun j hj ne => ?_) _ _ ((valid_passes S L).mp h 0 (by omega))
  exact Bool.eq_false_iff.mpr fun t => no ⟨j, hj, ne, t⟩

theorem opens_exchange (l : List Step) (hl : ∀ i, .f i ∈ l → i < 2) (i : Nat) (hi : i < 2) :
    ((((l.map Step.exchange).dropWhile (· != .f (1-i))).drop 1).takeWhile (· != .f (1-i))).any Step.isData =
      (((l.dropWhile (· != .f i)).drop 1).takeWhile (· != .f i)).any Step.isData := by
  have ne : ∀ s ∈ l, (s.exchange != .f (1-i)) = (s != .f i) := by
    intro s hs
    cases s with
    | d k => rfl
    | f j =>
      have := hl j hs
      rw [Bool.eq_iff_iff, bne_iff_ne, bne_iff_ne]
      simp only [Step.exchange, ne_eq, Step.f.injEq]
      omega
  have drop : ∀ m : List Step, (∀ s ∈ m, (s.exchange != .f (1-i)) = (s != .f i)) →
      (m.map Step.exchange).dropWhile (· != .f (1-i)) = (m.dropWhile (· != .f i)).map Step.exchange := by
    intro m hm
    induction m with
    | nil => rfl
    | cons s m ih =>
      rw [List.map_cons, List.dropWhile_cons, List.dropWhile_cons, hm s (by simp), ih fun s h => hm s (List.mem_cons_of_mem _ h)]
      cases s != .f i <;> simp
  have take : ∀ m : List Step, (∀ s ∈ m, (s.exchange != .f (1-i)) = (s != .f i)) →
      (m.map Step.exchange).takeWhile (· != .f (1-i)) = (m.takeWhile (· != .f i)).map Step.exchange := by
    intro m hm
    induction m with
    | nil => rfl
    | cons s m ih =>
      rw [List.map_cons, List.takeWhile_cons, List.takeWhile_cons, hm s (by simp), ih fun s h => hm s (List.mem_cons_of_mem _ h)]
      cases s != .f i <;> simp
  rw [drop l ne, ← List.map_drop, take _ fun s hs => ne s ((List.dropWhile_suffix _).subset (List.mem_of_mem_drop hs)), List.any_map]
  congr 1
  funext s; cases s <;> rfl

/-- **Completeness**: every valid schedule with two flags is in the set of the article, up to exchanging the names
of the flags. -/
theorem complete {S : Schedule} (h : S.flags = 2) {L : Nat} (hL : 1 ≤ L) (v : S.Valid L) :
    ∃ T : Schedule, T.Listed ∧ (T.steps = S.steps ∨ T.steps = S.steps.map Step.exchange) := by
  have open' (i j : Nat) (ij : (i = 0 ∧ j = 1) ∨ (i = 1 ∧ j = 0)) : S.opens j = true := by
    obtain ⟨k, hk, ne, t⟩ := valid_opens hL v i
    rw [h] at hk
    have : k = j := by omega
    rwa [this] at t
  have o0 := open' 1 0 (by omega)
  have o1 := open' 0 1 (by omega)
  have flags : ∀ i, .f i ∈ S.steps → i < 2 := fun i m => by have := (steps_flag S).mp m; omega
  cases e : S.steps.dropWhile Step.isData with
  | nil =>
    have none : ∀ l : List Step, l.dropWhile Step.isData = [] → .f 0 ∉ l := by
      intro l
      induction l with
      | nil => intro _ h; cases h
      | cons s l ih =>
        cases s with
        | d k => intro h; simpa using ih (by simpa [List.dropWhile_cons, Step.isData] using h)
        | f i => intro h; simp [Step.isData] at h
    exact absurd ((steps_flag S).mpr (by omega)) (none _ e)
  | cons s l =>
    have m : s ∈ S.steps := (List.dropWhile_suffix _).subset (by rw [e]; simp)
    have ns : Step.isData s = false := by
      have := List.head?_dropWhile_not Step.isData S.steps
      rw [e] at this
      simpa using this
    cases s with
    | d k => cases ns
    | f i =>
      have hi := flags i m
      have : i = 0 ∨ i = 1 := by omega
      rcases this with rfl | rfl
      · refine ⟨S, ⟨h, ?_⟩, .inl rfl⟩
        rw [Schedule.first, e, o0, o1]; rfl
      · let T : Schedule := ⟨2, S.steps.map Step.exchange, (S.complete.map _).trans (by rw [h]; decide)⟩
        refine ⟨T, ⟨rfl, ?_⟩, .inr rfl⟩
        have t1 : T.opens 1 = true := (opens_exchange S.steps flags 0 (by decide)).trans o0
        have t0 : T.opens 0 = true := (opens_exchange S.steps flags 1 (by decide)).trans o1
        have first : T.first = true := by
          have : (S.steps.map Step.exchange).dropWhile Step.isData = (S.steps.dropWhile Step.isData).map Step.exchange := by
            induction S.steps with
            | nil => rfl
            | cons s l ih => cases s <;> simp [Step.exchange, Step.isData, ih]
          change ((S.steps.map Step.exchange).dropWhile Step.isData).head? == some (.f 0)
          rw [this, e]; rfl
        rw [first, t0, t1]; rfl

/-- The names of the flags do not matter. -/
theorem valid_rename {S T : Schedule} (hS : S.flags = 2) (hT : T.flags = 2) (e : T.steps = S.steps.map Step.exchange) (L : Nat) :
    T.Valid L ↔ S.Valid L := by
  have one {S T : Schedule} (hS : S.flags = 2) (hT : T.flags = 2) (e : T.steps = S.steps.map Step.exchange) {r : Nat} {last : Bool}
      (h : Passes S r last) : Passes T r last := by
    have undo {s : Step} (hs : s.Ok) : s.exchange.exchange = s := by
      cases s with
      | d k => rfl
      | f i => simp only [Step.Ok] at hs; simp only [Step.exchange, Step.f.injEq]; omega
    have ok : ∀ s ∈ S.steps, s.Ok := fun s hs => steps_ok hS hs
    have back : T.steps.map Step.exchange = S.steps := by
      rw [e, List.map_map]
      exact (List.map_congr_left fun s hs => undo (ok s hs)).trans (List.map_id _)
    let re : Loc → Loc
      | .ancilla st => .ancilla (st.map Step.exchange)
      | .flag i => .flag (1-i)
    have hit {k : Loc} (hk : k.On T) {t : Step} (ht : t.Ok) : (re k).hits t.exchange = k.hits t := by
      cases k with
      | flag i =>
        have hi : i < 2 := by simp only [Loc.On, hT] at hk; exact hk
        cases t with
        | d j => simp [re, Loc.hits, Step.exchange]
        | f j =>
          simp only [Step.Ok] at ht
          simp only [re, Loc.hits, Step.exchange, Step.f.injEq, decide_eq_decide]
          omega
      | ancilla st =>
        have okT : ∀ s ∈ st, s.Ok := fun s hs => steps_ok hT (List.IsSuffix.subset hk hs)
        simp only [re, Loc.hits]
        congr 1
        rw [List.count, List.count, List.countP_map]
        apply List.countP_congr
        intro s hs
        simp only [Function.comp, beq_iff_eq]
        exact ⟨fun e => by rw [← undo (okT s hs), e, undo ht], fun e => by rw [e]⟩
    intro A on quiet
    have eff {t : Step} (ht : t.Ok) : effect (A.map re) t.exchange = effect A t := by
      unfold effect
      rw [List.map_map]
      exact congrArg xors (List.map_congr_left fun k hk => hit (on k hk) ht)
    have onS : ∀ k ∈ A.map re, k.On S := by
      intro k hk
      obtain ⟨m, hm, rfl⟩ := List.mem_map.mp hk
      have := on m hm
      cases m with
      | flag i => simp only [re, Loc.On, hS, hT] at this ⊢; omega
      | ancilla st =>
        obtain ⟨u, hu⟩ := this
        exact ⟨u.map Step.exchange, by rw [← List.map_append, hu, back]⟩
    have := h (A.map re) onS fun i => by
      by_cases hi : i < 2
      · have x := eff (t := .f (1-i)) (by simp only [Step.Ok]; omega)
        rw [quiet] at x
        rw [← x]
        congr 1
        simp only [Step.exchange, Step.f.injEq]; omega
      · apply xors_false
        intro z hz
        obtain ⟨k, hk, rfl⟩ := List.mem_map.mp hz
        have := onS k hk
        cases k with
        | flag j => simp only [Loc.On, hS] at this; simp [Loc.hits]; omega
        | ancilla st =>
          have no : .f i ∉ st := fun m => hi (by have := (steps_flag S).mp (this.subset m); omega)
          simp [Loc.hits, List.count_eq_zero.mpr no, odd]
    have m : errors (A.map re) = errors A := by
      have d (j : Nat) (hj : j < 8) : effect (A.map re) (.d j) = effect A (.d j) := eff (t := .d j) hj
      unfold errors
      rw [d 0 (by decide), d 1 (by decide), d 2 (by decide), d 3 (by decide), d 4 (by decide), d 5 (by decide), d 6 (by decide),
        d 7 (by decide)]
    rwa [m, List.length_map] at this
  have e' : S.steps = T.steps.map Step.exchange := by
    rw [e, List.map_map]
    refine ((List.map_congr_left fun s hs => ?_).trans (List.map_id _)).symm
    have := steps_ok hS hs
    cases s with
    | d k => rfl
    | f i => simp only [Step.Ok] at this; simp only [Function.comp, Step.exchange, id, Step.f.injEq]; omega
  rw [valid_passes, valid_passes]
  exact ⟨fun h r hr => one hT hS e' (h r hr), fun h r hr => one hS hT e (h r hr)⟩

end Spec
