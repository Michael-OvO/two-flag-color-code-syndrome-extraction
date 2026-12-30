import Addresses

/-! Passive Pauli hits identify distinct data CNOTs. Equal points on
different checks are separate locations. A face cannot be both a full
octagon and a four-body check, since their check lengths differ. -/
namespace TwoFlag.Chain.Clifford

theorem hits_sublist (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    (x : Bool) (es : List Target) (gs : List Post) :
    (hits F atData x es gs).Sublist (addresses F atData es) := by
  induction es generalizing gs with
  | nil => cases gs <;> exact List.Sublist.slnil
  | cons e es ih =>
    cases gs with
    | nil => exact List.nil_sublist _
    | cons g gs =>
      cases e with
      | flag f => exact ih gs
      | data i =>
        have h := ih gs
        unfold addresses at h ⊢
        cases hp : atData i with
        | none => simpa [hits,hp] using h
        | some p =>
          cases hg : g.tgt.get (!x)
          · simpa [hits,hp,hg] using h.cons (F,p)
          · simpa [hits,hp,hg] using h.cons₂ (F,p)

private def supported (L n : Nat) (F : Sharp.Face) (us : List Hit) : Prop :=
  us.Nodup ∧ ∀ u ∈ us, u.1 = F ∧ incidence L u ∧ (Sharp.checkPoints L u.1).length = n

private theorem on_row {L n : Nat} {F : Sharp.Face} {us vs : List Hit}
    (hF : Sharp.actual L 0 F) (hn : (Sharp.checkPoints L F).length = n)
    (sub : us.Sublist vs)
    (hp : vs.Perm ((Sharp.checkPoints L F).map fun p => (F,p))) : supported L n F us := by
  constructor
  · apply sub.nodup
    apply hp.symm.nodup
    apply List.Pairwise.map _ _ (check_closed hF).1
    intro _ _ h he
    exact h (congrArg Prod.snd he)
  · intro u hu
    obtain ⟨p,hp,rfl⟩ := List.mem_map.mp (hp.mem_iff.mp (sub.subset hu))
    exact ⟨rfl,⟨hF,hp⟩,hn⟩

variable {L : Nat} {S : Gadget} {order : Layout} {x : Bool}

private theorem wide_support (t : Wide S) (h : Wide.ok L x t) :
    supported L 8 (.oct t.a t.b) (t.hits x) := by
  have ha : (t.a : Int) + t.b < L := by have := h.1; omega
  have ho : Sharp.actual L 0 (.oct t.a t.b) := Or.inl ⟨by omega,by omega,by omega⟩
  have hn : (Sharp.checkPoints L (.oct t.a t.b)).length = 8 := by
    rw [check_weight ho]
    simp [checkWeight,ha]
  exact on_row ho hn (hits_sublist _ _ _ _ _) (wide_addresses S h.1)

private theorem small_support (u : Small) (h : Small.ok L order x u) :
    supported L 4 u.face (u.hits order x) := by
  obtain ⟨hf,hp,hw,_⟩ := h
  have hn := hp.length_eq.symm.trans hw
  exact on_row hf hn (hits_sublist _ _ _ _ _)
    ((small_addresses u.face _ hw).trans (hp.map (fun p => (u.face,p))))

private theorem collect_rows {α : Type} {n : Nat} (xs : List α)
    (F : α → Sharp.Face) (f : α → List Hit)
    (hd : (xs.map F).Nodup) (hs : ∀ t ∈ xs, supported L n (F t) (f t)) :
    (xs.flatMap f).Nodup ∧
    ∀ u ∈ xs.flatMap f, incidence L u ∧ (Sharp.checkPoints L u.1).length = n := by
  constructor
  · apply List.pairwise_flatMap.mpr
    refine ⟨fun t ht => (hs t ht).1,?_⟩
    apply List.Pairwise.imp_of_mem _ (List.pairwise_map.mp hd)
    intro a b ha hb hne u hu v hv heq
    have h1 := ((hs a ha).2 u hu).1
    have h2 := ((hs b hb).2 v hv).1
    exact hne (h1.symm.trans ((congrArg Prod.fst heq).trans h2))
  · intro u hu
    obtain ⟨t,ht,h⟩ := List.mem_flatMap.mp hu
    exact ((hs t ht).2 u h).2

theorem hits_physical {L : Nat} {S : Gadget} {order : Layout} {x : Bool}
    {r : Rows S} (h : Rows.valid L order x r) :
    (∀ u ∈ Rows.hits order x r, incidence L u) ∧ (Rows.hits order x r).Nodup := by
  obtain ⟨hw,hwnd,hs,hsnd⟩ := h
  have hd : (r.large.map (fun t => Sharp.Face.oct t.a t.b)).Nodup := by
    apply List.pairwise_map.mpr
    apply List.Pairwise.imp _ (List.pairwise_map.mp hwnd)
    intro a b hne heq
    apply hne
    simp at heq ⊢
    omega
  obtain ⟨hnw,huw⟩ := collect_rows r.large (fun t => Sharp.Face.oct t.a t.b)
    (Wide.hits x) hd (fun t ht => wide_support t (hw t ht))
  obtain ⟨hns,hus⟩ := collect_rows r.small Small.face (Small.hits order x)
    hsnd (fun u hu => small_support u (hs u hu))
  refine ⟨?_,List.nodup_append.mpr ⟨hnw,hns,?_⟩⟩
  · intro u hu
    rcases List.mem_append.mp hu with hu | hu
    · exact (huw u hu).1
    · exact (hus u hu).1
  · intro u hu v hv he
    subst v
    have hw := (huw u hu).2
    have hs := (hus u hv).2
    omega

end TwoFlag.Chain.Clifford
