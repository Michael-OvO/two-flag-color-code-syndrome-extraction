import PauliRows

/-! Enumerating all data CNOT addresses of a Pauli run. -/
namespace TwoFlag.Chain.Clifford

def addresses (F : Sharp.Face) (atData : Sharp.Slot → Option Sharp.Point)
    (es : List Target) : List Hit :=
  es.filterMap (fun e => match e with
    | .data i => (atData i).map (fun p => (F,p))
    | .flag _ => none)

theorem wide_addresses (S : Gadget) {L a b : Nat} (h : a+b < L) :
    (addresses (.oct a b) (fun i => some (Sharp.atOct a b i)) S.events).Perm
      ((Sharp.checkPoints L (.oct a b)).map fun p => (Sharp.Face.oct a b,p)) := by
  have he : Sharp.checkPoints L (.oct a b) = Sharp.slots.map (Sharp.atOct a b) := by
    have hl : (a : Int) + b < L := by omega
    have ha : (a : Int) ≠ -1 := by omega
    have hb : (b : Int) ≠ -1 := by omega
    simp [Sharp.checkPoints,Sharp.kept,ha,hb,hl,Sharp.slots]
  rw [he]
  unfold addresses
  exact S.layout.filterMap _

theorem small_addresses (F : Sharp.Face) (ps : Points) (h : ps.length = 4) :
    (addresses F (fun i => ps[slot4 i]?) six).Perm (ps.map fun p => (F,p)) := by
  match ps with
  | [a,b,c,d] => exact List.Perm.refl _
  | [] | [_] | [_,_] | [_,_,_] | _::_::_::_::_::_ => simp at h

end TwoFlag.Chain.Clifford
