import ReplayRows
import CSSPair

namespace TwoFlag.Chain.Clifford

/-- Both components have zero final syndrome, and the two-component
residual is outside the CSS stabilizer group. -/
def logicalResult (L : Nat) (s : State) : Prop :=
  ∃ a b : Points,
    (∀ q, (s.partner (.data q)).get true = decide (q ∈ a)) ∧
    (∀ q, (s.partner (.data q)).get false = decide (q ∈ b)) ∧
    closedSupport L a ∧ closedSupport L b ∧ ¬(stabilizer L a ∧ stabilizer L b)

private theorem closed_of_perm {L : Nat} {a b : Points} (e : a.Perm b)
    (h : closedSupport L b) : closedSupport L a := by
  obtain ⟨nd,hp,hd⟩ := h
  have ha : ∀ p ∈ a, Sharp.physical L 0 p := fun p hu => hp p (e.mem_iff.mp hu)
  refine ⟨e.symm.nodup nd,ha,fun F hf => ?_⟩
  have hb := hd F hf
  rw [Sharp.dot_is_intersection hf hp] at hb
  rw [Sharp.dot_is_intersection hf ha]
  unfold Sharp.intersection at *
  rwa [(e.filter _).length_eq]

private theorem same_bits {xs ys : Points} (hx : xs.Nodup) (hy : ys.Nodup)
    (h : ∀ p, decide (p ∈ xs) = decide (p ∈ ys)) : xs.Perm ys := by
  apply List.perm_iff_count.mpr
  intro p
  rw [hx.count, hy.count]
  have eq : p ∈ xs ↔ p ∈ ys := by simpa using Bool.eq_iff_iff.mp (h p)
  simp only [eq]

private theorem no_dups (ys : List Points) {xs : Points} (h : xs.Nodup) :
    (ys.foldl flip xs).Nodup := by
  induction ys generalizing xs with
  | nil => exact h
  | cons y ys ih => exact ih (flip_nodup h y)

theorem read_state {L : Nat} {s : State} {a b : Points} (ha : a.Nodup) (hb : b.Nodup)
    (hx : ∀ q, (s.partner (.data q)).get true = decide (q ∈ a))
    (hz : ∀ q, (s.partner (.data q)).get false = decide (q ∈ b)) :
    logicalResult L s ↔
    (Sharp.logical L 0 a ∧ closedSupport L b) ∨ (closedSupport L a ∧ Sharp.logical L 0 b) := by
  constructor
  · rintro ⟨u,v,hu,hv,hc⟩
    have eu := same_bits ha hc.1.1 (fun p => (hx p).symm.trans (hu p))
    have ev := same_bits hb hc.2.1.1 (fun p => (hz p).symm.trans (hv p))
    rcases css_failure_iff.mpr hc with h|h
    · exact Or.inl ⟨logical_of_perm eu h.1,closed_of_perm ev h.2⟩
    · exact Or.inr ⟨closed_of_perm eu h.1,logical_of_perm ev h.2⟩
  · exact fun h => ⟨a,b,hx,hz,css_failure_iff.mp h⟩

theorem output_iff {S : Gadget} {L : Nat} {o : Layout} {x z : Rows S}
    {xs zs : Points} {s : State} (r : Route) (hx : x.wiring L o) (hz : z.wiring L o)
    (dx : xs.Nodup) (dz : zs.Nodup) (hi : setup (circuit o x z) xs zs s) :
    logicalResult L (finish r (circuit o x z) s) ↔
    let a := x.result o true (flip xs (z.outgoing o false))
    let b := z.result o false (flip zs (x.outgoing o true))
    (Sharp.logical L 0 a ∧ closedSupport L b) ∨ (closedSupport L a ∧ Sharp.logical L 0 b) :=
  read_state (no_dups _ (flip_nodup dx _)) (no_dups _ (flip_nodup dz _))
    (fun q => final_data r hx hz hi q true) (fun q => final_data r hx hz hi q false)

end TwoFlag.Chain.Clifford
