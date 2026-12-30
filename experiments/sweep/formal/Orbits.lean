/-
  Quotient admissible schedules by time reversal with canonical flag labels.
  The orientation is determined by whether slot zero occurs among the first
  four of the eight data events. Reversal exchanges the two halves.
-/
import Enumeration
import ReverseTest
import CanonicalReverse

namespace TwoFlag.Chain.Census

def firstHalf (S : Gadget) : Bool := decide ((dataList S.events).idxOf .v0 < 4)

def representatives (L : Nat) : List Gadget := (good L).filter firstHalf

private theorem zero_index (S : Gadget) :
    (dataList S.events).idxOf .v0 + (dataList S.events).reverse.idxOf .v0 = 7 := by
  have perm := data_perm S
  have len : (dataList S.events).length = 8 := perm.length_eq
  have nd : (dataList S.events).Nodup := perm.nodup_iff.mpr (by decide)
  have mem : Sharp.Slot.v0 ∈ dataList S.events := perm.mem_iff.mpr (by decide)
  obtain ⟨xs, ys, h⟩ := List.append_of_mem mem
  rw [h, List.length_append, List.length_cons] at len
  rw [h, List.nodup_append] at nd
  have hx : Sharp.Slot.v0 ∉ xs :=
    fun hh => nd.2.2 _ hh _ (List.mem_cons_self ..) rfl
  have hy := (List.nodup_cons.mp nd.2.1).1
  rw [h, List.reverse_append, List.reverse_cons, List.append_assoc]
  simp [List.idxOf_append, hx, hy]
  omega

theorem firstHalf_rev (S : Gadget) : firstHalf (rev S) = !firstHalf S := by
  have pos := zero_index S
  unfold firstHalf rev
  rw [data_backward]
  apply Bool.eq_iff_iff.mpr
  simp
  omega

theorem rev_free (S : Gadget) : rev S ≠ S := backward_ne _ S

private theorem good_admissible {L : Nat} {S : Gadget} (hs : S ∈ good L) :
    Examples.admissible S = true :=
  (mem_gadgets S).mp (List.mem_filter.mp hs).1

theorem rev_good {L : Nat} {S : Gadget} (hs : S ∈ good L) : rev S ∈ good L := by
  refine List.mem_filter.mpr ⟨(mem_gadgets _).mpr (rev_admissible (good_admissible hs)), ?_⟩
  rw [rev, backward_test]
  exact (List.mem_filter.mp hs).2

theorem rev_involutive {L : Nat} {S : Gadget} (hs : S ∈ good L) : rev (rev S) = S :=
  rev_rev (good_admissible hs)

theorem rev_injective {L : Nat} {S T : Gadget} (hs : S ∈ good L) (ht : T ∈ good L)
    (eq : rev S = rev T) : S = T := by
  have he := congrArg rev eq
  rwa [rev_involutive hs, rev_involutive ht] at he

/-- Reversal induces a permutation of the whole accepted list. -/
theorem rev_perm (L : Nat) : ((good L).map rev).Perm (good L) := by
  have hd := good_nodup L
  have hmap : ((good L).map rev).Nodup := by
    apply List.pairwise_map.mpr
    exact hd.imp_of_mem (fun hs ht ne eq => ne (rev_injective hs ht eq))
  have same (S : Gadget) : S ∈ (good L).map rev ↔ S ∈ good L := by
    constructor
    · intro h
      obtain ⟨T, ht, rfl⟩ := List.mem_map.mp h
      exact rev_good ht
    · intro h
      exact List.mem_map.mpr ⟨rev S, rev_good h, rev_involutive h⟩
  letI : DecidableEq Gadget := fun S T =>
    if he : S.events = T.events then isTrue (by cases S; cases T; simp only [Gadget.mk.injEq]; exact he)
    else isFalse (fun eq => he (congrArg Gadget.events eq))
  apply List.perm_iff_count.mpr
  intro S
  rw [hmap.count, hd.count]
  simp only [same]

theorem representatives_nodup (L : Nat) : (representatives L).Nodup :=
  (good_nodup L).filter _

theorem representatives_stable {L : Nat} (hL : 3 ≤ L) :
    representatives L = representatives 3 := by
  unfold representatives
  rw [good_stable hL]

theorem mem_representatives (S : Gadget) :
    S ∈ representatives 3 ↔ (dataList S.events).idxOf .v0 < 4 ∧
      Examples.admissible S = true ∧
      ∀ (L : Nat) (o : FourOrder L) (inputs : Bool), validAt S o inputs := by
  rw [representatives, List.mem_filter, mem_good, firstHalf, decide_eq_true_eq]
  exact and_comm

theorem representative_pair {L : Nat} {S : Gadget} (hs : S ∈ good L) :
    (S ∈ representatives L ∧ rev S ∉ representatives L) ∨
    (rev S ∈ representatives L ∧ S ∉ representatives L) := by
  have ht := rev_good hs
  cases h : firstHalf S <;> simp [representatives, hs, ht, firstHalf_rev, h]

theorem unique_representative {L : Nat} {S : Gadget} (hs : S ∈ good L) :
    ∃ T ∈ representatives L, (T = S ∨ T = rev S) ∧
      ∀ U ∈ representatives L, (U = S ∨ U = rev S) → U = T := by
  rcases representative_pair hs with ⟨yes, no⟩ | ⟨yes, no⟩
  · refine ⟨S, yes, .inl rfl, ?_⟩
    rintro _ h (rfl | rfl)
    · rfl
    · exact (no h).elim
  · refine ⟨rev S, yes, .inr rfl, ?_⟩
    rintro _ h (rfl | rfl)
    · exact (no h).elim
    · rfl

/-- Both orientations of each representative recover the full good list
without repetitions, up to order. -/
theorem representatives_partition (L : Nat) :
    (representatives L ++ (representatives L).map rev).Perm (good L) := by
  have rel := (rev_perm L).filter (fun S => !firstHalf S)
  rw [List.filter_map] at rel
  have flip : ((fun S => !firstHalf S) ∘ rev) = firstHalf := by
    funext S
    simp [firstHalf_rev]
  rw [flip] at rel
  exact (rel.append_left _).trans (List.filter_append_perm firstHalf _)

theorem orbit_mem (L : Nat) (S : Gadget) :
    S ∈ good L ↔ ∃ T ∈ representatives L, S = T ∨ S = rev T := by
  rw [← (representatives_partition L).mem_iff, List.mem_append, List.mem_map]
  constructor
  · rintro (h | ⟨T, ht, eq⟩)
    · exact ⟨S, h, .inl rfl⟩
    · exact ⟨T, ht, .inr eq.symm⟩
  · rintro ⟨T, ht, rfl | eq⟩
    · exact .inl ht
    · exact .inr ⟨T, ht, eq.symm⟩

theorem representatives_length (L : Nat) :
    2 * (representatives L).length = (good L).length := by
  have h := (representatives_partition L).length_eq
  rwa [List.length_append, List.length_map, ← Nat.two_mul] at h

end TwoFlag.Chain.Census
