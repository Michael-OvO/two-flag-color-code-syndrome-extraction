/-
  Enumerate the canonical data order with two occurrences of each
  flag. The recursion chooses the next data slot or one of the two
  available flags, never permuting the data slots themselves. Branches
  are ordered lexicographically by the project symbols 1, 2, D.
-/
import PlacementData

namespace TwoFlag.Chain.Census

private def weave : Nat → List Sharp.Slot → Nat → Nat → List (List Target)
  | 0, ds, a, b => if ds = [] ∧ a = 0 ∧ b = 0 then [[]] else []
  | n+1, ds, a, b =>
    (match a with
      | 0 => []
      | r+1 => (weave n ds r b).map (List.cons (.flag false))) ++
    (match b with
      | 0 => []
      | r+1 => (weave n ds a r).map (List.cons (.flag true))) ++
    (match ds with
      | [] => []
      | i :: is => (weave n is a b).map (List.cons (.data i)))

private theorem mem_weave (n : Nat) (ds : List Sharp.Slot) (a b : Nat) (es : List Target) :
    es ∈ weave n ds a b ↔ es.length = n ∧ dataList es = ds ∧
      es.count (.flag false) = a ∧ es.count (.flag true) = b := by
  induction n generalizing ds a b es with
  | zero =>
    rw [weave]
    split
    · rename_i h
      obtain ⟨rfl, rfl, rfl⟩ := h
      cases es <;> simp [dataList]
    · rename_i h
      cases es <;> simp [dataList, eq_comm, h]
  | succ n ih =>
    cases es with
    | nil => cases ds <;> cases a <;> cases b <;> simp [weave]
    | cons e es =>
      cases e with
      | data i =>
        cases ds <;> cases a <;> cases b <;>
          simp [weave, ih, dataList, dataSlot, and_assoc, and_left_comm, and_comm] <;>
          intros <;> exact eq_comm
      | flag f =>
        cases f <;> cases ds <;> cases a <;> cases b <;>
          simp [weave, ih, dataList, dataSlot, and_assoc, and_left_comm, and_comm]

private theorem nodup_prepend {α : Type} (x : α) (xss : List (List α)) :
    (xss.map (List.cons x)).Nodup ↔ xss.Nodup := by
  simp [List.Nodup, List.pairwise_map]

private theorem nodup_weave (n : Nat) (ds : List Sharp.Slot) (a b : Nat) :
    (weave n ds a b).Nodup := by
  induction n generalizing ds a b with
  | zero => rw [weave]; split <;> simp
  | succ n ih =>
    cases ds <;> cases a <;> cases b <;>
      simp [weave, List.nodup_append, nodup_prepend, ih]
    rintro _ _ _ (⟨_, _, rfl⟩ | ⟨_, _, rfl⟩) <;> simp

private theorem count_data (es : List Target) (i : Sharp.Slot) :
    (dataList es).count i = es.count (.data i) := by
  induction es with
  | nil => rfl
  | cons e es ih =>
    cases e with
    | flag f => simpa [dataList, dataSlot] using ih
    | data j =>
      by_cases he : j = i
      · subst j
        simpa [dataList, dataSlot] using ih
      · simpa [dataList, dataSlot, he] using ih

private def rows := weave 12 Sharp.slots 2 2

private theorem layout (es : List Target) (h : es ∈ rows) :
    es.Perm (Sharp.slots.map Target.data ++ [.flag false, .flag false, .flag true, .flag true]) := by
  obtain ⟨_, data, f₀, f₁⟩ := (mem_weave _ _ _ _ _).mp h
  apply List.perm_iff_count.mpr
  intro t
  cases t with
  | flag f =>
    cases f
    · rw [f₀]; decide
    · rw [f₁]; decide
  | data i =>
    rw [← count_data, data]
    cases i <;> decide

private def candidates : List Gadget := rows.pmap Gadget.mk layout

def placements : List Gadget := candidates.filter Examples.admissible

private theorem candidate_rows : candidates.map Gadget.events = rows := by
  rw [candidates, List.map_pmap]
  exact (List.pmap_eq_map (f := id) layout).trans (List.map_id _)

theorem placements_nodup : placements.Nodup := by
  apply List.Pairwise.filter
  apply List.Pairwise.of_map (S := Ne) Gadget.events (fun x y h eq => h (congrArg _ eq))
  rw [candidate_rows]
  exact nodup_weave _ _ _ _

private theorem mem_candidates (S : Gadget) : S ∈ candidates ↔ canonical S := by
  have eq : S ∈ candidates ↔ S.events ∈ rows := by
    rw [candidates, List.mem_pmap]
    constructor
    · rintro ⟨_, h, rfl⟩
      exact h
    · exact fun h => ⟨S.events, h, rfl⟩
  rw [eq, rows, mem_weave, canonical]
  exact ⟨fun h => h.2.1, fun h => ⟨S.width, h, S.flag_count false, S.flag_count true⟩⟩

theorem mem_placements (S : Gadget) :
    S ∈ placements ↔ canonical S ∧ Examples.admissible S = true := by
  rw [placements, List.mem_filter, mem_candidates]

set_option Elab.async false in
set_option maxHeartbeats 4000000 in
set_option maxRecDepth 16384 in
theorem placements_length : placements.length = 954 := by decide +kernel

end TwoFlag.Chain.Census
