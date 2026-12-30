import Columns

set_option autoImplicit false

/-!
# The lower bound with a price table of its own on every octagon

`AllDistances` proves the bound for one table that all octagons share.  The chain argument (`path_bound`,
`physical_bound`) never uses that the tables agree; here the bookkeeping is repeated with a table `K f` on octagon `f`.
-/
namespace TwoFlag.Chain

abbrev Tables := Addr → Prices

/-- What the table of octagon `f` has to satisfy. -/
def fair (L : Nat) (K : Prices) (f : Addr) : Prop :=
  ∀ v, Pays (normMask f v) (K v) (decide (f.1 + f.2 + 1 = (L : Int)))

def blockAt (L : Nat) (K : Tables) (ms : List Move) (x delta : Grid)
    (bound : ∀ f, ¬square L f → delta f = true) (f : Addr) : Block :=
  localBlock L (K f) ms x delta bound f

section
variable {L : Nat} {K : Tables} {ms : List Move} {x delta : Grid}
variable {bound : ∀ f, ¬square L f → delta f = true}

/-- `trace_segment` with a table for each octagon. -/
theorem trace_at (legal : Legal L ms) (i : Nat) (n : Nat) (r : Int) (endRow : r + n = L) :
    let bs := (segment i r n).map (blockAt L K ms x delta bound)
    let s := stateAt x delta ms i r
    let h := lastFace L i
    let d := trace s bs (x h)
    (bs.foldl step s).nextM = true ∧
    d.linked = (((segment i r n ++ [h]).flatMap edgeHeads).map fun u => charges x delta ms (site u)) ∧
    d.free = ((segment i r n).flatMap freeAt ++ ([⟨h,.v1⟩,⟨h,.v3⟩] : List Socket)).map (val x delta ms) ∧
    d.paid = ((segment i r n).map fun f => K f (atFace ms f)).sum := by
  induction n generalizing r with
  | zero => exact trace_segment (K := K (0,0)) (bound := bound) legal i 0 r endRow
  | succ n ih =>
    specialize ih (r+1) (by omega)
    simp only [segment_cons, List.map_cons, List.foldl_cons, blockAt,
               full_step (delta := delta) (stateAt x delta ms i r) (atRow i r) rfl,
               slide, List.cons_append, List.flatMap_cons, List.map_append, incoming_pairs,
               List.append_assoc, List.sum_cons, List.nil_append] at *
    obtain ⟨he, ha, hb, hc⟩ := ih
    simp only [he, ha, hb, hc, and_self]
end

theorem bulk_cell {L i : Nat} {f : Addr} (hf : f ∈ bulk L i) : cell L f := by
  obtain ⟨t, ht, rfl⟩ := List.mem_map.mp hf
  have := List.mem_range.mp ht
  exact (cell_mem L _).mp (List.mem_flatMap.mpr ⟨i, List.mem_range.mpr (by omega), List.mem_map.mpr ⟨t, ht, rfl⟩⟩)

/-- `path_builder` with a table for each octagon.  Each path satisfies the hypothesis of `path_bound`. -/
theorem path_at {L : Nat} (K : Tables) (hK : ∀ f, cell L f → fair L (K f) f) {ms : List Move} {x delta : Grid}
    {ys : List Sharp.Point} (rep : Represents L ys x delta) (legal : Legal L ms)
    (i : Nat) (hi : i ≤ L) : ∃ p : Path, p.good ∧
      p.data.linked = (front L i).map (fun s => charges x delta ms (site s)) ∧
      p.data.free = (other L i).map (val x delta ms) ∧
      p.data.paid = ((bulk L i).map fun f => K f (atFace ms f)).sum := by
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
  have ht := trace_at (K := K) (x := x) (delta := delta) (bound := bound) legal i (L-i) i (by omega)
  rw [show segment i i (L-i) = bulk L i by rfl, s0] at ht
  obtain ⟨hend, hlinked, hfree, hpaid⟩ := ht
  refine ⟨⟨x (legFace i), delta (atRow i i), delta (down (legFace i)),
           (bulk L i).map (blockAt L K ms x delta bound), x (lastFace L i), hend⟩,
          ?_, ?_, ?_, hpaid⟩
  · intro g hg
    obtain ⟨f, hf, rfl⟩ := List.mem_map.mp hg
    exact hK f (bulk_cell hf) (atFace ms f)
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

theorem sum_append (xs ys : List Int) : (xs ++ ys).sum = xs.sum + ys.sum := by
  induction xs with
  | nil => simp
  | cons x xs ih => rw [List.cons_append, List.sum_cons, ih, List.sum_cons, Int.add_assoc]

theorem weight_append (xs ys : List Pair) : weight (xs ++ ys) = weight xs + weight ys := by
  unfold weight
  rw [List.map_append, sum_append]

/-- `joinPaths` with a table for each octagon. -/
theorem join_at (L : Nat) (x delta : Grid) (ms : List Move) (K : Tables)
    (hp : ∀ i : Nat, i ≤ L → ∃ p : Path, p.good ∧
      p.data.linked = (front L i).map (fun s => charges x delta ms (site s)) ∧
      p.data.free = (other L i).map (val x delta ms) ∧
      p.data.paid = ((bulk L i).map fun f => K f (atFace ms f)).sum)
    (hz : (spare L).map (val x delta ms) = List.replicate (2*(L+2)) false) :
    ∃ ps : List Path, ps.length = L+1 ∧ (∀ p ∈ ps, Path.good p) ∧
      onCost ps = weight ((fronts L).map fun s => charges x delta ms (site s)) +
                  ((allCells L).map fun f => K f (atFace ms f)).sum ∧
      (others L).map (val x delta ms) = loose ps ++ List.replicate (2*(L+2)) false := by
  have collect (is : List Nat) (hi : ∀ i ∈ is, i ≤ L) :
      ∃ ps : List Path, ps.length = is.length ∧ (∀ p ∈ ps, Path.good p) ∧
        onCost ps = weight ((is.flatMap (front L)).map fun s => charges x delta ms (site s)) +
                    ((is.flatMap (bulk L)).map fun f => K f (atFace ms f)).sum ∧
        (is.flatMap (other L)).map (val x delta ms) = loose ps := by
    induction is with
    | nil => exact ⟨[], rfl, by simp, by simp [onCost, weight], rfl⟩
    | cons i is ih =>
      obtain ⟨p, hf, hl, hu, ht⟩ := hp i (hi i (by simp))
      obtain ⟨ps, hn, hfs, hc, hus⟩ := ih (fun j hj => hi j (List.mem_cons_of_mem _ hj))
      refine ⟨p :: ps, by simp [hn], ?_, ?_, ?_⟩
      · intro q hq
        rcases List.mem_cons.mp hq with rfl | hm
        · exact hf
        · exact hfs _ hm
      · rw [show onCost (p :: ps) = p.data.raw + onCost ps by simp [onCost], Data.raw, hl, ht, hc]
        simp only [List.flatMap_cons, List.map_append, weight_append, sum_append]
        omega
      · rw [List.flatMap_cons, List.map_append, hus, show loose (p :: ps) = p.data.free ++ loose ps by simp [loose], hu]
  obtain ⟨ps, hn, hf, hc, hu⟩ :=
    collect (List.range (L+1)) (fun i hi => Nat.lt_succ_iff.mp (List.mem_range.mp hi))
  refine ⟨ps, by simpa using hn, hf, hc, ?_⟩
  rw [others, List.map_append, hu, hz]

/-- **The bound.**  Take any logical operator and change it on the octagons by arbitrary patterns, at the price of the
table of each octagon.  Then price and remaining weight together are at least `d`. -/
theorem bound_at {L : Nat} (hL : 1 ≤ L) (K : Tables) (hK : ∀ f, cell L f → fair L (K f) f)
    {ys : Points} {ms : List Move} (log : Sharp.logical L 0 ys) (legal : Legal L ms) (uniq : Uniq ms) :
    dist L ≤ ((ms.foldl Move.act ys).length : Int) + ((allCells L).map fun f => K f (atFace ms f)).sum := by
  obtain ⟨x, delta, rep⟩ := represent hL log
  obtain ⟨nd, physical, weightAt⟩ := move_support log rep legal uniq
  obtain ⟨off, pairing, weights⟩ := partition L x delta ms (ms.foldl Move.act ys)
    nd physical weightAt (fronts_nodup L) (others_nodup L) (front_mem L) (other_mem L)
    site_input site_output input_site output_site input_inner output_outer port_parity
    (universe_list L)
  obtain ⟨paths, legs, good, prices, sockets⟩ := join_at L x delta ms K (path_at K hK rep legal) (spare_zero rep legal)
  have h := physical_bound L paths off good legs (sockets ▸ pairing)
  rw [prices] at h
  unfold dist
  omega

theorem normMask_row (a b : Nat) (v : Mask) : normMask ((a : Int),(b : Int)) v = orient (a+b) v := by
  have h : ((a : Int) + b) % 2 = 0 ↔ (a + b) % 2 = 0 := by omega
  simp only [normMask, orient, h]

theorem orient_twice (r : Nat) (v : Mask) : orient r (orient r v) = v := by
  unfold orient; split <;> rfl

/-- **Sharpness.**  Octagon `(a,b)` and a pattern `v` on it: for each shape of the condition some logical operator of
weight `d` contains the shape, so that after the change by `v` its weight is `d` minus the score. -/
theorem sharp_at {L a b : Nat} (hl : a + b < L) (v : Mask) (n : Bool) (i : Slot) (neg : Bool)
    (hn : boundary L (a+b) = true → n = true) :
    ∃ ys : Points, Sharp.logical L 0 ys ∧ (ys.length : Int) = dist L ∧ Sharp.meets ys a b (chosen (a+b) n i neg) ∧
      ((Move.act ys ⟨a,b,v⟩).length : Int) =
        dist L - (if neg then -score (orient (a+b) v) n i else score (orient (a+b) v) n i) := by
  have all : Sharp.allowed L a b (chosen (a+b) n i neg) := by
    obtain ⟨k, hk, c, hc⟩ := permitted (r := a+b) hl hn i neg
    refine ⟨k, ?_, c, ?_⟩
    · have : ((L : Int) - ((a+b : Nat) : Int) - 0) = (L : Int) - a - b := by omega
      rwa [this] at hk
    · have : ((((a+b : Nat) : Int) + 0) % 2 = 0) = (((a : Int) + b) % 2 = 0) := by
        congr 2
      rw [hc]; simp only [this]
  obtain ⟨ys, log, wt, hit, _, len⟩ := Sharp.sharp_cost (a := (a : Int)) (b := b) (L := (L : Int)) (by omega) (by omega)
    (by omega) all v.atSlot
  have sc := score_bridge (a+b) (orient (a+b) v) n i neg
  rw [orient_twice] at sc
  rw [sc] at len
  exact ⟨ys, log, wt, hit, len⟩

end TwoFlag.Chain
