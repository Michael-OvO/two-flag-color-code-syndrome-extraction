import Orbits
import Census
namespace TwoFlag.Chain.Census


theorem profile_orbits :
    (representatives 1).length = 397440 ∧
    (representatives 2).length = 8832 ∧
    (representatives 3).length = 7296 := by
  have p := profiles
  have h₁ := representatives_length 1
  have h₂ := representatives_length 2
  have h₃ := representatives_length 3
  omega

theorem universal_orbits :
    ∃ ss : List Gadget, ss.Nodup ∧ ss.length = 7296 ∧
      ∀ S : Gadget, (Examples.admissible S = true ∧
        ∀ (L : Nat) (o : FourOrder L) (inputs : Bool), validAt S o inputs) ↔
        ∃ T ∈ ss, S = T ∨ S = rev T := by
  refine ⟨representatives 3, representatives_nodup 3, profile_orbits.2.2, fun S => ?_⟩
  exact (mem_good S).symm.trans (orbit_mem 3 S)

end TwoFlag.Chain.Census
