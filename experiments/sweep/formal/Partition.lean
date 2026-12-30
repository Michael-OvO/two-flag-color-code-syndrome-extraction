/- Partition physical points between the chain edges and the remaining pairs.
   All geometry and all assumptions about the spins are explicit inputs. -/
import Raw

namespace TwoFlag.Chain

private theorem coverPerm {α : Type} [DecidableEq α] {as bs : List α}
    (ha : as.Nodup) (hb : bs.Nodup) (hm : ∀ x, x ∈ as ↔ x ∈ bs) : as.Perm bs := by
  apply List.perm_iff_count.mpr
  intro x
  rw [ha.count, hb.count]
  simp only [hm]

private def socketsOf (qs : List Sharp.Point) : List Socket :=
  qs.flatMap fun p => [output p, input p]

private theorem memSocketsOf (qs : List Sharp.Point) (s : Socket)
    (hi : ∀ p, site (input p) = p) (ho : ∀ p, site (output p) = p)
    (ih : ∀ s : Socket, inner s.j = true → input (site s) = s)
    (oh : ∀ s : Socket, inner s.j = false → output (site s) = s) :
    s ∈ socketsOf qs ↔ site s ∈ qs := by
  simp only [socketsOf, List.mem_flatMap, List.mem_cons, List.not_mem_nil, or_false]
  constructor
  · rintro ⟨p, hp, h | h⟩
    · rw [h, ho]
      exact hp
    · rw [h, hi]
      exact hp
  · intro h
    refine ⟨site s, h, ?_⟩
    cases he : inner s.j with
    | false => exact Or.inl (oh s he).symm
    | true => exact Or.inr (ih s he).symm

private theorem nodupSocketsOf (qs : List Sharp.Point) (hd : qs.Nodup)
    (hi : ∀ p, site (input p) = p) (ho : ∀ p, site (output p) = p)
    (ih : ∀ s : Socket, inner s.j = true → input (site s) = s)
    (oh : ∀ s : Socket, inner s.j = false → output (site s) = s)
    (ii : ∀ p, inner (input p).j = true) (oo : ∀ p, inner (output p).j = false) :
    (socketsOf qs).Nodup := by
  induction qs with
  | nil => exact List.nodup_nil
  | cons p qs ind =>
    obtain ⟨hp, ht⟩ := List.nodup_cons.mp hd
    have hne : output p ≠ input p := by
      intro e
      have := oo p
      rw [e, ii] at this
      contradiction
    have fresh (s : Socket) (hs : site s = p) : s ∉ socketsOf qs := by
      intro h
      apply hp
      rw [← hs]
      exact (memSocketsOf qs s hi ho ih oh).mp h
    change (output p :: input p :: socketsOf qs).Nodup
    rw [List.nodup_cons, List.nodup_cons]
    exact ⟨fun h => (List.mem_cons.mp h).elim hne (fresh _ (ho p)), fresh _ (hi p), ind ht⟩

private theorem permWeight {ps qs : List Pair} (h : ps.Perm qs) :
    weight ps = weight qs := by
  induction h with
  | nil => rfl
  | cons x _ ind => cases x; rw [weight_cons, weight_cons, ind]
  | swap x y => cases x; cases y; simp only [weight_cons]; omega
  | trans _ _ a b => exact a.trans b

private theorem appendWeight (ps qs : List Pair) :
    weight (ps ++ qs) = weight ps + weight qs := by
  induction ps with
  | nil => simp [weight]
  | cons a tail ind =>
    cases a
    rw [List.cons_append, weight_cons, ind, weight_cons, Int.add_assoc]

private theorem agreementCount (qs : List Sharp.Point) (f : Sharp.Point → Pair) :
    weight (qs.map f) = ((qs.filter fun p => (f p).1 == (f p).2).length : Int) := by
  induction qs with
  | nil => rfl
  | cons p qs ind =>
    rw [List.map_cons, List.filter_cons]
    cases h : f p with
    | mk a b =>
      rw [weight_cons, ind]
      cases a <;> cases b <;> simp [agree, bit, Int.add_comm]

theorem partition (L : Nat) (x delta : Grid) (ms : List Move) (ys : List Sharp.Point)
    (hd : ys.Nodup) (hp : ∀ p ∈ ys, Sharp.physical L 0 p)
    (hcost : ∀ p, Sharp.physical L 0 p → (p ∈ ys ↔ (charges x delta ms p).1 = (charges x delta ms p).2))
    (hfront : (fronts L).Nodup) (hother : (others L).Nodup)
    (hfm : ∀ s, s ∈ fronts L ↔ Sharp.physical L 0 (site s) ∧ evenSlot s.j = true ∧ inner s.j = true)
    (hom : ∀ s, s ∈ others L ↔ Sharp.physical L 0 (site s) ∧ evenSlot s.j = false)
    (hi : ∀ p, site (input p) = p) (ho : ∀ p, site (output p) = p)
    (ih : ∀ s : Socket, inner s.j = true → input (site s) = s)
    (oh : ∀ s : Socket, inner s.j = false → output (site s) = s)
    (ii : ∀ p, inner (input p).j = true) (oo : ∀ p, inner (output p).j = false)
    (hpar : ∀ p, evenSlot (output p).j = evenSlot (input p).j)
    (hu : ∃ qs : List Sharp.Point, qs.Nodup ∧ ∀ p, p ∈ qs ↔ Sharp.physical L 0 p) :
    ∃ off : List Pair, (ends off).Perm ((others L).map (val x delta ms)) ∧
      weight ((fronts L).map fun s => charges x delta ms (site s)) + weight off = (ys.length : Int) := by
  obtain ⟨qs, hq, hall⟩ := hu
  let rest := qs.filter fun p => !onPoint p
  have hfrontInv (s : Socket) (hs : s ∈ fronts L) : input (site s) = s :=
    ih s ((hfm s).mp hs).2.2
  have hn : ((fronts L).map site).Nodup := by
    apply List.pairwise_map.mpr
    apply hfront.imp_of_mem
    intro a b ha hb ne eq
    apply ne
    exact (hfrontInv a ha).symm.trans ((congrArg input eq).trans (hfrontInv b hb))
  have hfirst : ((fronts L).map site).Perm (qs.filter onPoint) := by
    apply coverPerm hn (hq.filter _)
    intro p
    rw [List.mem_map, List.mem_filter, hall]
    constructor
    · rintro ⟨s, hs, rfl⟩
      unfold onPoint
      rw [hfrontInv s hs]
      exact ⟨((hfm s).mp hs).1, ((hfm s).mp hs).2.1⟩
    · rintro ⟨hphys, he⟩
      refine ⟨input p, (hfm _).mpr ?_, hi p⟩
      rw [hi]
      exact ⟨hphys, he, ii p⟩
  have hrest : (socketsOf rest).Perm (others L) := by
    apply coverPerm (nodupSocketsOf rest (hq.filter _) hi ho ih oh ii oo) hother
    intro s
    have slot : onPoint (site s) = evenSlot s.j := by
      unfold onPoint
      cases he : inner s.j with
      | true => rw [ih s he]
      | false => rw [← hpar, oh s he]
    unfold rest
    rw [memSocketsOf _ _ hi ho ih oh, List.mem_filter, hall, Bool.not_eq_true', slot, hom]
  let f := charges x delta ms
  refine ⟨rest.map f, ?_, ?_⟩
  · have he : ends (rest.map f) = (socketsOf rest).map (val x delta ms) := by
      simp [ends, socketsOf, f, charges, List.map_flatMap, List.flatMap_map]
    rw [he]
    exact hrest.map _
  · have htotal : (((fronts L).map site ++ rest).map f).Perm (qs.map f) :=
      ((hfirst.append_right rest).trans (List.filter_append_perm onPoint qs)).map _
    have hys : (qs.filter fun p => (f p).1 == (f p).2).Perm ys := by
      apply coverPerm (hq.filter _) hd
      intro p
      rw [List.mem_filter, hall, beq_iff_eq]
      exact ⟨fun h => (hcost p h.1).mpr h.2, fun h => ⟨hp p h, (hcost p (hp p h)).mp h⟩⟩
    have hw := permWeight htotal
    rw [List.map_append, List.map_map, appendWeight, agreementCount qs f, hys.length_eq] at hw
    exact hw

end TwoFlag.Chain
