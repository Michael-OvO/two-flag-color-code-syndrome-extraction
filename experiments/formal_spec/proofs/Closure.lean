import Errors

/-! Few faults in several rounds: the kernel adds the possible errors of the rounds. -/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Mask)

def closed (last : Bool) (n m : Nat) : Bool :=
  let A := allMasks.filter (fine last n)
  let B := allMasks.filter (fine last m)
  A.all fun u => B.all fun v => fine last (n+m) (plus u v)

set_option maxRecDepth 100000 in
theorem closed_small : ∀ last, ∀ x ∈ [(0,0),(0,1),(0,2),(0,3),(1,1),(1,2)], closed last x.1 x.2 = true := by decide +kernel

theorem plus_comm (u v : Mask) : plus u v = plus v u := by simp only [plus, Bool.xor_comm]

end Spec
