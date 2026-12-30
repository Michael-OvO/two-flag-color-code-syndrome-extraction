import Circuit
import WireGeometry

/-! Contributions from different pieces can overlap on a data wire.
    Counting with multiplicity modulo two gives the same membership
    bit as the sequential support updates. -/
namespace TwoFlag.Chain.Clifford

theorem parity_append (q : Sharp.Point) (xs ys : Points) :
    parityAt q (xs ++ ys) = (parityAt q xs ^^ parityAt q ys) := by
  unfold parityAt
  rw [List.count_append, Nat.add_mod]
  rcases Nat.mod_two_eq_zero_or_one (xs.count q) with h | h <;>
    rcases Nat.mod_two_eq_zero_or_one (ys.count q) with g | g <;> rw [h,g] <;> rfl

private theorem flip_parity (q : Sharp.Point) (xs ys : Points) :
    decide (q ∈ flip xs ys) = (decide (q ∈ xs) ^^ parityAt q ys) := by
  induction ys generalizing xs with
  | nil => simp [flip, parityAt]
  | cons p ps ih =>
    have h : parityAt q [p] = decide (q ∈ [p]) := by
      by_cases e : p = q
      · subst p
        simp [parityAt]
      · simp [parityAt, e, Ne.symm e]
    have hs : flip xs (p :: ps) = flip (flip xs [p]) ps := rfl
    rw [hs, ih, flip_bit xs (qs := [p]) (by simp), Bool.xor_assoc,
        ← List.singleton_append (x := p) (l := ps), parity_append, h]

private theorem primary_rows {S : Gadget} {L : Nat} {o : Layout} {r : Rows S}
    (hr : r.wiring L o) (b : Bool) (xs : Points) :
    r.result o b xs = flip xs ((r.pieces o b).flatMap fun p => p.changes b) := by
  have hl : r.large.map ((fun p : Piece => p.changes b) ∘ Wide.piece b) =
      r.large.map (Wide.sites b) := by
    apply List.map_congr_left
    intro t _
    change (if b = b then (t.piece b).primary else (t.piece b).secondary) = _
    rw [if_pos rfl, wide_primary]
  have hs : r.small.map ((fun p : Piece => p.changes b) ∘ Small.piece o b) =
      r.small.map (Small.sites o b) := by
    apply List.map_congr_left
    intro t ht
    change (if b = b then (t.piece o b).primary else (t.piece o b).secondary) = _
    rw [if_pos rfl, small_primary o b t (hr.2.2.1 t ht).2.2.1]
  rw [Rows.pieces, List.flatMap_def, List.map_append, List.map_map, List.map_map,
      hl, hs, flip, List.foldl_flatten]
  rfl

private theorem secondary_rows {S : Gadget} (o : Layout) (r : Rows S)
    (a b : Bool) (h : a ≠ b) :
    (r.pieces o a).flatMap (fun p => p.changes b) = r.outgoing o a := by
  simp only [Rows.pieces, List.flatMap_append, List.flatMap_map, Rows.outgoing, Rows.hits,
    List.map_append, List.map_flatMap, Piece.changes, Wide.piece, Small.piece, if_neg h]
  rfl

theorem data_parity {S : Gadget} {L : Nat} {o : Layout} {x z : Rows S}
    (hx : x.wiring L o) (hz : z.wiring L o) (xs zs : Points) (q : Sharp.Point) (b : Bool) :
    (decide (q ∈ (if b then xs else zs)) ^^
      parityAt q ((circuit o x z).flatMap fun p => p.changes b)) =
    decide (q ∈ (if b then x.result o true (flip xs (z.outgoing o false))
      else z.result o false (flip zs (x.outgoing o true)))) := by
  rw [circuit, List.flatMap_append, parity_append]
  cases b with
  | false =>
    simp only [Bool.false_eq_true, if_false]
    rw [secondary_rows o x true false (by decide), primary_rows hz,
        flip_parity, flip_parity, Bool.xor_assoc]
  | true =>
    simp only [if_true]
    rw [secondary_rows o z false true (by decide), primary_rows hx,
        flip_parity, flip_parity, Bool.xor_assoc, Bool.xor_comm _ (parityAt q (z.outgoing o false))]

end TwoFlag.Chain.Clifford
