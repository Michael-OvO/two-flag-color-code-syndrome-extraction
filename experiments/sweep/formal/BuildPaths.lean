/- Translate a physical collection of masks and face bits to path terms. -/
import Moves
import Wiring

namespace TwoFlag.Chain

def down (f : Addr) : Addr := (f.1 + 1, f.2 + 1)

theorem row_id (i : Nat) (r : Int) : (atRow i r).1 + (atRow i r).2 = r :=
  ChainGeometry.row_face i r

theorem down_row (i : Nat) (r : Int) : down (atRow i r) = atRow i (r+2) :=
  (ChainGeometry.two_steps i r).symm

def normMask (f : Addr) (v : Mask) :=
  if (f.1 + f.2) % 2 = 0 then v else v.swap

def localBlock (L : Nat) (K : Prices) (ms : List Move) (x delta : Grid)
    (bound : ∀ f, ¬square L f → delta f = true) (f : Addr) : Block where
  error := normMask f (atFace ms f)
  spin := x f
  lastRow := decide (f.1 + f.2 + 1 = (L : Int))
  n := delta (down f)
  cost := K (atFace ms f)
  edge := by
    intro last
    apply bound
    simp only [decide_eq_true_eq] at last
    simp only [square, Sharp.actual, down]
    omega

def stateAt (x delta : Grid) (ms : List Move) (i : Nat) (r : Int) : State :=
  ⟨delta (atRow i r), delta (atRow i (r+1)),
   val x delta ms ⟨atRow i (r-1),.v4⟩, val x delta ms ⟨atRow i (r-1),.v6⟩⟩

def segment (i : Nat) (r : Int) (n : Nat) : List Addr :=
  (List.range n).map fun (t : Nat) => atRow i (r + t)

theorem segment_cons (i : Nat) (r : Int) (n : Nat) :
    segment i r (n+1) = atRow i r :: segment i (r+1) n := by
  unfold segment
  rw [List.range_succ_eq_map, List.map_cons, List.map_map]
  simp only [Int.natCast_zero, Int.add_zero, List.cons.injEq, true_and]
  apply List.map_congr_left
  intro t _
  simp only [Function.comp_apply]
  congr 1
  omega

section
variable {L : Nat} {K : Prices} {ms : List Move} {x delta : Grid}
variable {bound : ∀ f, ¬square L f → delta f = true}

theorem actual_slot (f : Addr) (j : Sharp.Slot) :
    (localBlock L K ms x delta bound f).v.atSlot j =
    ((atFace ms f).atSlot (normalize f j) ^^ x f) := by
  cases j <;> by_cases hc : (f.1+f.2)%2 = 0 <;> cases hx : x f <;>
    simp [localBlock, Block.v, Mask.atSlot, normMask, normalize, hc, hx,
          Mask.flip, Mask.swap, Sharp.rho]

theorem slide (i : Nat) (r : Int) :
    step (stateAt x delta ms i r) (localBlock L K ms x delta bound (atRow i r)) =
    stateAt x delta ms i (r+1) := by
  have h4 := actual_slot (L := L) (K := K) (ms := ms) (x := x)
    (delta := delta) (bound := bound) (atRow i r) .v4
  have h6 := actual_slot (L := L) (K := K) (ms := ms) (x := x)
    (delta := delta) (bound := bound) (atRow i r) .v6
  simp only [Mask.atSlot] at h4 h6
  have hn : (localBlock L K ms x delta bound (atRow i r)).n = delta (atRow i (r+2)) := by
    change delta (down _) = _
    rw [down_row]
  simp only [step, stateAt, h4, h6, hn, show r+1-1 = r by omega, show r+1+1 = r+2 by omega]
  rw [← down_row i r]
  rfl

theorem incoming_pairs (x delta : Grid) (ms : List Move) (i : Nat) (r : Int) :
    (edgeHeads (atRow i r)).map (fun s => charges x delta ms (site s)) =
    [((stateAt x delta ms i r).p, val x delta ms ⟨atRow i r,.v0⟩),
     ((stateAt x delta ms i r).q, val x delta ms ⟨atRow i r,.v2⟩)] := by
  simp only [edgeHeads, List.map_cons, List.map_nil, charges, (pinsA i r).1, (pinsA i r).2,
             (pinsB i r).1, (pinsB i r).2, stateAt]

theorem full_step (s : State) (f : Addr) (hm : s.m = delta f)
    (tail : List Block) (hyp : Bool) :
    trace s (localBlock L K ms x delta bound f :: tail) hyp =
      let d := trace (step s (localBlock L K ms x delta bound f)) tail hyp
      ⟨(s.p,val x delta ms ⟨f,.v0⟩) :: (s.q,val x delta ms ⟨f,.v2⟩) :: d.linked,
       (freeAt f).map (val x delta ms) ++ d.free,
       K (atFace ms f) + d.paid⟩ := by
  have hv := actual_slot (L := L) (K := K) (ms := ms) (x := x)
    (delta := delta) (bound := bound) f
  have h0 := hv .v0
  have h1 := hv .v1
  have h2 := hv .v2
  have h3 := hv .v3
  have h5 := hv .v5
  have h7 := hv .v7
  simp only [Mask.atSlot] at h0 h1 h2 h3 h5 h7
  rw [trace, hm, h0, h1, h2, h3, h5, h7]
  rfl
end


section
variable {L : Nat} {K : Prices} {ms : List Move} {x delta : Grid}
variable {bound : ∀ f, ¬square L f → delta f = true}

theorem empty_mask (j : Sharp.Slot) : zeroMask.atSlot j = false := by cases j <;> rfl

/-- A chain segment reaches row L after n full blocks. The identities
track both port lists, the local price sum and the last outside bit. -/
theorem trace_segment (legal : Legal L ms) (i : Nat) (n : Nat) (r : Int)
    (endRow : r + n = L) :
    let bs := (segment i r n).map (localBlock L K ms x delta bound)
    let s := stateAt x delta ms i r
    let h := lastFace L i
    let d := trace s bs (x h)
    (bs.foldl step s).nextM = true ∧
    d.linked = (((segment i r n ++ [h]).flatMap edgeHeads).map
      fun u => charges x delta ms (site u)) ∧
    d.free = ((segment i r n).flatMap freeAt ++ ([⟨h,.v1⟩,⟨h,.v3⟩] : List Socket)).map (val x delta ms) ∧
    d.paid = ((segment i r n).map fun f => K (atFace ms f)).sum := by
  induction n generalizing r with
  | zero =>
    have hr : r = (L : Int) := by omega
    subst r
    have hz : atFace ms (atRow i L) = zeroMask := by
      apply atFace_zero legal
      have := row_id i L
      unfold cell
      omega
    have he : delta (atRow i ((L : Int)+1)) = true := by
      apply bound
      have := row_id i ((L : Int)+1)
      simp only [square, Sharp.actual]
      omega
    simp only [show segment i (L : Int) 0 = [] by rfl, lastFace, List.map_nil, List.foldl_nil,
               trace, List.nil_append, List.flatMap_cons, List.flatMap_nil, List.append_nil,
               incoming_pairs, stateAt, he, val, hz, empty_mask, Bool.false_xor, and_self,
               List.map_cons, List.sum_nil]
  | succ n ih =>
    specialize ih (r+1) (by omega)
    simp only [segment_cons, List.map_cons, List.foldl_cons, full_step (delta := delta) (stateAt x delta ms i r) (atRow i r) rfl,
               slide, List.cons_append, List.flatMap_cons, List.map_append, incoming_pairs,
               List.append_assoc, List.sum_cons, List.nil_append] at *
    obtain ⟨he, ha, hb, hc⟩ := ih
    simp only [he, ha, hb, hc, and_self]

end

theorem positioned {L : Nat} (K : Prices) (ms : List Move) (x delta : Grid)
    (bound : ∀ f, ¬square L f → delta f = true) (i : Nat) (f : Addr)
    (hf : f ∈ bulk L i) :
    let g := localBlock L K ms x delta bound f
    ∃ r : Nat, r < L ∧ g.lastRow = boundary L r ∧ K (orient r g.error) ≤ g.cost := by
  obtain ⟨t, ht, rfl⟩ := List.mem_map.mp hf
  have := List.mem_range.mp ht
  refine ⟨i+t, by omega, ?_, ?_⟩
  · simp only [localBlock, boundary, row_id]
    apply decide_eq_decide.mpr
    omega
  · simp only [localBlock, orient, normMask, row_id]
    have he : ((i : Int) + t) % 2 = 0 ↔ (i+t) % 2 = 0 := by omega
    simp only [he]
    split <;> exact Int.le_refl _

theorem before_leg (L i : Nat) : ¬realFace L (precursor i) := by
  simp only [realFace, Sharp.actual, precursor, atRow, ChainGeometry.predecessor]
  split <;> simp only <;> omega

theorem not_leg_cell (L i : Nat) : ¬cell L (legFace i) := by
  simp only [cell, legFace, atRow, ChainGeometry.leg]
  split <;> simp only <;> omega

theorem path_builder {L : Nat} (K : Prices) {ms : List Move} {x delta : Grid}
    {ys : List Sharp.Point} (rep : Represents L ys x delta) (legal : Legal L ms)
    (i : Nat) (hi : i ≤ L) : ∃ p : Path,
      fits L K [p] ∧
      p.data.linked = (front L i).map (fun s => charges x delta ms (site s)) ∧
      p.data.free = (other L i).map (val x delta ms) ∧
      p.data.paid = ((bulk L i).map fun f => K (atFace ms f)).sum := by
  let bound := rep.2.1
  have hleg := atFace_zero legal (legFace i) (not_leg_cell L i)
  have hpre := before_leg L i
  have hprev := atFace_zero legal (precursor i) (by
    simp only [cell, precursor, atRow, ChainGeometry.predecessor]
    split <;> simp only <;> omega)
  have hvirt := rep.1 (precursor i) hpre
  have dleg : down (legFace i) = atRow i ((i : Int)+1) := by
    unfold legFace
    rw [down_row, show (i : Int)-1+2 = i+1 by omega]
  have dpre : down (precursor i) = atRow i i := by
    unfold precursor
    rw [down_row, show (i : Int)-2+2 = i by omega]
  have s0 : stateAt x delta ms i i =
      start (x (legFace i)) (delta (atRow i i)) (delta (down (legFace i))) := by
    unfold stateAt
    rw [← dleg]
    have hv : atFace ms (atRow i (i-1 : Int)) = zeroMask := hleg
    simp only [val, hv, empty_mask, Bool.false_xor, start, legFace, down]
  have ht := trace_segment (K := K) (x := x) (delta := delta) (bound := bound)
    legal i (L-i) i (by omega)
  rw [show segment i i (L-i) = bulk L i by rfl, s0] at ht
  obtain ⟨hend, hlinked, hfree, hpaid⟩ := ht
  refine ⟨⟨x (legFace i), delta (atRow i i), delta (down (legFace i)),
           (bulk L i).map (localBlock L K ms x delta bound), x (lastFace L i), hend⟩,
          ?_, ?_, ?_, hpaid⟩
  · intro p hp g hg
    obtain rfl := List.mem_singleton.mp hp
    obtain ⟨f, hf, rfl⟩ := List.mem_map.mp hg
    exact positioned K ms x delta bound i f hf
  · have hw : charges x delta ms (site ⟨legFace i,.v2⟩) =
        (!delta (atRow i i), x (legFace i)) := by
      have hp : output (site ⟨legFace i,.v2⟩) = ⟨precursor i,.v6⟩ := by
        unfold legFace precursor
        rw [(pinsB i ((i : Int)-1)).2]
        rw [show (i : Int)-1-1 = i-2 by omega]
      have hq : input (site ⟨legFace i,.v2⟩) = ⟨legFace i,.v2⟩ :=
        (pinsB i ((i : Int)-1)).1
      simp only [charges, hp, hq, val, hprev, hleg, empty_mask, Bool.false_xor, hvirt]
      rw [← dpre]
      change (adjust (delta (down (precursor i))) false, _) = _
      cases delta (down (precursor i)) <;> rfl
    simp only [Path.data, front, List.map_cons, hw, hlinked]
  · have hv : val x delta ms ⟨precursor i,.v7⟩ = !delta (atRow i i) := by
      simp only [val, hprev, empty_mask, Bool.false_xor, hvirt]
      rw [← dpre]
      change adjust (delta (down (precursor i))) false = _
      cases delta (down (precursor i)) <;> rfl
    have hl : val x delta ms ⟨legFace i,.v7⟩ =
        adjust (delta (down (legFace i))) (x (legFace i)) := by
      simp only [val, hleg, empty_mask, Bool.false_xor, down]
    simp only [Path.data, other, List.map_cons, hv, hl, hfree]

#print axioms path_builder
end TwoFlag.Chain
