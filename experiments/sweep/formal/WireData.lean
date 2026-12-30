import Circuit
import WireStep
import PauliLink

namespace TwoFlag.Chain.Clifford

private theorem parity_cons (q r : Sharp.Point) (ps : Points) :
    parityAt q (r :: ps) = (decide (r = q) ^^ parityAt q ps) := by
  have next (n : Nat) : decide ((n+1)%2 = 1) = !decide (n%2 = 1) := by
    rw [Nat.add_mod]
    rcases Nat.mod_two_eq_zero_or_one n with h | h <;> rw [h] <;> rfl
  by_cases h : r = q <;> simp [parityAt, h, next]

private theorem replay_head (s : State) (e : Pulse) (es : List Pulse) :
    replay basis s (e :: es) = replay basis (push basis s e) es := rfl

-- The passive component receives only the post-gate error of its own
-- partner. Repeated physical addresses cancel in pairs.
private theorem secondary_data (p : Piece) (s : State) (q : Sharp.Point)
    (es : List Target) (gs : List Post) :
    ((replay basis s (List.zipWith (fun e g => ⟨p.key, p.pin e, g⟩) es gs)).partner
      (.data q)).get (!p.key.1) =
      ((s.partner (.data q)).get (!p.key.1) ^^
        parityAt q ((hits p.key.2 p.atData p.key.1 es gs).map Prod.snd)) := by
  induction es generalizing s gs with
  | nil => simp [hits, replay, parityAt]
  | cons e es ih =>
    cases gs with
    | nil => simp [hits, replay, parityAt]
    | cons g gs =>
      rw [List.zipWith_cons_cons, replay_head, ih, push_partner]
      cases e with
      | flag f => simp [Piece.pin, hits]
      | data i =>
        cases ha : p.atData i with
        | none => simp [Piece.pin, hits, ha]
        | some r =>
          cases hg : g.tgt.get (!p.key.1) <;>
            simp [Piece.pin, hits, ha, basis, hg, parity_cons]

private theorem primary_slot (p : Piece) (hp : p.legal) (q : Sharp.Point) (i : Sharp.Slot)
    (hi : p.atData i = some q) :
    parityAt q p.primary = (p.run.data p.key.1).atSlot i := by
  have hc : p.primary.count q =
      Sharp.slots.countP (fun j => decide (j = i) && (p.run.data p.key.1).atSlot i) := by
    rw [Piece.primary, List.count_filterMap]
    apply List.countP_congr
    intro j _
    rw [beq_iff_eq]
    by_cases hj : j = i
    · subst j
      simp [hi]
    · have off : p.atData j ≠ some q := fun h => hj (hp.1 j i q h hi)
      split <;> simp_all
  rw [parityAt, hc]
  generalize (p.run.data p.key.1).atSlot i = b
  cases i <;> cases b <;> decide

private theorem pin_data (p : Piece) (q : Sharp.Point) (i : Sharp.Slot) :
    p.pin (.data i) = .data q ↔ p.atData i = some q := by
  cases h : p.atData i <;> simp [Piece.pin, h]

private theorem primary_data (p : Piece) (hp : p.legal) (s : State) (hs : p.prepared s)
    (q : Sharp.Point) :
    ((replay basis s p.pulses).partner (.data q)).get p.key.1 =
      ((s.partner (.data q)).get p.key.1 ^^ parityAt q p.primary) := by
  by_cases hit : Sharp.slots.any (fun i => p.atData i == some q) = true
  · obtain ⟨i, _, hi'⟩ := List.any_eq_true.mp hit
    have hi : p.atData i = some q := eq_of_beq hi'
    have pin : ∀ e ∈ p.es, p.pin e = .data q ↔ e = .data i := by
      intro e _
      cases e with
      | flag f => simp [Piece.pin]
      | data j =>
        rw [pin_data, Target.data.injEq]
        exact ⟨fun h => hp.1 j i q h hi, fun h => h.symm ▸ hi⟩
    rw [wire_active p s hs _ _ pin, primary_slot p hp q i hi, data_active, Active.data_at]
    rfl
  · have absent (i : Sharp.Slot) : p.atData i ≠ some q := by
      intro hi
      exact hit (List.any_eq_true.mpr ⟨i, by cases i <;> decide, beq_iff_eq.mpr hi⟩)
    have miss : ∀ e ∈ p.es, p.pin e ≠ .data q := by
      intro e _
      cases e with
      | flag f => simp [Piece.pin]
      | data j => exact fun h => absent j ((pin_data p q j).mp h)
    have off : q ∉ p.primary := by
      intro h
      obtain ⟨j, _, hj⟩ := List.mem_filterMap.mp h
      split at hj
      · exact absent j hj
      · contradiction
    rw [wire_miss p s _ miss, parityAt, List.count_eq_zero_of_not_mem off]
    simp

/-- A row of CNOTs changes a physical data component by precisely the
parity of its recorded changes, including passive partner faults. -/
theorem piece_data (p : Piece) (hp : p.legal) (s : State) (hs : p.prepared s)
    (q : Sharp.Point) (b : Bool) :
    ((replay basis s p.pulses).partner (.data q)).get b =
      ((s.partner (.data q)).get b ^^ parityAt q (p.changes b)) := by
  unfold Piece.changes
  split
  · next h => subst b; exact primary_data p hp s hs q
  · next h =>
      have hb : b = !p.key.1 := by cases b <;> cases hk : p.key.1 <;> simp_all
      rw [hb]
      exact secondary_data p s q p.es p.run.gates

#print axioms piece_data
end TwoFlag.Chain.Clifford
