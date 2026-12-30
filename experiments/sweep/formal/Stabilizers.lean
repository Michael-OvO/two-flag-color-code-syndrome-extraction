import Raw

/-! Every actual check is an even physical support with zero syndrome.
Pair with an arbitrary integer combination of checks. Only the two
single incidences of a truncated octagon need any boundary reasoning. -/
namespace TwoFlag.Chain
open Sharp Sharp.Face

/-- Exactly the full blocks have weight eight. -/
def checkWeight (L : Nat) : Sharp.Face → Nat
  | sq _ _ => 4
  | oct a b => if 0 ≤ a ∧ 0 ≤ b ∧ a+b < L then 8 else 4

private theorem check_data {L : Nat} {F : Sharp.Face} (hF : actual L 0 F) :
    (checkPoints L F).Nodup ∧ (checkPoints L F).length = checkWeight L F ∧
      ∀ f : Sharp.Face → Int, (∀ G, ¬actual L 0 G → f G = 0) →
        dot f (checkPoints L F) % 2 = 0 := by
  cases F with
  | sq i j =>
    simp [checkPoints, Sharp.square, checkWeight]
    intro f _
    simp [dot,value]
    omega
  | oct a b =>
    simp only [actual] at hF
    rcases hF with ⟨ha,hb,hl⟩ | ⟨rfl,ha,_,ho⟩ | ⟨rfl,hb,_,he⟩
    · have ha' : a ≠ -1 := by omega
      have hb' : b ≠ -1 := by omega
      by_cases h : a+b < (L : Int)
      · simp [checkPoints,slots,kept,atOct,checkWeight,ha',hb',ha,hb,h]
        refine ⟨by omega,?_⟩
        intro f _
        simp [dot,value]
        omega
      · simp [checkPoints,slots,kept,atOct,checkWeight,ha',hb',h]
        intro f hf
        have hs := hf (sq (a+1) b) (by simp [actual]; omega)
        have ht := hf (sq a (b+1)) (by simp [actual]; omega)
        simp [dot,value,hs,ht]
        omega
    · simp [checkPoints,slots,kept,atOct,checkWeight]
      refine ⟨by omega,?_⟩
      intro f hf
      have hs := hf (oct (a-1) (-1)) (by simp [actual]; omega)
      have ht := hf (oct (a+1) (-1)) (by simp [actual]; omega)
      simp [dot,value,hs,ht]
      omega
    · have hb' : b ≠ -1 := by omega
      simp [checkPoints,slots,kept,atOct,checkWeight,hb']
      refine ⟨by omega,?_⟩
      intro f hf
      have hs := hf (oct (-1) (b-1)) (by simp [actual]; omega)
      have ht := hf (oct (-1) (b+1)) (by simp [actual]; omega)
      simp [dot,value,hs,ht]
      omega

theorem check_weight {L : Nat} {F : Sharp.Face} (hF : Sharp.actual L 0 F) :
    (Sharp.checkPoints L F).length = checkWeight L F :=
  (check_data hF).2.1

theorem check_size {L : Nat} {F : Sharp.Face} (hF : Sharp.actual L 0 F) :
    (Sharp.checkPoints L F).length = 4 ∨ (Sharp.checkPoints L F).length = 8 := by
  rw [check_weight hF]
  cases F <;> simp [checkWeight] <;> omega

theorem check_dot {L : Nat} {F : Sharp.Face} (hF : Sharp.actual L 0 F)
    (f : Sharp.Face → Int) (hf : ∀ G, ¬Sharp.actual L 0 G → f G = 0) :
    Sharp.dot f (Sharp.checkPoints L F) % 2 = 0 :=
  (check_data hF).2.2 f hf

theorem check_closed {L : Nat} {F : Sharp.Face} (hF : Sharp.actual L 0 F) :
    (Sharp.checkPoints L F).Nodup ∧
    (∀ p ∈ Sharp.checkPoints L F, Sharp.physical L 0 p) ∧
    (Sharp.checkPoints L F).length % 2 = 0 ∧
    ∀ G, Sharp.actual L 0 G →
      Sharp.dot (Sharp.unit G) (Sharp.checkPoints L F) % 2 = 0 := by
  refine ⟨(check_data hF).1, fun _ hp => ((actual_incidence hF).mp hp).1, ?_, ?_⟩
  · have := check_size hF
    omega
  · intro G hG
    apply check_dot hF
    intro H hH
    have hne : G ≠ H := fun he => hH (he ▸ hG)
    simp [Sharp.unit,hne]

end TwoFlag.Chain
