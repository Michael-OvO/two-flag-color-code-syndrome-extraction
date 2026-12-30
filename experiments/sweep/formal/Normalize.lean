/-
  Reduce arbitrary active projected CNOT faults to a suffix selection
  and ordinary data flips. The induction charges a single pending ancilla
  discrepancy. It works for arbitrary targets, even repeated targets.
-/
import Active

namespace TwoFlag.Chain

namespace Active

private def gap (u v : Target → Bool) : Int :=
  bit (u (.data .v0) ^^ v (.data .v0)) + bit (u (.data .v1) ^^ v (.data .v1)) +
  bit (u (.data .v2) ^^ v (.data .v2)) + bit (u (.data .v3) ^^ v (.data .v3)) +
  bit (u (.data .v4) ^^ v (.data .v4)) + bit (u (.data .v5) ^^ v (.data .v5)) +
  bit (u (.data .v6) ^^ v (.data .v6)) + bit (u (.data .v7) ^^ v (.data .v7)) +
  bit (u (.flag false) ^^ v (.flag false)) + bit (u (.flag true) ^^ v (.flag true))

private def front (e : Target) (x : Bool) (u : Target → Bool) (t : Target) : Bool :=
  (x && decide (e = t)) ^^ u t

private theorem gap_front (e : Target) (x y : Bool) (u v : Target → Bool) :
    gap (front e x u) (front e y v) ≤ gap u v + bit (x ^^ y) := by
  have he : bit ((x ^^ u e) ^^ (y ^^ v e)) ≤ bit (u e ^^ v e) + bit (x ^^ y) :=
    (by decide : ∀ a b c d : Bool,
      bit ((a ^^ c) ^^ (b ^^ d)) ≤ bit (c ^^ d) + bit (a ^^ b)) _ _ _ _
  cases e with
  | data i => cases i <;> simp [gap, front] at he ⊢ <;> omega
  | flag f => cases f <;> simp [gap, front] at he ⊢ <;> omega

/-- Real and virtual ancilla levels before the next event are a and v.
A simultaneous ancilla and target error is one pre-event virtual toggle.
An existing ancilla discrepancy can cancel this toggle. -/
def steer (a v : Bool) (g : Gate) : Bool := (a ^^ v) ^^ (g.anc && g.tgt)

/-- The current toggle, the target discrepancy, and the remaining
ancilla discrepancy are paid by the incoming discrepancy and this gate. -/
private theorem gate_step (a v : Bool) (g : Gate) :
    let b := steer a v g
    bit b + bit ((a ^^ g.tgt) ^^ (v ^^ b)) + bit ((a ^^ g.anc) ^^ (v ^^ b)) ≤
      bit (a ^^ v) + gateScore g := by
  cases g with
  | mk r s => cases a <;> cases v <;> cases r <;> cases s <;> decide

def switches : List Gate → Bool → Bool → List Bool
  | [], _, _ => []
  | g :: gs, a, v =>
    let b := steer a v g
    b :: switches gs (a ^^ g.anc) (v ^^ b)

theorem switch_count (gs : List Gate) (a v : Bool) :
    (switches gs a v).length = gs.length := by
  induction gs generalizing a v with
  | nil => rfl
  | cons g gs ih => simp [switches, ih]

private theorem gate_bound {es : List Target} {gs : List Gate} (len : gs.length = es.length)
    (a v : Bool) :
    let bs := switches gs a v
    Gadget.flips bs + gap (gateFeed es gs a) (Gadget.scan es bs v) ≤
      bit (a ^^ v) + (gs.map gateScore).sum := by
  induction es generalizing gs a v with
  | nil =>
    cases gs with
    | nil => cases a <;> cases v <;> decide
    | cons => simp at len
  | cons e es ih =>
    cases gs with
    | nil => simp at len
    | cons g gs =>
      let b := steer a v g
      let bs := switches gs (a ^^ g.anc) (v ^^ b)
      let u := gateFeed es gs (a ^^ g.anc)
      let w := Gadget.scan es bs (v ^^ b)
      have tail : Gadget.flips bs + gap u w ≤ bit ((a ^^ g.anc) ^^ (v ^^ b)) +
          (gs.map gateScore).sum := ih (by simpa using len) _ _
      have head := gap_front e (a ^^ g.tgt) (v ^^ b) u w
      have localStep : bit b + bit ((a ^^ g.tgt) ^^ (v ^^ b)) +
          bit ((a ^^ g.anc) ^^ (v ^^ b)) ≤ bit (a ^^ v) + gateScore g := gate_step a v g
      change bit b + Gadget.flips bs + gap (front e (a ^^ g.tgt) u) (front e (v ^^ b) w) ≤
        bit (a ^^ v) + (gateScore g + (gs.map gateScore).sum)
      omega

/-- Executable normalization of a physical active fault pattern. -/
def normalized {es : List Target} (T : Active es) : List Bool :=
  switches T.gates T.prep false

theorem normalized_width {es : List Target} (T : Active es) :
    T.normalized.length = es.length :=
  (switch_count _ _ _).trans T.width

theorem normalized_price {es : List Target} (T : Active es) (hq : T.quiet) :
    toll es T.normalized + (mismatch T.data (switched es T.normalized)).weight ≤
      T.amount := by
  let u := gateFeed es T.gates T.prep
  let v := Gadget.scan es T.normalized false
  have flags (f : Bool) :
      bit (v (.flag f)) ≤ bit (u (.flag f) ^^ v (.flag f)) +
        bit (T.ready f) + bit (T.readout f) :=
    (by decide : ∀ x y r s : Bool, (x ^^ r ^^ s) = false →
      bit y ≤ bit (x ^^ y) + bit r + bit s) _ _ _ _ (hq f)
  have gates : Gadget.flips T.normalized + gap u v ≤
      bit (T.prep ^^ false) + (T.gates.map gateScore).sum := gate_bound T.width _ _
  have hg : gap u v = (mismatch T.data (switched es T.normalized)).weight +
      bit (u (.flag false) ^^ v (.flag false)) +
      bit (u (.flag true) ^^ v (.flag true)) := rfl
  rw [hg, Bool.xor_false] at gates
  have h0 := flags false
  have h1 := flags true
  unfold amount
  change Gadget.flips T.normalized + bit (v (.flag false)) + bit (v (.flag true)) +
    (mismatch T.data (switched es T.normalized)).weight ≤ _
  omega

end Active

theorem normalize_active {es : List Target} (T : Active es) (hq : T.quiet) :
    ∃ bs : List Bool, bs.length = es.length ∧
      toll es bs + (mismatch T.data (switched es bs)).weight ≤ T.amount :=
  ⟨T.normalized, T.normalized_width, T.normalized_price hq⟩

end TwoFlag.Chain
