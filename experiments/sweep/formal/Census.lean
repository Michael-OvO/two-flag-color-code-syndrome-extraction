import Screen

/-! Kernel enumeration. Each lemma recomputes its entire slice from
the schedule space. Splitting bounds the size of the reduction cache.
No order masks, accepted schedules or counts are supplied as hypotheses. -/
namespace TwoFlag.Chain.Census

private def count (ss : List Gadget) (L : Nat) : Nat :=
  (ss.map fun S => population (screen L S)).sum

private abbrev block (i n a b c : Nat) :=
  let ss := (placements.drop i).take n
  count ss 1 = a ∧ count ss 2 = b ∧ count ss 3 = c

private theorem join {i n m a b c x y z : Nat}
    (left : block i n a b c) (right : block (i+n) m x y z) :
    block i (n+m) (a+x) (b+y) (c+z) := by
  simp only [block, count, List.take_add, List.drop_drop, List.map_append,
    List.sum_append_nat] at *
  rw [left.1, left.2.1, left.2.2, right.1, right.2.1, right.2.2]
  exact ⟨rfl, rfl, rfl⟩

set_option Elab.async false
set_option maxHeartbeats 30000000
set_option maxRecDepth 60000

private theorem part1 : block 0 120 60480 768 768 := by decide +kernel
private theorem part2 : block 120 120 169920 4096 3328 := by decide +kernel
private theorem part3 : block 240 120 198720 4352 3584 := by decide +kernel
private theorem part4 : block 360 120 161280 3904 3136 := by decide +kernel
private theorem part5 : block 480 120 204480 4544 3776 := by decide +kernel
private theorem part6 : block 600 120 0 0 0 := by decide +kernel
private theorem part7 : block 720 120 0 0 0 := by decide +kernel
private theorem part8 : block 840 114 0 0 0 := by decide +kernel

theorem profiles :
    (good 1).length = 794880 ∧ (good 2).length = 17664 ∧ (good 3).length = 14592 := by
  have raw :=
    join (join (join part1 part2) (join part3 part4))
         (join (join part5 part6) (join part7 part8))
  have h : block 0 954 794880 17664 14592 := raw
  simp only [block, List.drop_zero, List.take_of_length_le (Nat.le_of_eq placements_length),
    count, ← screen_tally] at h
  exact h

/-- Each listed schedule preserves every odd distance, starting at three.
Every admissible schedule with this property occurs exactly once. -/
theorem universal_count :
    ∃ ss : List Gadget, ss.Nodup ∧ ss.length = 14592 ∧
      ∀ S : Gadget, S ∈ ss ↔ Examples.admissible S = true ∧
        ∀ (L : Nat) (o : FourOrder L) (inputs : Bool), validAt S o inputs :=
  ⟨good 3, good_nodup 3, profiles.2.2, mem_good⟩

theorem count_from_nine {L : Nat} (hL : 3 ≤ L) : (good L).length = 14592 := by
  rw [good_stable hL, profiles.2.2]

#print axioms universal_count
end TwoFlag.Chain.Census
