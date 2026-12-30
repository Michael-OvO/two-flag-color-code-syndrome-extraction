import Two

/-! The number of valid schedules. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Target)

def back : Target → Step
  | .data i => .d (number i)
  | .flag f => .f (if f then 1 else 0)

theorem target_back (t : Target) : (back t).target = t := by
  cases t with
  | data i => cases i <;> rfl
  | flag f => cases f <;> rfl

theorem back_target {s : Step} (h : s.Ok) : back s.target = s := by
  cases s with
  | d k => simp only [Step.target, back, number_slot h]
  | f i =>
    simp only [Step.Ok] at h
    have : i = 0 ∨ i = 1 := by omega
    rcases this with rfl | rfl <;> rfl

def ofPair (G : Pair) : Schedule := ⟨2, G.events.map back, (G.layout.map back).trans (by decide)⟩

theorem pair_ofPair (G : Pair) : (ofPair G).pair rfl = G := by
  have : (G.events.map back).map Step.target = G.events := by
    rw [List.map_map]
    exact (List.map_congr_left fun t _ => target_back t).trans (List.map_id _)
  cases G
  simp only [ofPair, Schedule.pair, TwoFlag.Chain.Gadget.mk.injEq]
  exact this

theorem ofPair_pair (S : Schedule) (h : S.flags = 2) : ofPair (S.pair h) = S := by
  have : (S.steps.map Step.target).map back = S.steps := by
    rw [List.map_map]
    exact (List.map_congr_left fun s hs => back_target (steps_ok h hs)).trans (List.map_id _)
  obtain ⟨n, l, p⟩ := S
  simp only at h
  subst h
  simp only [ofPair, Schedule.pair, Schedule.mk.injEq, true_and]
  exact this

def isDataT : Target → Bool
  | .data _ => true
  | .flag _ => false

theorem drop_target (p : Target → Bool) (q : Step → Bool) {l : List Step} (h : ∀ s ∈ l, p s.target = q s) :
    (l.map Step.target).dropWhile p = (l.dropWhile q).map Step.target := by
  induction l with
  | nil => rfl
  | cons s l ih =>
    rw [List.map_cons, List.dropWhile_cons, List.dropWhile_cons, h s (by simp), ih fun s h' => h s (List.mem_cons_of_mem _ h')]
    cases q s <;> simp

theorem take_target (p : Target → Bool) (q : Step → Bool) {l : List Step} (h : ∀ s ∈ l, p s.target = q s) :
    (l.map Step.target).takeWhile p = (l.takeWhile q).map Step.target := by
  induction l with
  | nil => rfl
  | cons s l ih =>
    rw [List.map_cons, List.takeWhile_cons, List.takeWhile_cons, h s (by simp), ih fun s h' => h s (List.mem_cons_of_mem _ h')]
    cases q s <;> simp

theorem any_target (l : List Step) : (l.map Step.target).any isDataT = l.any Step.isData := by
  rw [List.any_map]
  congr 1
  funext s; cases s <;> rfl

theorem listed_pair (S : Schedule) (h : S.flags = 2) :
    TwoFlag.Chain.Examples.admissible (S.pair h) = (S.first && S.opens 0 && S.opens 1) := by
  have open' : TwoFlag.Chain.Examples.admissible (S.pair h) =
      ((((S.steps.map Step.target).dropWhile isDataT).head? == some (Target.flag false)) &&
        ((((S.steps.map Step.target).dropWhile (· != .flag false)).drop 1).takeWhile (· != .flag false)).any isDataT &&
        ((((S.steps.map Step.target).dropWhile (· != .flag true)).drop 1).takeWhile (· != .flag true)).any isDataT) := rfl
  have first : (((S.steps.map Step.target).dropWhile isDataT).head? == some (Target.flag false)) = S.first := by
    rw [drop_target isDataT Step.isData fun s _ => by cases s <;> rfl, Schedule.first]
    have ok : ∀ s ∈ S.steps.dropWhile Step.isData, s.Ok := fun s hs => steps_ok h ((List.dropWhile_suffix _).subset hs)
    cases e : S.steps.dropWhile Step.isData with
    | nil => rfl
    | cons s l =>
      have o := ok s (by rw [e]; simp)
      cases s with
      | d k => rfl
      | f i =>
        simp only [Step.Ok] at o
        have : i = 0 ∨ i = 1 := by omega
        rcases this with rfl | rfl <;> rfl
  have flag (i : Nat) (hi : i < 2) : ∀ s ∈ S.steps, (s.target != Target.flag (i == 1)) = (s != .f i) := by
    intro s hs
    have : (s.target = Target.flag (i == 1)) ↔ s = .f i :=
      ⟨fun e => target_inj (steps_ok h hs) (t := .f i) hi e, fun e => by rw [e]; rfl⟩
    rw [Bool.eq_iff_iff, bne_iff_ne, bne_iff_ne]
    exact not_congr this
  have inside (i : Nat) (hi : i < 2) :
      ((((S.steps.map Step.target).dropWhile (· != .flag (i == 1))).drop 1).takeWhile (· != .flag (i == 1))).any isDataT =
        S.opens i := by
    rw [drop_target _ _ (flag i hi), ← List.map_drop,
      take_target _ _ fun s hs => flag i hi s ((List.dropWhile_suffix _).subset (List.mem_of_mem_drop hs)), any_target]
    rfl
  rw [open', first]
  have h0 := inside 0 (by decide)
  have h1 := inside 1 (by decide)
  rw [← h0, ← h1]; rfl

/-- the list of the other files, as schedules -/
theorem lists (l : List Pair) (nd : l.Nodup) : (l.map ofPair).Nodup ∧ (l.map ofPair).length = l.length ∧
    ∀ S : Schedule, S ∈ l.map ofPair ↔ ∃ h : S.flags = 2, S.pair h ∈ l := by
  have back (a b : Pair) (e : ofPair a = ofPair b) : a = b := by
    have : ∀ S (h : S.flags = 2), S = ofPair b → S.pair h = b := by
      intro S h e; subst e; exact pair_ofPair b
    exact (pair_ofPair a).symm.trans (this _ rfl e)
  refine ⟨nd.map _ fun a b ne e => ne (back a b e), List.length_map _, fun S => ⟨fun hS => ?_, fun ⟨h, hS⟩ => ?_⟩⟩
  · obtain ⟨G, hG, rfl⟩ := List.mem_map.mp hS
    exact ⟨rfl, by rwa [pair_ofPair]⟩
  · exact List.mem_map.mpr ⟨_, hS, ofPair_pair S h⟩

/-- There are 38,465,280 schedules in the set of the article. -/
theorem total_count : ∃ l : List Schedule, l.Nodup ∧ l.length = 38465280 ∧ ∀ S, S ∈ l ↔ S.Listed := by
  obtain ⟨h1, h2, h3⟩ := lists _ TwoFlag.Chain.Census.gadgets_nodup
  refine ⟨_, h1, h2.trans TwoFlag.Chain.Census.gadgets_length, fun S => (h3 S).trans ?_⟩
  constructor
  · rintro ⟨h, m⟩
    rw [TwoFlag.Chain.Census.mem_gadgets, listed_pair] at m
    exact ⟨h, m⟩
  · rintro ⟨h, m⟩
    exact ⟨h, by rw [TwoFlag.Chain.Census.mem_gadgets, listed_pair]; exact m⟩

theorem count_at {L : Nat} (hL : 1 ≤ L) : ∃ l : List Schedule, l.Nodup ∧ l.length = (TwoFlag.Chain.Census.good L).length ∧
    ∀ S, S ∈ l ↔ S.Listed ∧ S.Valid L := by
  obtain ⟨h1, h2, h3⟩ := lists _ (TwoFlag.Chain.Census.good_nodup L)
  refine ⟨_, h1, h2, fun S => (h3 S).trans ?_⟩
  constructor
  · rintro ⟨h, m⟩
    obtain ⟨a, b⟩ := List.mem_filter.mp m
    rw [TwoFlag.Chain.Census.mem_gadgets, listed_pair] at a
    exact ⟨⟨h, a⟩, (valid_two S h hL).mpr b⟩
  · rintro ⟨⟨h, a⟩, v⟩
    refine ⟨h, List.mem_filter.mpr ⟨?_, (valid_two S h hL).mp v⟩⟩
    rw [TwoFlag.Chain.Census.mem_gadgets, listed_pair]; exact a

/-- **The counts at `d = 5`, `7` and `9`.** -/
theorem count_five : ∃ l : List Schedule, l.Nodup ∧ l.length = 794880 ∧ ∀ S, S ∈ l ↔ S.Listed ∧ S.Valid 1 := by
  obtain ⟨l, a, b, c⟩ := count_at (L := 1) (by decide)
  exact ⟨l, a, b.trans TwoFlag.Chain.Census.profiles.1, c⟩

theorem count_seven : ∃ l : List Schedule, l.Nodup ∧ l.length = 17664 ∧ ∀ S, S ∈ l ↔ S.Listed ∧ S.Valid 2 := by
  obtain ⟨l, a, b, c⟩ := count_at (L := 2) (by decide)
  exact ⟨l, a, b.trans TwoFlag.Chain.Census.profiles.2.1, c⟩

theorem count_nine : ∃ l : List Schedule, l.Nodup ∧ l.length = 14592 ∧ ∀ S, S ∈ l ↔ S.Listed ∧ S.Valid 3 := by
  obtain ⟨l, a, b, c⟩ := count_at (L := 3) (by decide)
  exact ⟨l, a, b.trans TwoFlag.Chain.Census.profiles.2.2, c⟩

/-- **All distances**: the same 14,592 schedules are the valid ones at every `L ≥ 3`, and they are valid at every `L`. -/
theorem count_all : ∃ l : List Schedule, l.Nodup ∧ l.length = 14592 ∧
    ∀ S, (S ∈ l ↔ S.Listed ∧ ∀ L, S.Valid L) ∧ ∀ L, 3 ≤ L → (S ∈ l ↔ S.Listed ∧ S.Valid L) := by
  obtain ⟨l, a, b, c⟩ := count_nine
  refine ⟨l, a, b, fun S => ⟨by rw [every_distance]; exact c S, fun L hL => by rw [same_from_nine S hL]; exact c S⟩⟩

/-! ### Two examples -/

/-- The schedule of Eq. (1) preserves every distance. -/
theorem article_valid (L : Nat) : article.Valid L := by
  refine (every_distance article).mpr ?_ L
  rw [valid_two article rfl (by decide)]
  decide +kernel

/-- A schedule that preserves `d = 7` but no distance from 9 on. -/
def seven : Schedule := ⟨2, [.f 0,.d 6,.d 7,.f 1,.d 3,.d 4,.d 1,.f 0,.d 5,.d 0,.d 2,.f 1], by decide⟩

theorem seven_valid : seven.Valid 2 ∧ ∀ L, 3 ≤ L → ¬ seven.Valid L := by
  refine ⟨?_, fun L hL => ?_⟩
  · rw [valid_two seven rfl (by decide)]; decide +kernel
  · rw [same_from_nine seven hL, valid_two seven rfl (by decide)]; decide +kernel

end Spec
