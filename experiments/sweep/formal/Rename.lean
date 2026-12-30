import CensusCore
import PlacementData

/-! A data permutation changes the data labels, preserving the flag windows
    and the price of every location selection. -/
namespace TwoFlag.Chain.Census

private def preimage (o : Order) : Target → Target
  | .data i => .data (o.time i)
  | .flag b => .flag b

private theorem rename_eq (o : Order) (e t : Target) :
    renameEvent o e = t ↔ e = preimage o t := by
  constructor
  · intro h
    rw [← h]
    cases e <;> simp [renameEvent, preimage, o.tl]
  · rintro rfl
    cases t <;> simp [renameEvent, preimage, o.lt]

private theorem rename_count (o : Order) (es : List Target) (t : Target) :
    (es.map (renameEvent o)).count t = es.count (preimage o t) := by
  induction es with
  | nil => rfl
  | cons e es ih =>
    simp only [List.map_cons, List.count_cons, beq_iff_eq, rename_eq, ih]

/-- Relabel all data events and leave both flag labels unchanged. -/
def rename (o : Order) (S : Gadget) : Gadget where
  events := S.events.map (renameEvent o)
  layout := by
    apply List.perm_iff_count.mpr
    intro t
    rw [rename_count]
    cases t with
    | data i => rw [preimage, S.data_count]; cases i <;> decide
    | flag b => rw [preimage, S.flag_count]; cases b <;> decide

theorem rename_data (o : Order) (S : Gadget) :
    dataList (rename o S).events = (dataList S.events).map o.label := by
  unfold dataList
  change (S.events.map (renameEvent o)).filterMap dataSlot = _
  rw [List.filterMap_map, List.map_filterMap]
  have he : dataSlot ∘ renameEvent o = fun x => Option.map o.label (dataSlot x) := by
    funext t
    cases t <;> rfl
  rw [he]

private def dataMark : Target → Bool
  | .data _ => true
  | .flag _ => false

private def window (es : List Target) (f : Bool) : Bool :=
  let afterFirst := (es.dropWhile (· != .flag f)).drop 1
  (afterFirst.takeWhile (· != .flag f)).any dataMark

theorem admissible_rename (o : Order) (S : Gadget) :
    Examples.admissible (rename o S) = Examples.admissible S := by
  have dm : dataMark ∘ renameEvent o = dataMark := by
    funext e
    cases e <;> rfl
  have fm (f : Bool) : (fun e => e != Target.flag f) ∘ renameEvent o =
      fun e => e != Target.flag f := by
    funext e
    cases e <;> rfl
  have same (f : Bool) : window (S.events.map (renameEvent o)) f = window S.events f := by
    simp only [window, List.dropWhile_map, fm, ← List.map_drop, List.takeWhile_map,
      List.any_map, dm]
  have first (x : Option Target) :
      (Option.map (renameEvent o) x == some (.flag false)) = (x == some (.flag false)) := by
    cases x with
    | none => rfl
    | some e => cases e <;> rfl
  change (((S.events.map (renameEvent o)).dropWhile dataMark).head? == some (.flag false) &&
      window (S.events.map (renameEvent o)) false && window (S.events.map (renameEvent o)) true) =
    ((S.events.dropWhile dataMark).head? == some (.flag false) &&
      window S.events false && window S.events true)
  rw [same, same, List.dropWhile_map, dm, List.head?_map, first]

private theorem scan_rename (o : Order) (es : List Target) (bs : List Bool)
    (a : Bool) (t : Target) :
    Gadget.scan (es.map (renameEvent o)) bs a t = Gadget.scan es bs a (preimage o t) := by
  induction es generalizing bs a with
  | nil => rfl
  | cons e es ih =>
    cases bs with
    | nil => rfl
    | cons b bs => simp only [List.map_cons, Gadget.scan, rename_eq, ih]

theorem rename_mask (o : Order) (S : Gadget) (bs : List Bool) :
    (rename o S).mask bs = relabel o (S.mask bs) := by
  have hit (i : Vertex) : ((rename o S).mask bs).atSlot i =
      (relabel o (S.mask bs)).atSlot i := by
    rw [Gadget.mask_slot, relabel, make_at, Gadget.mask_slot]
    exact scan_rename o _ _ _ (.data i)
  suffices ∀ u v : Mask, (∀ i, u.atSlot i = v.atSlot i) → u = v from this _ _ hit
  rintro ⟨_,_,_,_,_,_,_,_⟩ ⟨_,_,_,_,_,_,_,_⟩ h
  rw [Mask.mk.injEq]
  exact ⟨h .v0, h .v1, h .v2, h .v3, h .v4, h .v5, h .v6, h .v7⟩

theorem rename_toll (o : Order) (S : Gadget) (bs : List Bool) :
    (rename o S).toll bs = S.toll bs := by
  have same (f : Bool) : (rename o S).residual bs f = S.residual bs f :=
    scan_rename o S.events bs false (.flag f)
  rw [Gadget.toll, Gadget.toll, same, same]

end TwoFlag.Chain.Census
