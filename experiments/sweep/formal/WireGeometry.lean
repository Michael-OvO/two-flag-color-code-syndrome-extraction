import Circuit

/-! Convert validated row geometry to distinct legal circuit pieces
and identify their active data supports. -/
namespace TwoFlag.Chain.Clifford

theorem wide_primary {S : Gadget} (b : Bool) (t : Wide S) :
    (t.piece b).primary = t.sites b := by
  unfold Wide.sites eightPoints
  rw [← List.filterMap_eq_map, List.filterMap_filter]
  rfl

private theorem four_primary (ps : Points) (m : Mask) (h : ps.length = 4) :
    (Sharp.slots.filterMap fun i => if m.atSlot i then ps[slot4 i]? else none) =
      fourPoints ps m := by
  match ps with
  | [a,b,c,d] =>
    rcases m with ⟨i,j,k,l,_,_,_,_⟩
    cases i <;> cases j <;> cases k <;> cases l <;>
      simp [Sharp.slots,Mask.atSlot,slot4] <;> rfl
  | [] | [_] | [_,_] | [_,_,_] | _::_::_::_::_::_ => simp at h

theorem small_primary (o : Layout) (b : Bool) (t : Small) (h : (o t.face).length = 4) :
    (t.piece o b).primary = t.sites o b := four_primary _ _ h

variable {S : Gadget} {L : Nat} {o : Layout}

private theorem wide_legal (b : Bool) (t : Wide S) : (t.piece b).legal := by
  constructor
  · intro i j p hi hj
    exact Sharp.slot_inj t.a t.b i j (Option.some.inj (hi.trans hj.symm))
  · intro i _
    exact Option.some_ne_none _

private theorem four_inj {i j : Sharp.Slot} (hi : slot4 i < 4) (he : slot4 i = slot4 j) :
    i = j := by
  cases i <;> cases j <;> simp [slot4] at *

private theorem small_legal (b : Bool) (t : Small) (hd : (o t.face).Nodup)
    (hn : (o t.face).length = 4) : (t.piece o b).legal := by
  constructor
  · intro i j p hi hj
    change (o t.face)[slot4 i]? = some p at hi
    change (o t.face)[slot4 j]? = some p at hj
    obtain ⟨hi,ei⟩ := List.getElem?_eq_some_iff.mp hi
    obtain ⟨hj,ej⟩ := List.getElem?_eq_some_iff.mp hj
    apply four_inj (by omega)
    have h := List.pairwise_iff_getElem.mp hd
    rcases Nat.lt_trichotomy (slot4 i) (slot4 j) with he|he|he
    · exact (h _ _ hi hj he (ei.trans ej.symm)).elim
    · exact he
    · exact (h _ _ hj hi he (ej.trans ei.symm)).elim
  · intro i hi he
    have h := List.getElem?_eq_none_iff.mp (show (o t.face)[slot4 i]? = none from he)
    rw [hn] at h
    change Target.data i ∈ six at hi
    cases i <;> simp [six,slot4] at hi h

private theorem rows_legal {r : Rows S} (h : r.wiring L o) (b : Bool)
    (p : Piece) (hp : p ∈ r.pieces o b) : p.legal ∧ p.key.1 = b := by
  rcases List.mem_append.mp hp with hw|hs
  · obtain ⟨t,_,rfl⟩ := List.mem_map.mp hw
    exact ⟨wide_legal b t,rfl⟩
  · obtain ⟨t,ht,rfl⟩ := List.mem_map.mp hs
    obtain ⟨hf,perm,hn,_⟩ := h.2.2.1 t ht
    exact ⟨small_legal b t (perm.symm.nodup (check_closed hf).1) hn,rfl⟩

private theorem rows_distinct {r : Rows S} (h : r.wiring L o) (b : Bool) :
    distinct (r.pieces o b) := by
  obtain ⟨hw,hd,hs,hn⟩ := h
  unfold distinct Rows.pieces
  rw [List.map_append,List.map_map,List.map_map]
  refine List.nodup_append.mpr ⟨?_,?_,?_⟩
  · apply List.pairwise_map.mpr
    apply List.Pairwise.imp _ (List.pairwise_map.mp hd)
    intro u v hne he
    apply hne
    have hf : Sharp.Face.oct u.a u.b = Sharp.Face.oct v.a v.b := congrArg Prod.snd he
    simp at hf ⊢
    omega
  · apply List.pairwise_map.mpr
    apply List.Pairwise.imp _ (List.pairwise_map.mp hn)
    intro u v hne he
    exact hne (congrArg Prod.snd he)
  · intro i hi j hj he
    obtain ⟨u,hu,rfl⟩ := List.mem_map.mp hi
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hj
    have hf : Sharp.Face.oct u.a u.b = v.face := congrArg Prod.snd he
    obtain ⟨hc,hp,hlen,_⟩ := hs v hv
    have hw' : (u.a : Int) + u.b < L := by have := hw u hu; omega
    have eq := (check_weight hc).symm.trans (hp.length_eq.symm.trans hlen)
    rw [← hf] at eq
    simp [checkWeight, hw'] at eq

theorem circuit_layout {S : Gadget} {L : Nat} {o : Layout} {x z : Rows S}
    (hx : x.wiring L o) (hz : z.wiring L o) :
    distinct (circuit o x z) ∧ ∀ p ∈ circuit o x z, p.legal := by
  constructor
  · unfold distinct circuit
    rw [List.map_append]
    refine List.nodup_append.mpr ⟨rows_distinct hx true,rows_distinct hz false,?_⟩
    intro i hi j hj he
    obtain ⟨u,hu,rfl⟩ := List.mem_map.mp hi
    obtain ⟨v,hv,rfl⟩ := List.mem_map.mp hj
    have ha := (rows_legal hx true u hu).2
    have hb := (rows_legal hz false v hv).2
    rw [he,hb] at ha
    contradiction
  · intro p hp
    rcases List.mem_append.mp hp with hp|hp
    · exact (rows_legal hx true p hp).1
    · exact (rows_legal hz false p hp).1

end TwoFlag.Chain.Clifford
