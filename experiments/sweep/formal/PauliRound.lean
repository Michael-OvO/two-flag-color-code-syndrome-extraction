import PauliLink
import PauliPassive
import PauliIncidence
import PauliCharge

/-! Project a Pauli round into the aligned cost model. For the converse
take a bad trace in one sector and realize its ordinary errors by the
opposite checks, even when there are no input fault locations. -/
namespace TwoFlag.Chain.Clifford

variable {S : Gadget} {L : Nat} {w : Int} {inputs : Bool}

theorem reduce_faults {order : Layout} (h : faultCosts S L order inputs w) :
    ∃ v, roundCosts S L order inputs v ∧ v ≤ w := by
  obtain ⟨xs, zs, x, z, i, xd, xp, zd, zp, hx, hz, log, rfl⟩ := h
  have px := project_valid hx (hits_physical hx)
  have pz := project_valid hz (hits_physical hz)
  refine ⟨_, ⟨xs,zs,Rows.project order true x,Rows.project order false z,
    i,xd,xp,zd,zp,px,pz,?_,rfl⟩, ?_⟩
  · simp only [project_result]
    exact log
  · exact Int.add_le_add (Int.add_le_add (Int.le_refl _) (rows_le _ _ _)) (rows_le _ _ _)

theorem realize_faults (o : FourOrder L) (inputs : Bool)
    (h : gateCosts S L o.order w) : faultCosts S L o.order inputs w := by
  obtain ⟨xs,ts,us,hd,hp,tv,td,uv,ud,log,rfl⟩ := h
  obtain ⟨z,hz,perm,weight,empty⟩ := opposite S o hd hp
  have e : (flip [] (z.outgoing o.order false)).Perm xs :=
    (flip_empty_perm (perm.symm.nodup hd)).trans perm
  refine ⟨[], [], embed true ts us, z, by simp, by simp, by simp, by simp, by simp,
    embed_valid true tv td uv ud, hz, .inl ⟨?_,?_⟩, ?_⟩
  · rw [embed_result]
    exact logical_of_perm (fold_flip_perm e _) log
  · rw [embed_out]
    change closedSupport L (z.result o.order false [])
    rw [empty]
    simp [closedSupport, Sharp.dot]
  · rw [embed_weight, weight]
    simp [startCost]
    omega

theorem full_budget (S : Gadget) (o : FourOrder L) (inputs : Bool) (v : Int) :
    (∃ w, faultCosts S L o.order inputs w ∧ w ≤ v) ↔
    (∃ w, costs (kappa S) L w ∧ w ≤ v) := by
  rw [← gate_budget S L o.order v]
  constructor
  · rintro ⟨w,hw,hv⟩
    obtain ⟨u,hu,huw⟩ := reduce_faults hw
    obtain ⟨t,ht,htu⟩ := project_round hu
    exact ⟨t,ht,Int.le_trans htu (Int.le_trans huw hv)⟩
  · rintro ⟨w,hw,hv⟩
    exact ⟨w,realize_faults o inputs hw,hv⟩

/-- The minimum number of distinct faulty Pauli locations is exactly d. -/
def distance (S : Gadget) (o : FourOrder L) (inputs : Bool) : Prop :=
  faultCosts S L o.order inputs (dist L) ∧ preserves L (faultCosts S L o.order inputs)

theorem full_iff (S : Gadget) (o : FourOrder L) (inputs : Bool) :
    distance S o inputs ↔ validAt S o inputs := by
  rw [distance, validAt, round_iff, ← preserves_columns _ _ o.order, ← gate_preserves]
  constructor
  · exact fun h w hw => h.2 w (realize_faults o inputs hw)
  · intro h
    refine ⟨realize_faults o inputs (gate_attained _ _ _), fun w hw => ?_⟩
    obtain ⟨u,hu,huw⟩ := reduce_faults hw
    obtain ⟨t,ht,htu⟩ := project_round hu
    exact Int.le_trans (h t ht) (Int.le_trans htu huw)

end TwoFlag.Chain.Clifford
