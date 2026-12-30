import Raw

namespace TwoFlag.Chain

private theorem joinSumAppend (xs ys : List Int) :
    (xs ++ ys).sum = xs.sum + ys.sum := by
  induction xs with
  | nil => simp
  | cons x xs ih =>
    rw [List.cons_append, List.sum_cons, ih, List.sum_cons, Int.add_assoc]

private theorem joinWeightAppend (xs ys : List Pair) :
    weight (xs ++ ys) = weight xs + weight ys := by
  unfold weight
  rw [List.map_append, joinSumAppend]

/-- Assemble the individual paths in leg order. The linked costs and cell
prices add, while the free slots retain their list order. -/
theorem joinPaths (L : Nat) (x delta : Grid) (ms : List Move) (K : Prices)
    (hp : ∀ i : Nat, i ≤ L → ∃ p : Path,
      fits L K [p] ∧
      p.data.linked = (front L i).map (fun s => charges x delta ms (site s)) ∧
      p.data.free = (other L i).map (val x delta ms) ∧
      p.data.paid = ((bulk L i).map fun f => K (atFace ms f)).sum)
    (hz : (spare L).map (val x delta ms) = List.replicate (2*(L+2)) false) :
    ∃ ps : List Path, ps.length = L+1 ∧ fits L K ps ∧
      onCost ps = weight ((fronts L).map fun s => charges x delta ms (site s)) +
                  ((allCells L).map fun f => K (atFace ms f)).sum ∧
      (others L).map (val x delta ms) = loose ps ++ List.replicate (2*(L+2)) false := by
  have collect (is : List Nat) (hi : ∀ i ∈ is, i ≤ L) :
      ∃ ps : List Path, ps.length = is.length ∧ fits L K ps ∧
        onCost ps = weight ((is.flatMap (front L)).map fun s => charges x delta ms (site s)) +
                    ((is.flatMap (bulk L)).map fun f => K (atFace ms f)).sum ∧
        (is.flatMap (other L)).map (val x delta ms) = loose ps := by
    induction is with
    | nil => exact ⟨[], rfl, by simp [fits], by simp [onCost, weight], rfl⟩
    | cons i is ih =>
      obtain ⟨p, hf, hl, hu, ht⟩ := hp i (hi i (by simp))
      obtain ⟨ps, hn, hfs, hc, hus⟩ :=
        ih (fun j hj => hi j (List.mem_cons_of_mem _ hj))
      refine ⟨p :: ps, by simp [hn], ?_, ?_, ?_⟩
      · intro q hq
        rcases List.mem_cons.mp hq with rfl | hm
        · exact hf _ (by simp)
        · exact hfs _ hm
      · rw [show onCost (p :: ps) = p.data.raw + onCost ps by simp [onCost],
            Data.raw, hl, ht, hc]
        simp only [List.flatMap_cons, List.map_append, joinWeightAppend, joinSumAppend]
        omega
      · rw [List.flatMap_cons, List.map_append, hus,
            show loose (p :: ps) = p.data.free ++ loose ps by simp [loose], hu]
  obtain ⟨ps, hn, hf, hc, hu⟩ :=
    collect (List.range (L+1)) (fun i hi => Nat.lt_succ_iff.mp (List.mem_range.mp hi))
  refine ⟨ps, by simpa using hn, hf, hc, ?_⟩
  rw [others, List.map_append, hu, hz]

#print axioms joinPaths

end TwoFlag.Chain
