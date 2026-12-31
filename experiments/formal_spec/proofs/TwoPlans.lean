import Spec

/-! The two schedules used in the switching example and its extension
to arbitrary round sequences. A is first and B is second. -/
set_option autoImplicit false
namespace Spec

def first : Schedule := ⟨2, [.f 0,.d 0,.d 3,.d 4,.f 0,.f 1,.d 1,.d 5,.d 2,.d 6,.f 1,.d 7], by decide⟩
def second : Schedule := ⟨2, [.f 0,.d 1,.d 2,.d 3,.f 0,.f 1,.d 0,.d 5,.d 4,.d 6,.f 1,.d 7], by decide⟩

def twoRounds : Plan := ⟨fun r _ _ _ => if r = 0 then first else second, fun g => g.face.qubits, fun _ => List.Perm.refl _⟩

end Spec
