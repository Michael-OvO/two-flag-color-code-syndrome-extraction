import CompactCases

/-! Parity bridge for the reduced set of local tests. -/
namespace TwoFlag.Chain.Examples

def targetWeight (f : Target → Bool) : Int :=
  bit (f (.data .v0)) + bit (f (.data .v1)) +
  bit (f (.data .v2)) + bit (f (.data .v3)) +
  bit (f (.data .v4)) + bit (f (.data .v5)) +
  bit (f (.data .v6)) + bit (f (.data .v7)) +
  bit (f (.flag false)) + bit (f (.flag true))

/-- An active event toggles exactly one of the ten target bits, including
the two flag outputs. Either sign of a toggle is one modulo two. -/
private theorem pushParity (u : Bool) (e : Target) (f : Target → Bool) :
    (targetWeight (fun t => (u && decide (e = t)) ^^ f t) -
      (bit u + targetWeight f)) % 2 = 0 := by
  have h := (by decide : ∀ a b : Bool, (bit (a ^^ b) - bit a - bit b) % 2 = 0) u (f e)
  cases e with
  | data i => cases i <;> simp [targetWeight] <;> omega
  | flag j => cases j <;> simp [targetWeight] <;> omega

/-- The cumulative ancilla-on count and final target weight agree modulo
two. This induction does not need a valid layout, only equal lengths. -/
theorem scanParity (es : List Target) (bs : List Bool) (a : Bool)
    (hw : bs.length = es.length) :
    (targetWeight (Gadget.scan es bs a) -
      runDist bs (List.replicate bs.length false) a false) % 2 = 0 := by
  induction es generalizing bs a with
  | nil =>
    cases bs with
    | nil => rfl
    | cons => simp at hw
  | cons e es ih =>
    cases bs with
    | nil => simp at hw
    | cons b bs =>
      have h := ih bs (a ^^ b) (by simpa using hw)
      have h' := pushParity (a ^^ b) e (Gadget.scan es bs (a ^^ b))
      have he : Gadget.scan (e :: es) (b :: bs) a =
          fun t => ((a ^^ b) && decide (e = t)) ^^ Gadget.scan es bs (a ^^ b) t := by
        funext t
        rfl
      rw [he,List.length_cons,List.replicate_succ,runDist]
      simp only [Bool.xor_false]
      omega

private theorem orientWeight (r : Nat) (v : Mask) :
    (orient r v).weight = v.weight := by
  unfold orient
  split
  · rfl
  · simp only [Mask.swap,Mask.weight]
    omega

theorem scoreParity {S : Gadget} {bs : List Bool} (hw : bs.length = S.events.length)
    (r : Nat) (n : Bool) (i : Slot) :
    (score (orient r (S.mask bs)) n i - S.toll bs) % 2 =
      (runDist bs (List.replicate 12 false) false false - Gadget.flips bs) % 2 := by
  have h := scanParity S.events bs false hw
  rw [hw,S.width] at h
  change ((S.mask bs).weight + bit (S.residual bs false) + bit (S.residual bs true) -
    runDist bs (List.replicate 12 false) false false) % 2 = 0 at h
  unfold score Gadget.toll
  rw [orientWeight]
  omega

/-- On an even difference, a one-unit slack in either signed score bound
cannot be used. -/
theorem exactSlack {S : Gadget} {r : Nat} {last : Bool} {bs : List Bool}
    (hw : bs.length = S.events.length)
    (he : (runDist bs (List.replicate 12 false) false false - Gadget.flips bs) % 2 = 0)
    (good : Pays (orient r (S.mask bs)) (S.toll bs + 1) last) :
    Pays (orient r (S.mask bs)) (S.toll bs) last := by
  intro n hn i
  have h := (scoreParity (S := S) hw r n i).trans he
  have h' := good n hn i
  omega

end TwoFlag.Chain.Examples
