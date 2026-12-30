/-
  Each admissible schedule has one canonical placement and one data
  permutation. The lists below specify a finite set by enumeration.
  The tally theorem computes its filtered size from one packed integer
  per placement without constructing 38,465,280 schedules in the kernel.
-/
import Bijection
import Orders
import Placements
import Population
import Decision

namespace TwoFlag.Chain.Census

def gadgets : List Gadget :=
  placements.flatMap fun S => (List.range 40320).map fun k => rename (unrank k) S

def good (L : Nat) : List Gadget := gadgets.filter (Examples.compact21 L)

theorem gadgets_nodup : gadgets.Nodup := by
  apply List.pairwise_flatMap.mpr
  constructor
  · intro S hS
    have hs := ((mem_placements S).mp hS).1
    apply List.pairwise_map.mpr
    apply List.nodup_range.imp_of_mem
    intro i j hi hj ne he
    exact ne (unrank_inj (List.mem_range.mp hi) (List.mem_range.mp hj)
      (rename_inj hs hs he).2)
  · apply placements_nodup.imp_of_mem
    intro S T hS hT ne X hX Y hY he
    obtain ⟨i, _, rfl⟩ := List.mem_map.mp hX
    obtain ⟨j, _, rfl⟩ := List.mem_map.mp hY
    exact ne (rename_inj ((mem_placements S).mp hS).1 ((mem_placements T).mp hT).1 he).1

theorem mem_gadgets (R : Gadget) : R ∈ gadgets ↔ Examples.admissible R = true := by
  rw [gadgets, List.mem_flatMap]
  constructor
  · rintro ⟨S, hS, hR⟩
    obtain ⟨k, _, rfl⟩ := List.mem_map.mp hR
    rw [admissible_rename]
    exact ((mem_placements S).mp hS).2
  · intro adm
    obtain ⟨S, o, hs, rfl⟩ := rename_surj R
    rw [admissible_rename] at adm
    obtain ⟨k, hk, rfl⟩ := unrank_surj o
    exact ⟨S, (mem_placements S).mpr ⟨hs, adm⟩,
      List.mem_map.mpr ⟨k, List.mem_range.mpr hk, rfl⟩⟩

private theorem sum_constant (ss : List Gadget) (n : Nat) :
    (ss.map (fun _ => n)).sum = ss.length * n := by
  induction ss with
  | nil => simp
  | cons S ss ih =>
    rw [List.map_cons, List.sum_cons, ih, List.length_cons, Nat.succ_mul, Nat.add_comm]

theorem gadgets_length : gadgets.length = 38465280 := by
  rw [gadgets, List.length_flatMap]
  simp only [List.length_map, List.length_range]
  rw [sum_constant, placements_length]

theorem good_nodup (L : Nat) : (good L).Nodup := gadgets_nodup.filter _

theorem mem_good_at (R : Gadget) {L : Nat} (hL : 1 ≤ L) (o : FourOrder L)
    (inputs : Bool) :
    R ∈ good L ↔ Examples.admissible R = true ∧ validAt R o inputs := by
  rw [good, List.mem_filter, mem_gadgets, decide_21 R o inputs hL]

theorem mem_good (R : Gadget) :
    R ∈ good 3 ↔ Examples.admissible R = true ∧
      ∀ (L : Nat) (o : FourOrder L) (inputs : Bool), validAt R o inputs := by
  rw [good, List.mem_filter, mem_gadgets, universal_21 R]

theorem mem_good_size (R : Gadget) {L : Nat} (hL : 1 ≤ L) :
    R ∈ good L ↔ Examples.admissible R = true ∧
      ∀ (o : FourOrder L) (inputs : Bool), validAt R o inputs := by
  constructor
  · intro h
    exact ⟨((mem_good_at R hL (listed L) false).mp h).1,
      fun o inputs => ((mem_good_at R hL o inputs).mp h).2⟩
  · rintro ⟨adm, ok⟩
    exact (mem_good_at R hL (listed L) false).mpr ⟨adm, ok _ _⟩

theorem good_stable {L : Nat} (hL : 3 ≤ L) : good L = good 3 :=
  List.filter_congr (fun _ _ => Examples.compact21_stable hL)

theorem tally_eq (L : Nat) (f : Gadget → Nat)
    (hf : ∀ (S : Gadget) (k : Nat), k < 40320 →
      (f S).testBit k = Examples.compact21 L (rename (unrank k) S)) :
    (good L).length = (placements.map fun S => population (f S)).sum := by
  have row (S : Gadget) :
      (((List.range 40320).map fun k => rename (unrank k) S).filter
        (Examples.compact21 L)).length = population (f S) := by
    rw [List.filter_map, List.length_map, population_eq]
    apply congrArg List.length
    apply List.filter_congr
    intro k hk
    exact (hf S k (List.mem_range.mp hk)).symm
  rw [good, gadgets, List.filter_flatMap, List.length_flatMap]
  exact congrArg List.sum (congrArg (fun g => placements.map g) (funext row))

end TwoFlag.Chain.Census
