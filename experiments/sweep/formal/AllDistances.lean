/-
  Main result for the physical one-round cost functional. The pricing function
  is common to all octagons. Its only hypothesis is zero price at zero mask.
-/
import BuildPaths
import Spin
import Inventory
import Join
import Ports
import Partition

namespace TwoFlag.Chain

theorem regroup_physical (K : Prices) (free : K zeroMask = 0)
    (L : Nat) (hL : 1 ≤ L) : expands L K (costs K L) := by
  intro w h
  obtain ⟨ys, ms, log, legal, unique, rfl⟩ := h
  have hl : Legal L ms := by
    intro u hu
    have := legal u hu
    simp only [cell, Move.pos]
    omega
  have hd : Uniq ms := by
    unfold Uniq
    have hm : (ms.map Move.pos) =
        (ms.map (fun u => (u.a, u.b))).map (fun v => ((v.1 : Int), (v.2 : Int))) := by
      rw [List.map_map]
      rfl
    rw [hm]
    apply unique.map
    intro u v hne h
    apply hne
    simp only [Prod.mk.injEq, Int.ofNat_inj] at h
    exact Prod.ext h.1 h.2
  obtain ⟨x, delta, rep⟩ := represent hL log
  obtain ⟨nd, physical, weightAt⟩ := move_support log rep hl hd
  obtain ⟨off, pairing, weights⟩ := partition L x delta ms (ms.foldl Move.act ys)
    nd physical weightAt (fronts_nodup L) (others_nodup L) (front_mem L) (other_mem L)
    site_input site_output input_site output_site input_inner output_outer port_parity
    (universe_list L)
  obtain ⟨paths, legs, fitsK, prices, sockets⟩ :=
    joinPaths L x delta ms K (path_builder K rep hl) (spare_zero rep hl)
  refine ⟨paths, off, legs, fitsK, sockets ▸ pairing, ?_⟩
  rw [prices, cost_sum free hl hd _ (cells_nodup L) (cell_mem L)]
  omega

/-- The exact shared-price criterion, on arbitrary odd distances from five. -/
theorem local_iff (K : Prices) (free : K zeroMask = 0) (L : Nat) (hL : 1 ≤ L) :
    preserves L (costs K L) ↔ criterion L K :=
  reduce_to_prices (regroup_physical K free L hL) (sharp_geometry K L)

/-- A zero mask in the sharpness construction gives a distance-sized
bad support. Thus the lower bound is attained whenever it holds. -/
theorem attained (K : Prices) (free : K zeroMask = 0) (L : Nat) (hL : 1 ≤ L) :
    costs K L (dist L) := by
  have h := one_block (L := L) (r := 0) K (by omega) zeroMask true
    (fun _ => rfl) .zero false
  change costs K L (dist L + K zeroMask - 0) at h
  rwa [free, Int.add_zero, Int.sub_zero] at h

/-- The threshold condition is equivalent to the *minimum* being d. -/
theorem exact_iff (K : Prices) (free : K zeroMask = 0) (L : Nat) (hL : 1 ≤ L) :
    (costs K L (dist L) ∧ preserves L (costs K L)) ↔ criterion L K :=
  ⟨fun h => (local_iff K free L hL).mp h.2,
   fun h => ⟨attained K free L hL, (local_iff K free L hL).mpr h⟩⟩

/-- If the criterion fails, a single block and point flips suffice.
This gives a strict violation without minimizing over all blocks. -/
theorem violation (K : Prices) (L : Nat) (bad : ¬criterion L K) :
    ∃ (r : Nat) (v : Mask) (n : Bool) (i : Slot) (neg : Bool), r < L ∧
      let w := dist L + K (orient r v) - (if neg then -score v n i else score v n i)
      costs K L w ∧ w < dist L := by
  apply Classical.byContradiction
  intro hn
  apply bad
  intro r hr v n hb i
  have ok (neg : Bool) : (if neg then -score v n i else score v n i) ≤ K (orient r v) := by
    apply Int.le_of_not_gt
    intro h
    exact hn ⟨r, v, n, i, neg, hr, one_block K hr v n hb i neg, by omega⟩
  have a : -score v n i ≤ K (orient r v) := ok true
  have b : score v n i ≤ K (orient r v) := ok false
  omega

theorem nested_physical (K : Prices) (free : K zeroMask = 0) :
    (preserves 3 (costs K 3) → preserves 2 (costs K 2)) ∧
    (preserves 2 (costs K 2) → preserves 1 (costs K 1)) := by
  rw [local_iff K free 3 (by decide), local_iff K free 2 (by decide),
      local_iff K free 1 (by decide)]
  exact ⟨nested K, small K⟩

/-- The one-round distance-preserving set at nine is the intersection
over all odd distances from five and is unchanged at every larger odd size. -/
theorem all_odd (K : Prices) (free : K zeroMask = 0) :
    ((∀ L, 1 ≤ L → preserves L (costs K L)) ↔ preserves 3 (costs K 3)) ∧
    (∀ L, 3 ≤ L → (preserves L (costs K L) ↔ preserves 3 (costs K 3))) :=
  from_regrouping K (regroup_physical K free)

#print axioms local_iff
#print axioms all_odd
end TwoFlag.Chain
