import CensusCore
import PlacementData

/-! Reversal permutes the schedule space without fixed points. The two
    flags may additionally be exchanged to restore their opening order. -/
namespace TwoFlag.Chain.Census

def swapFlag (b : Bool) : Target → Target
  | .data i => .data i
  | .flag f => .flag (f ^^ b)

def backward (b : Bool) (S : Gadget) : Gadget where
  events := S.events.reverse.map (swapFlag b)
  layout := by
    apply (((List.reverse_perm S.events).trans S.layout).map (swapFlag b)).trans
    cases b <;> decide

theorem data_backward (b : Bool) (S : Gadget) :
    dataList (backward b S).events = (dataList S.events).reverse := by
  have h : dataSlot ∘ swapFlag b = dataSlot := by
    funext t
    cases t <;> rfl
  change (S.events.reverse.map (swapFlag b)).filterMap dataSlot = _
  rw [List.filterMap_map, h, List.filterMap_reverse]
  rfl

theorem backward_twice (b : Bool) (S : Gadget) : backward b (backward b S) = S := by
  have h : swapFlag b ∘ swapFlag b = id := by
    funext t
    cases t with
    | data => rfl
    | flag f => cases f <;> cases b <;> rfl
  suffices ∀ T U : Gadget, T.events = U.events → T = U by
    apply this
    change ((S.events.reverse.map (swapFlag b)).reverse.map (swapFlag b)) = S.events
    rw [List.map_reverse (l := S.events), List.reverse_reverse, List.map_map, h, List.map_id]
  rintro ⟨xs,_⟩ ⟨ys,_⟩ e
  cases e
  rfl

private theorem reverse_distinct {xs : List Vertex} (hn : xs.Nodup) (hl : 2 ≤ xs.length) :
    xs.reverse ≠ xs := by
  rcases xs with _ | ⟨a, _ | ⟨c,cs⟩⟩ <;> try simp at hl
  intro he
  rw [List.reverse_cons] at he
  cases ht : (c :: cs).reverse with
  | nil => simp at ht
  | cons d ds =>
    rw [ht, List.cons_append] at he
    apply (List.nodup_cons.mp hn).1
    rw [← (List.cons.inj he).2]
    simp

theorem backward_ne (b : Bool) (S : Gadget) : backward b S ≠ S := by
  have hp := data_perm S
  have hn := hp.symm.nodup (by decide)
  have hl : 2 ≤ (dataList S.events).length := by rw [hp.length_eq]; decide
  intro h
  have he := data_backward b S
  rw [h] at he
  exact reverse_distinct hn hl he.symm

end TwoFlag.Chain.Census
