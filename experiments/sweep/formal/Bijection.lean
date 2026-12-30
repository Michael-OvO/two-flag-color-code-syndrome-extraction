import Rename

namespace TwoFlag.Chain.Census

private def invert (o : Order) : Order := ⟨o.time, o.label, o.tl, o.lt⟩

private theorem undo (o : Order) (S : Gadget) :
    rename (invert o) (rename o S) = S := by
  have idEvent : renameEvent (invert o) ∘ renameEvent o = id := by
    funext e
    cases e <;> simp [renameEvent, invert, o.tl]
  cases S
  simp [rename, List.map_map, idEvent]

private theorem allSlots (i : Vertex) : i ∈ Sharp.slots := by
  cases i <;> decide

/-- The time-ordered data labels recover the permutation. Undoing that
permutation then recovers the entire canonical schedule, including flags. -/
theorem rename_inj {o r : Order} {S T : Gadget} (hs : canonical S) (ht : canonical T)
    (he : rename o S = rename r T) : S = T ∧ o = r := by
  have hd := congrArg (fun U => dataList U.events) he
  change dataList (rename o S).events = dataList (rename r T).events at hd
  unfold canonical at hs ht
  rw [rename_data, rename_data, hs, ht] at hd
  have hl : o.label = r.label := funext fun i => List.map_inj_left.mp hd i (allSlots i)
  have ht' : o.time = r.time := by
    funext i
    rw [← r.tl (o.time i), ← hl, o.lt]
  have ho : o = r := by
    cases o
    cases r
    rw [Order.mk.injEq]
    exact ⟨hl, ht'⟩
  subst r
  exact ⟨(undo o S).symm.trans ((congrArg (rename (invert o)) he).trans (undo o T)), rfl⟩

private theorem position {xs : List Vertex} {i : Nat} {v : Vertex} (hn : xs.Nodup)
    (h : xs[i]? = some v) : xs.idxOf v = i := by
  induction xs generalizing i with
  | nil => simp at h
  | cons a xs ih =>
    cases i with
    | zero =>
      simp at h
      subst v
      exact List.idxOf_cons_self
    | succ i =>
      rw [List.getElem?_cons_succ] at h
      obtain ⟨ha, hd⟩ := List.nodup_cons.mp hn
      have he : a ≠ v := by
        rintro rfl
        exact ha (List.mem_iff_getElem?.mpr ⟨i, h⟩)
      simp [List.idxOf_cons, beq_eq_false_iff_ne.mpr he, ih hd h]

/-- Read label at a given position and locate a given label in the data list.
The layout ensures that these two lookups are total and inverse. -/
private theorem readOrder (R : Gadget) :
    ∃ o : Order, Sharp.slots.map o.label = dataList R.events := by
  let xs := dataList R.events
  have hp : xs.Perm Sharp.slots := data_perm R
  have hn : xs.Nodup := hp.symm.nodup (by decide)
  have hw : xs.length = 8 := hp.length_eq
  have valid (i : Vertex) : number i < xs.length := hw.symm ▸ number_lt i
  let label := fun i : Vertex => xs[number i]'(valid i)
  let time := fun i : Vertex => vertex (xs.idxOf i)
  have lt (i : Vertex) : label (time i) = i := by
    obtain ⟨j, hj, h⟩ := List.mem_iff_getElem.mp (hp.mem_iff.mpr (allSlots i))
    have hi : xs.idxOf i = j := position hn (List.getElem?_eq_some_iff.mpr ⟨hj, h⟩)
    have hu : j < 8 := hw ▸ hj
    change xs[number (time i)]'(valid (time i)) = i
    have eq : number (time i) = j := by simp only [time, hi, number_vertex hu]
    exact (getElem_congr (rfl : xs = xs) eq (valid (time i))).trans h
  have tl (i : Vertex) : time (label i) = i := by
    have hi : xs.idxOf (label i) = number i :=
      position hn (List.getElem?_eq_getElem (valid i))
    exact (congrArg vertex hi).trans (vertex_number i)
  refine ⟨⟨label, time, lt, tl⟩, ?_⟩
  change Sharp.slots.map label = xs
  apply List.ext_getElem (by rw [List.length_map, hw]; rfl)
  intro i hi hj
  obtain ⟨v, rfl⟩ : ∃ v, number v = i := ⟨vertex i, number_vertex (hw ▸ hj)⟩
  rw [List.getElem_map]
  have eq : Sharp.slots[number v]'(number_lt v) = v := by cases v <;> rfl
  rw [eq]

theorem rename_surj (R : Gadget) :
    ∃ (S : Gadget) (o : Order), canonical S ∧ rename o S = R := by
  obtain ⟨o, h⟩ := readOrder R
  refine ⟨rename (invert o) R, o, ?_, undo (invert o) R⟩
  have inv : (invert o).label ∘ o.label = id := funext o.tl
  rw [canonical, rename_data, ← h, List.map_map, inv, List.map_id]

#print axioms rename_inj
#print axioms rename_surj

end TwoFlag.Chain.Census
