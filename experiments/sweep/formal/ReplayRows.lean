import WireFlags
import WireParity
import WireData

namespace TwoFlag.Chain.Clifford

/-- Shuffling is allowed exactly when each private ancilla sees the
same ordered list of partners and the same post-CNOT errors. -/
structure Route where
  events : List Piece → List Pulse
  ordered : ∀ ps, SameOrder (events ps) (script ps)

def serial : Route := ⟨script, fun _ _ => rfl⟩

def finish (r : Route) (ps : List Piece) (s : State) :=
  replay basis s (r.events ps)

def setup (ps : List Piece) (xs zs : Points) (s : State) : Prop :=
  ready ps s ∧ ∀ q, s.partner (.data q) = ⟨decide (q ∈ xs), decide (q ∈ zs)⟩

private theorem script_data (ps : List Piece) (s : State) (hd : distinct ps)
    (hp : ∀ p ∈ ps, p.legal) (hr : ready ps s) (q : Sharp.Point) (b : Bool) :
    ((replay basis s (script ps)).partner (.data q)).get b =
      ((s.partner (.data q)).get b ^^ parityAt q (ps.flatMap fun p => p.changes b)) := by
  induction ps generalizing s with
  | nil => simp [script, replay, parityAt]
  | cons p ps ih =>
    rw [distinct, List.map_cons, List.nodup_cons] at hd
    rw [ready, List.forall_mem_cons] at hr
    rw [List.forall_mem_cons] at hp
    have h : ready ps (replay basis s p.pulses) := by
      intro u hu
      exact other_ready p u s (fun e => hd.1 (List.mem_map.mpr ⟨u,hu,e.symm⟩)) (hr.2 u hu)
    have e : replay basis s (script (p :: ps)) =
        replay basis (replay basis s p.pulses) (script ps) := by
      rw [script, List.flatMap_cons, replay, List.foldl_append]
      rfl
    rw [e, ih _ hd.2 hp.2 h, piece_data p hp.1 s hr.1, List.flatMap_cons, parity_append,
      Bool.xor_assoc]

variable {S : Gadget} {L : Nat} {o : Layout} {x z : Rows S} {xs zs : Points} {s : State}

theorem final_data (r : Route) (hx : x.wiring L o) (hz : z.wiring L o)
    (hi : setup (circuit o x z) xs zs s) (q : Sharp.Point) (b : Bool) :
    ((finish r (circuit o x z) s).partner (.data q)).get b =
    decide (q ∈ (if b then x.result o true (flip xs (z.outgoing o false))
      else z.result o false (flip zs (x.outgoing o true)))) := by
  obtain ⟨hd,hp⟩ := circuit_layout hx hz
  rw [finish, interleave_partner basis s (r.ordered _),
      script_data _ s hd hp hi.1, hi.2, ← data_parity hx hz xs zs]
  cases b <;> rfl

theorem valid_iff {b : Bool} {x : Rows S} :
    x.valid L o b ↔ x.wiring L o ∧ ∀ p ∈ x.pieces o b, p.run.quiet p.key.1 := by
  simp only [Rows.valid, Wide.ok, Small.ok, Rows.wiring, Rows.pieces, List.forall_mem_append,
    List.forall_mem_map, Wide.piece, Small.piece]
  grind

theorem final_flags (r : Route) (hx : x.wiring L o) (hz : z.wiring L o)
    (hr : ready (circuit o x z) s) :
    silent (circuit o x z) (finish r (circuit o x z) s) ↔
      x.valid L o true ∧ z.valid L o false := by
  have he : silent (circuit o x z) (finish r (circuit o x z) s) ↔
      silent (circuit o x z) (replay basis s (script (circuit o x z))) := by
    simp only [silent, Piece.dark, finish, interleave_partner basis s (r.ordered _)]
  rw [he, script_dark _ _ (circuit_layout hx hz).1 hr, circuit, List.forall_mem_append,
    valid_iff, valid_iff, and_iff_right hx, and_iff_right hz]

end TwoFlag.Chain.Clifford
