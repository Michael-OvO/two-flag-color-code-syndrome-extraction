import Errors

/-!
# One fault without a flag

To change schedules from round to round one more property of the schedules with two flags is needed.  A single fault of a
schedule valid at `d = 7` that raises no flag never leaves an error with exactly one of the corners 0, 1, one of 2, 4, one
of 3, 5, and none or both of 6, 7.  The kernel checks this for every placement of the flags, with the words of
`../../sweep/formal/Screen.lean` for all 40,320 orders of the data at once.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask)
open TwoFlag.Chain.Census (pack sample screen placements relabel rename unrank allBits)

def splitWord (m : Mask) : Nat :=
  let p := pack m
  (p .v0 ^^^ p .v1) &&& (p .v2 ^^^ p .v4) &&& (p .v3 ^^^ p .v5) &&& (allBits ^^^ (p .v6 ^^^ p .v7))

theorem splitWord_bit {k : Nat} (hk : k < 40320) (m : Mask) : (splitWord m).testBit k = split (relabel (unrank k) m) := by
  rw [← TwoFlag.Chain.Census.sample_pack hk]
  simp only [splitWord, Nat.testBit_and, Nat.testBit_xor, TwoFlag.Chain.Census.allBits_bit hk, split, sample,
    TwoFlag.Chain.Census.makeMask, Bool.true_xor]

/-- the choice of the fault before coupling `j` -/
def hot (j : Nat) : List Bool := List.replicate j false ++ true :: List.replicate (11-j) false

def clean (P : TwoFlag.Chain.Gadget) : Bool := (List.range 12).all fun j =>
  P.toll (hot j) != 1 || screen 2 P &&& splitWord (P.mask (hot j)) == 0

set_option maxRecDepth 100000 in
set_option maxHeartbeats 30000000 in
theorem clean_all : placements.all clean = true := by decide +kernel

end Spec
