import CensusCore
import AuditComplete

/-! Each bit of a word is one time-order permutation. All orders in a
lane permute the same eight bits, so their Hamming weight is shared. -/
namespace TwoFlag.Chain.Census

open Examples

abbrev Lane := Vertex → Nat

def sample (m : Lane) (k : Nat) : Mask := makeMask (fun i => (m i).testBit k)

def allBits : Nat := (1 <<< 40320) - 1

theorem allBits_bit {k : Nat} (hk : k < 40320) : allBits.testBit k = true := by
  have h (n : Nat) : ((1 <<< n : Nat)-1).testBit k = decide (k<n) := by
    rw [Nat.shiftLeft_eq,Nat.one_mul,Nat.testBit_two_pow_sub_one]
  exact (h 40320).trans (decide_eq_true hk)

def fees (L : Nat) (v : Mask) (c : Int) : Bool :=
  if 4 ≤ c then true else
  checkGroup v c true &&
    (L == 1 || (checkGroup v c false && checkGroup v.swap c true &&
      (L == 2 || checkGroup v.swap c false)))

theorem fees_accept (L : Nat) (S : Gadget) (bs : List Bool) :
    fees L (S.mask bs) (S.toll bs) = accept L S bs := rfl

/-- p is the number of ones among the three fixed slots. The five
possible fourth slots have w-p ones in total. -/
def passCount (p w c : Int) : Bool :=
  let base := 2*p - w
  decide (-c ≤ base + 2 * (if w-p = 5 then 1 else 0) ∧
    base + 2 * (if 0 < w-p then 1 else 0) ≤ c)

def keepWord (ok : Bool) (x : Nat) : Nat := if ok then x else 0

/-- A bitwise full adder gives the two digits for the number of active
base slots. Decode only the counts allowed at this weight and price. -/
def laneGroup (a b d : Nat) (w c : Int) : Nat :=
  let ab := a ^^^ b
  let lo := ab ^^^ d
  let hi := (a &&& b) ||| (ab &&& d)
  keepWord (passCount 0 w c) (allBits ^^^ (lo ||| hi)) |||
  keepWord (passCount 1 w c) (lo &&& (allBits ^^^ hi)) |||
  keepWord (passCount 2 w c) (hi &&& (allBits ^^^ lo)) |||
  keepWord (passCount 3 w c) (lo &&& hi)

def laneFees (L : Nat) (m : Lane) (w c : Int) : Nat :=
  if 4 ≤ c then allBits else
  let a := laneGroup (m .v3) (m .v5) (m .v7) w c
  if L == 1 then a else
  let b := a &&& laneGroup (m .v3) (m .v5) (m .v6) w c &&&
    laneGroup (m .v2) (m .v4) (m .v6) w c
  if L == 2 then b else b &&& laneGroup (m .v2) (m .v4) (m .v7) w c

private theorem keep_bit (b : Bool) (x k : Nat) :
    (keepWord b x).testBit k = (b && x.testBit k) := by
  cases b <;> simp [keepWord]

theorem laneGroup_bit {k : Nat} (hk : k < 40320) (a b d : Nat) (w c : Int) :
    (laneGroup a b d w c).testBit k =
      passCount (bit (a.testBit k) + bit (b.testBit k) + bit (d.testBit k)) w c := by
  simp only [laneGroup,keep_bit,Nat.testBit_or,Nat.testBit_and,Nat.testBit_xor,
             allBits_bit hk]
  cases a.testBit k <;> cases b.testBit k <;> cases d.testBit k <;> simp [bit] <;> rfl

private theorem extremes : ∀ a b c d e : Bool,
    let s := bit a + bit b + bit c + bit d + bit e
    bit (a && b && c && d && e) = (if s = 5 then 1 else 0) ∧
    bit (a || b || c || d || e) = (if 0 < s then 1 else 0) := by decide

private theorem group_count (v : Mask) (w c : Int) (n : Bool) (hw : v.weight = w) :
    checkGroup v c n =
      passCount (bit v.v3 + bit v.v5 + bit (if n then v.v7 else v.v6)) w c := by
  have e := extremes v.v0 v.v1 v.v2 v.v4 (extra v n .last)
  have hs : w - (bit v.v3 + bit v.v5 + bit (if n then v.v7 else v.v6)) =
      bit v.v0 + bit v.v1 + bit v.v2 + bit v.v4 + bit (extra v n .last) := by
    cases n <;> simp [extra,Mask.weight] at hw ⊢ <;> omega
  simp only [checkGroup,lower,upper,passCount,hw,hs,e.1,e.2]

theorem fees_bit {k : Nat} (hk : k < 40320) (L : Nat) (m : Lane) (w c : Int)
    (hw : (sample m k).weight = w) :
    (laneFees L m w c).testBit k = fees L (sample m k) c := by
  have hs : (sample m k).swap.weight = w := by
    simp only [Mask.swap,Mask.weight] at hw ⊢
    omega
  by_cases hc : 4 ≤ c
  · simp only [laneFees,fees,if_pos hc,allBits_bit hk]
  simp only [fees,laneFees,if_neg hc,group_count _ w c _ hw,group_count _ w c _ hs]
  by_cases h1 : (L == 1) = true
  · simp [h1,laneGroup_bit hk,sample,makeMask]
  by_cases h2 : (L == 2) = true
  · simp [h1,h2,laneGroup_bit hk,sample,makeMask,Mask.swap,Nat.testBit_and,Bool.and_assoc]
  · simp [h1,h2,laneGroup_bit hk,sample,makeMask,Mask.swap,Nat.testBit_and,Bool.and_assoc]

end TwoFlag.Chain.Census
