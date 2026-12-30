import Raw
import Moves

/-! Consecutive sockets in the chain orientation and zero-valued spare sockets. -/
namespace TwoFlag.Chain

private theorem prevRow (i : Nat) (r : Int) :
    atRow i (r-1) = if r%2 = 0 then ((atRow i r).1-1,(atRow i r).2)
                                else ((atRow i r).1,(atRow i r).2-1) := by
  split <;> apply Prod.ext <;> simp only [atRow,ChainGeometry.face] <;> omega

theorem pinsA (i : Nat) (r : Int) :
    input (site ⟨atRow i r, .v0⟩) = ⟨atRow i r, .v0⟩ ∧
    output (site ⟨atRow i r, .v0⟩) = ⟨atRow i (r-1), .v4⟩ := by
  have hr : (atRow i r).1 + (atRow i r).2 = r := ChainGeometry.row_face i r
  rw [prevRow]
  by_cases he : r%2 = 0 <;>
    simp [site,input,output,plug,normalize,Sharp.atOct,Sharp.rho,hr,he] <;> omega

theorem pinsB (i : Nat) (r : Int) :
    input (site ⟨atRow i r, .v2⟩) = ⟨atRow i r, .v2⟩ ∧
    output (site ⟨atRow i r, .v2⟩) = ⟨atRow i (r-1), .v6⟩ := by
  have hr : (atRow i r).1 + (atRow i r).2 = r := ChainGeometry.row_face i r
  rw [prevRow]
  by_cases he : r%2 = 0 <;>
    simp [site,input,output,plug,normalize,Sharp.atOct,Sharp.rho,hr,he] <;> omega

private theorem inactive (L i : Nat) :
    ¬realFace L (precursor i) ∧ ¬cell L (precursor i) := by
  simp only [realFace,cell,precursor,atRow,ChainGeometry.predecessor,Sharp.actual]
  split <;> simp <;> omega

private theorem offEnd (L : Nat) :
    ¬square L ((precursor (L+1)).1+1, (precursor (L+1)).2+1) := by
  simp only [square,precursor,atRow,ChainGeometry.predecessor,Sharp.actual]
  split <;> simp <;> omega

private theorem spare_length (L : Nat) : (spare L).length = 2*(L+2) := by
  have h (xs : List Nat) : (xs.map (fun _ => 2)).sum = 2 * xs.length := by
    induction xs with
    | nil => rfl
    | cons x xs ih =>
      rw [List.map_cons,List.sum_cons,ih,List.length_cons]
      omega
  simp [spare,List.length_flatMap,h]
  omega

theorem spare_zero {L : Nat} {x delta : Grid} {ms : List Move} {ys : List Sharp.Point}
    (rep : Represents L ys x delta) (legal : Legal L ms) :
    (spare L).map (val x delta ms) = List.replicate (2*(L+2)) false := by
  have raw (i : Nat) (j : Sharp.Slot) :
      ((atFace ms (precursor i)).atSlot (normalize (precursor i) j) ^^
        x (precursor i)) = false := by
    rw [atFace_zero legal _ (inactive L i).2, rep.1 _ (inactive L i).1]
    cases normalize (precursor i) j <;> rfl
  rw [← spare_length, List.map_eq_replicate_iff]
  intro s hs
  simp [spare] at hs
  rcases hs with ⟨i,_,rfl|rfl⟩ | rfl | rfl
  · exact raw _ _
  · exact raw _ _
  · simp only [val, raw, rep.2.1 _ (offEnd L), adjust]
    rfl
  · exact raw _ _

end TwoFlag.Chain
