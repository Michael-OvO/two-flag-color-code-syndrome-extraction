/-
  Realize a set of physical data faults on the opposite half of the round.
  Every point lies on a check of weight four. Group the requested CNOTs
  by these checks so that each check is used at most once. The construction
  requires no weight-eight row and its price is exactly the support size.
-/
import PauliSolo
import PauliRows
import Addresses
import PauliCover

namespace TwoFlag.Chain.Clifford

private theorem distinct_faces (xs : List Sharp.Face) :
    ∃ fs : List Sharp.Face, fs.Nodup ∧ ∀ F, F ∈ fs ↔ F ∈ xs := by
  induction xs with
  | nil => exact ⟨[], List.nodup_nil, fun _ => Iff.rfl⟩
  | cons F xs ih =>
    obtain ⟨fs, nd, mem⟩ := ih
    by_cases h : F ∈ fs
    · refine ⟨fs, nd, fun G => ?_⟩
      rw [List.mem_cons, ← mem]
      exact ⟨Or.inr, fun hh => hh.elim (fun e => e.symm ▸ h) id⟩
    · exact ⟨F :: fs, List.nodup_cons.mpr ⟨h, nd⟩, fun G => by simp [mem]⟩

private def selected (order : Layout) (hs : List Hit) (F : Sharp.Face) : Small :=
  ⟨F, solo F (fun i => (order F)[slot4 i]?) hs six⟩

private structure PassiveRow (L : Nat) (order : Layout) (hs : List Hit) (u : Small) : Prop where
  ok : u.ok L order false
  empty : u.sites order false = []
  price : u.run.weight = ((u.hits order false).length : Int)
  nd : (u.hits order false).Nodup
  mem : ∀ v : Hit, v ∈ u.hits order false ↔ v ∈ hs ∧ v.1 = u.face

private theorem selected_spec {L : Nat} (o : FourOrder L) {hs : List Hit}
    (valid : ∀ v ∈ hs, incidence L v ∧ (Sharp.checkPoints L v.1).length = 4)
    (F : Sharp.Face) (hf : F ∈ hs.map Prod.fst) :
    PassiveRow L o.order hs (selected o.order hs F) := by
  obtain ⟨v, hv, rfl⟩ := List.mem_map.mp hf
  obtain ⟨⟨ha, _⟩, h4⟩ := valid v hv
  have ord := o.physical v.1 ha h4
  have len := ord.length_eq.trans h4
  let atData := fun i => (o.order v.1)[slot4 i]?
  have perm := small_addresses v.1 (o.order v.1) len
  obtain ⟨quiet, spare, data, paid, cost⟩ := solo_spec v.1 atData hs six
  let ts := (addresses v.1 atData six).filter fun w => decide (w ∈ hs)
  have hitEq : (selected o.order hs v.1).hits o.order false = ts := paid
  refine ⟨⟨ha, ord, len, quiet, spare⟩, ?_, ?_, ?_, ?_⟩
  · change fourPoints (o.order v.1) ((solo v.1 atData hs six).data false) = []
    rw [data]
    unfold fourPoints
    split <;> rfl
  · rw [hitEq]
    exact cost
  · rw [hitEq]
    apply List.Pairwise.filter
    apply perm.nodup_iff.mpr
    have nd := ord.nodup_iff.mpr (check_closed ha).1
    apply nd.map
    intro _ _ ne he
    exact ne (congrArg Prod.snd he)
  · intro w
    rw [hitEq]
    change w ∈ (addresses v.1 atData six).filter (fun u => decide (u ∈ hs)) ↔
      w ∈ hs ∧ w.1 = v.1
    rw [List.mem_filter, decide_eq_true_eq, perm.mem_iff]
    constructor
    · rintro ⟨h, hw⟩
      obtain ⟨_, _, rfl⟩ := List.mem_map.mp h
      exact ⟨hw, rfl⟩
    · rintro ⟨hw, he⟩
      have site : w.2 ∈ Sharp.checkPoints L v.1 := he ▸ (valid w hw).1.2
      exact ⟨List.mem_map.mpr ⟨w.2, ord.mem_iff.mpr site, Prod.ext he.symm rfl⟩, hw⟩

private theorem all_hits {L : Nat} {order : Layout} {hs : List Hit} {us : List Small}
    (hd : hs.Nodup) (nd : (us.map Small.face).Nodup)
    (faces : ∀ F, F ∈ us.map Small.face ↔ F ∈ hs.map Prod.fst)
    (valid : ∀ u ∈ us, PassiveRow L order hs u) :
    (us.flatMap (Small.hits order false)).Perm hs := by
  have unique : (us.flatMap (Small.hits order false)).Nodup := by
    apply List.pairwise_flatMap.mpr
    refine ⟨fun u hu => (valid u hu).nd, ?_⟩
    apply (List.pairwise_map.mp nd).imp_of_mem
    intro u v hu hv diff a ha b hb eq
    have fa := ((valid u hu).mem a).mp ha
    have fb := ((valid v hv).mem b).mp hb
    exact diff (fa.2.symm.trans ((congrArg Prod.fst eq).trans fb.2))
  have mem (v : Hit) : v ∈ us.flatMap (Small.hits order false) ↔ v ∈ hs := by
    constructor
    · intro hv
      obtain ⟨u, hu, hit⟩ := List.mem_flatMap.mp hv
      exact (((valid u hu).mem v).mp hit).1
    · intro hv
      have hf := (faces v.1).mpr (List.mem_map.mpr ⟨v, hv, rfl⟩)
      obtain ⟨u, hu, eq⟩ := List.mem_map.mp hf
      exact List.mem_flatMap.mpr ⟨u, hu, ((valid u hu).mem v).mpr ⟨hv, eq.symm⟩⟩
  apply List.perm_iff_count.mpr
  intro v
  rw [unique.count, hd.count]
  simp only [mem]

private theorem total {L : Nat} {order : Layout} {hs : List Hit} {us : List Small}
    (valid : ∀ u ∈ us, PassiveRow L order hs u) :
    (us.map fun u => u.run.weight).sum =
      ((us.flatMap (Small.hits order false)).length : Int) ∧
    (us.map (Small.sites order false)).foldl flip [] = [] := by
  induction us with
  | nil => exact ⟨rfl, rfl⟩
  | cons u us ih =>
    have first := valid u (List.mem_cons_self ..)
    obtain ⟨fee, empty⟩ := ih (fun t ht => valid t (List.mem_cons_of_mem _ ht))
    constructor
    · rw [List.map_cons, List.sum_cons, first.price, fee, List.flatMap_cons,
        List.length_append, Int.natCast_add]
    · rw [List.map_cons, first.empty, List.foldl_cons]
      exact empty

theorem opposite (S : Gadget) {L : Nat} (o : FourOrder L) {xs : Points}
    (hd : xs.Nodup) (hp : ∀ p ∈ xs, Sharp.physical L 0 p) :
    ∃ z : Rows S, Rows.valid L o.order false z ∧
      (Rows.outgoing o.order false z).Perm xs ∧ z.weight = (xs.length : Int) ∧
      z.result o.order false [] = [] := by
  obtain ⟨hs, valid, distinct, hx⟩ := small_passive hd hp
  obtain ⟨fs, nd, mem⟩ := distinct_faces (hs.map Prod.fst)
  let us := fs.map (selected o.order hs)
  have faces : us.map Small.face = fs := by
    rw [List.map_map]
    exact List.map_id _
  have clean : ∀ u ∈ us, PassiveRow L o.order hs u := by
    intro u hu
    obtain ⟨F, hf, rfl⟩ := List.mem_map.mp hu
    exact selected_spec o valid F ((mem F).mp hf)
  have nonrep : (us.map Small.face).Nodup := faces.symm ▸ nd
  have perm := all_hits distinct nonrep (fun F => by rw [faces, mem]) clean
  obtain ⟨price, unchanged⟩ := total clean
  refine ⟨⟨[], us⟩, ⟨by simp, List.nodup_nil, fun u hu => (clean u hu).ok, nonrep⟩,
    ?_, ?_, unchanged⟩
  · rw [← hx]
    exact perm.map Prod.snd
  · have count : (us.flatMap (Small.hits o.order false)).length = xs.length := by
      rw [perm.length_eq, ← hx, List.length_map]
    change 0 + (us.map fun u => u.run.weight).sum = _
    rw [Int.zero_add, price, count]

end TwoFlag.Chain.Clifford
