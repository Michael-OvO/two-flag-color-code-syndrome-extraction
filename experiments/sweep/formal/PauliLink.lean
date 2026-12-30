import PauliRows
import PauliLift
import PauliStep

/-! Bridge from binary symplectic gates to the active traces. -/
namespace TwoFlag.Chain.Clifford

variable {S : Gadget}

theorem data_active {es : List Target} (r : Run es) (b : Bool) :
    r.data b = (r.active b).data := by
  have h : clean.get b = false := by cases b <;> rfl
  simp only [Run.data, Active.data, emitted, h, Bool.false_xor]

theorem project_result (order : Layout) (b : Bool) (r : Rows S) (ps : Points) :
    (Rows.project order b r).result order ps = r.result order b ps := by
  simp only [Rows.project, Half.result, Rows.result, List.map_map]
  unfold Function.comp LongTrace.sites ShortTrace.sites Wide.project Small.project
    Wide.sites Small.sites
  simp only [data_active]

theorem project_valid {L : Nat} {order : Layout} {b : Bool} {r : Rows S}
    (h : Rows.valid L order b r)
    (hh : (∀ u ∈ Rows.hits order b r, incidence L u) ∧ (Rows.hits order b r).Nodup) :
    Half.valid L order (Rows.project order b r) := by
  obtain ⟨wt,wn,st,sn⟩ := h
  simp only [Rows.project, Half.valid, List.map_map]
  refine ⟨?_, wn, ?_, sn, hh⟩
  · intro t ht
    obtain ⟨u,hu,rfl⟩ := List.mem_map.mp ht
    exact ⟨(wt u hu).1, (quiet_iff u.run b).mp (wt u hu).2⟩
  · intro t ht
    obtain ⟨u,hu,rfl⟩ := List.mem_map.mp ht
    obtain ⟨a,d,l,q,e⟩ := st u hu
    exact ⟨a,d,l,(quiet_iff u.run b).mp q,spare_unused b u.run e⟩

private def grow (x : Bool) (t : LongTrace S) : Wide S := ⟨t.a,t.b,Run.lift x t.run⟩
private def growSmall (x : Bool) (t : ShortTrace) : Small := ⟨t.face,Run.lift x t.run⟩

def embed (b : Bool) (ts : List (LongTrace S)) (us : List ShortTrace) : Rows S :=
  ⟨ts.map (grow b),us.map (growSmall b)⟩

theorem embed_valid (b : Bool) {L : Nat} {order : Layout} {ts : List (LongTrace S)}
    {us : List ShortTrace} (wt : ∀ t ∈ ts, LongTrace.valid L t)
    (wn : (ts.map fun t => (t.a,t.b)).Nodup)
    (st : ∀ u ∈ us, ShortTrace.valid L order u) (sn : (us.map ShortTrace.face).Nodup) :
    Rows.valid L order b (embed b ts us) := by
  simp only [Rows.valid, embed, List.map_map]
  refine ⟨?_,wn,?_,sn⟩
  · intro t ht
    obtain ⟨u,hu,rfl⟩ := List.mem_map.mp ht
    rw [Wide.ok,grow,quiet_iff,lift_active]
    exact wt u hu
  · intro t ht
    obtain ⟨u,hu,rfl⟩ := List.mem_map.mp ht
    obtain ⟨a,d,l,q,e⟩ := st u hu
    rw [Small.ok,growSmall,quiet_iff,lift_active]
    exact ⟨a,d,l,q,lift_spare b u.run e⟩

theorem embed_result (order : Layout) (b : Bool) (ts : List (LongTrace S))
    (us : List ShortTrace) (xs : Points) :
    (embed b ts us).result order b xs =
      (ts.map LongTrace.sites ++ us.map (ShortTrace.sites order)).foldl flip xs := by
  simp only [embed, Rows.result, List.map_map]
  unfold Function.comp LongTrace.sites ShortTrace.sites Wide.sites Small.sites grow growSmall
  simp only [data_active,lift_active]

theorem embed_out (order : Layout) (b : Bool) (ts : List (LongTrace S)) (us : List ShortTrace) :
    (embed b ts us).outgoing order b = [] := by
  simp [Rows.outgoing, Rows.hits, embed, List.flatMap_map,
    grow, growSmall, Wide.hits, Small.hits, lift_hits]

theorem embed_weight (b : Bool) (ts : List (LongTrace S)) (us : List ShortTrace) :
    (embed b ts us).weight =
      (ts.map fun t => t.run.amount).sum + (us.map fun u => u.run.amount).sum := by
  simp [Rows.weight, embed, Function.comp_def, grow, growSmall, lift_weight]

end TwoFlag.Chain.Clifford
