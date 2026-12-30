import Certified
import Census

/-! How many schedules have circuit distance `d` at every odd distance. -/
namespace Spec
open TwoFlag.Chain (Gadget)

def Step.isData : Step → Bool
  | .d _ => true
  | .f _ => false

/-- The placements of the article: flag 1 (`false`) is met first, and between its two couplings each flag
sees at least one data coupling. -/
def Schedule.allowed (S : Schedule) : Bool :=
  let inside (f : Bool) := ((S.steps.dropWhile (· != .f f)).drop 1).takeWhile (· != .f f)
  (S.steps.dropWhile Step.isData).head? == some (.f false) &&
    (inside false).any Step.isData && (inside true).any Step.isData

theorem conv_flag (s : Step) (f : Bool) : (s.conv != TwoFlag.Chain.Target.flag f) = (s != .f f) := by
  cases s with
  | d k => rfl
  | f x => cases x <;> cases f <;> rfl

def dataT : T → Bool
  | .data _ => true
  | .flag _ => false

theorem conv_data (s : Step) : dataT s.conv = s.isData := by cases s <;> rfl

theorem drop_conv (p : T → Bool) (q : Step → Bool) (h : ∀ s : Step, p s.conv = q s) (l : List Step) :
    (l.map Step.conv).dropWhile p = (l.dropWhile q).map Step.conv := by
  induction l with
  | nil => rfl
  | cons s l ih => rw [List.map_cons, List.dropWhile_cons, List.dropWhile_cons, h, ih]; cases q s <;> simp

theorem take_conv (p : T → Bool) (q : Step → Bool) (h : ∀ s : Step, p s.conv = q s) (l : List Step) :
    (l.map Step.conv).takeWhile p = (l.takeWhile q).map Step.conv := by
  induction l with
  | nil => rfl
  | cons s l ih => rw [List.map_cons, List.takeWhile_cons, List.takeWhile_cons, h, ih]; cases q s <;> simp

theorem any_conv (l : List Step) :
    (l.map Step.conv).any dataT = l.any Step.isData := by
  induction l with
  | nil => rfl
  | cons s l ih => rw [List.map_cons, List.any_cons, List.any_cons, conv_data, ih]

theorem allowed_iff (S : Schedule) : TwoFlag.Chain.Examples.admissible S.gadget = S.allowed := by
  have first : (((S.steps.map Step.conv).dropWhile dataT).head? ==
      some (TwoFlag.Chain.Target.flag false)) = ((S.steps.dropWhile Step.isData).head? == some (.f false)) := by
    rw [drop_conv _ _ conv_data]
    cases S.steps.dropWhile Step.isData with
    | nil => rfl
    | cons s l =>
      cases s with
      | d k => rfl
      | f x => cases x <;> rfl
  have open' : TwoFlag.Chain.Examples.admissible S.gadget =
      ((((S.steps.map Step.conv).dropWhile dataT).head? == some (TwoFlag.Chain.Target.flag false)) &&
        ((((S.steps.map Step.conv).dropWhile (· != .flag false)).drop 1).takeWhile (· != .flag false)).any dataT &&
        ((((S.steps.map Step.conv).dropWhile (· != .flag true)).drop 1).takeWhile (· != .flag true)).any dataT) := rfl
  rw [open', first]
  unfold Schedule.allowed
  dsimp only
  have inside (f : Bool) :
      ((((S.steps.map Step.conv).dropWhile (· != .flag f)).drop 1).takeWhile (· != .flag f)).any dataT =
        (((S.steps.dropWhile (· != .f f)).drop 1).takeWhile (· != .f f)).any Step.isData := by
    rw [drop_conv (· != .flag f) (· != .f f) (fun s => conv_flag s f), ← List.map_drop,
      take_conv (· != .flag f) (· != .f f) (fun s => conv_flag s f), any_conv]
  rw [inside false, inside true]

def back : T → Step
  | .data .v0 => .d 0 | .data .v1 => .d 1 | .data .v2 => .d 2 | .data .v3 => .d 3
  | .data .v4 => .d 4 | .data .v5 => .d 5 | .data .v6 => .d 6 | .data .v7 => .d 7
  | .flag f => .f f

theorem conv_back (t : T) : (back t).conv = t := by
  cases t with
  | data i => cases i <;> rfl
  | flag f => rfl

def ofGadget (G : Gadget) : Schedule := ⟨G.events.map back, (G.layout.map back).trans (by decide)⟩

theorem gadget_ofGadget (G : Gadget) : (ofGadget G).gadget = G := by
  have : (G.events.map back).map Step.conv = G.events := by
    rw [List.map_map]
    exact (List.map_congr_left fun t _ => conv_back t).trans (List.map_id _)
  cases G
  simp only [ofGadget, Schedule.gadget, TwoFlag.Chain.Gadget.mk.injEq]
  exact this

theorem ofGadget_gadget (S : Schedule) : ofGadget S.gadget = S := by
  have : (S.steps.map Step.conv).map back = S.steps := by
    rw [List.map_map]
    refine (List.map_congr_left fun s hs => ?_).trans (List.map_id _)
    have := S.complete.mem_iff.mp hs
    simp only [List.mem_cons, List.not_mem_nil, or_false] at this
    rcases this with h|h|h|h|h|h|h|h|h|h|h|h <;> subst h <;> rfl
  cases S
  simp only [ofGadget, Schedule.gadget, Schedule.mk.injEq]
  exact this

/-- There are 38,465,280 allowed schedules. -/
theorem total : ∃ l : List Schedule, l.Nodup ∧ l.length = 38465280 ∧ ∀ S, S ∈ l ↔ S.allowed = true := by
  refine ⟨TwoFlag.Chain.Census.gadgets.map ofGadget, ?_, ?_, fun S => ?_⟩
  · refine TwoFlag.Chain.Census.gadgets_nodup.map _ fun a b ne e => ne ?_
    rw [← gadget_ofGadget a, e, gadget_ofGadget]
  · rw [List.length_map]; exact TwoFlag.Chain.Census.gadgets_length
  · rw [← allowed_iff, ← TwoFlag.Chain.Census.mem_gadgets]
    constructor
    · intro h
      obtain ⟨G, hG, rfl⟩ := List.mem_map.mp h
      rwa [gadget_ofGadget]
    · exact fun h => List.mem_map.mpr ⟨_, h, ofGadget_gadget S⟩

/-- **The count.**  Exactly 14,592 of the allowed schedules have circuit distance `d` on the code of every odd
distance `d ≥ 3`, whatever the orders of the weight-4 checks. -/
theorem count :
    ∃ l : List Schedule, l.Nodup ∧ l.length = 14592 ∧ ∀ S, S ∈ l ↔ S.allowed = true ∧
      ∀ order : Nat → List Qubit → List Qubit, (∀ L c, (order L c).Perm c) → ∀ L, Distance S (order L) L (2*L+3) := by
  refine ⟨(TwoFlag.Chain.Census.good 3).map ofGadget, ?_, ?_, fun S => ?_⟩
  · refine (TwoFlag.Chain.Census.good_nodup 3).map _ fun a b ne e => ne ?_
    rw [← gadget_ofGadget a, e, gadget_ofGadget]
  · rw [List.length_map]; exact TwoFlag.Chain.Census.profiles.2.2
  · have mem : S ∈ (TwoFlag.Chain.Census.good 3).map ofGadget ↔ S.gadget ∈ TwoFlag.Chain.Census.good 3 := by
      constructor
      · intro h
        obtain ⟨G, hG, rfl⟩ := List.mem_map.mp h
        rwa [gadget_ofGadget]
      · exact fun h => List.mem_map.mpr ⟨_, h, ofGadget_gadget S⟩
    have crit : TwoFlag.Chain.Examples.compact21 3 S.gadget = true ↔
        TwoFlag.Chain.criterion 3 (TwoFlag.Chain.kappa S.gadget) :=
      TwoFlag.Chain.Examples.compact21_iff_criterion (by decide)
    have nine (o : List Qubit → List Qubit) (ho : ∀ c, (o c).Perm c) :
        Distance S o 3 9 ↔ TwoFlag.Chain.criterion 3 (TwoFlag.Chain.kappa S.gadget) :=
      (decide_iff S ho 3 (by decide)).trans (TwoFlag.Chain.check_iff 3 _)
    rw [mem, TwoFlag.Chain.Census.good, List.mem_filter, TwoFlag.Chain.Census.mem_gadgets, allowed_iff, crit]
    refine and_congr_right fun _ => ⟨fun h order ho => (every_distance S order ho).mpr ((nine _ (ho 3)).mpr h),
      fun h => (nine id fun c => List.Perm.refl c).mp (h (fun _ => id) (fun _ c => List.Perm.refl c) 3)⟩

#print axioms total
#print axioms count
end Spec
