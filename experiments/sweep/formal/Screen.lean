import WordOrder
import Weight
import Lane
import Enumeration
import Transpose

/-! The bit with index k is the decision for permutation unrank k.
All lookup words are computed from the mixed-radix digits. -/
namespace TwoFlag.Chain.Census

private def pick (b : Bool) (m : Nat) := if b then m else 0

def pack (m : Mask) (i : Vertex) : Nat :=
  pick m.v0 (timeMap i .v0) ||| pick m.v1 (timeMap i .v1) |||
  pick m.v2 (timeMap i .v2) ||| pick m.v3 (timeMap i .v3) |||
  pick m.v4 (timeMap i .v4) ||| pick m.v5 (timeMap i .v5) |||
  pick m.v6 (timeMap i .v6) ||| pick m.v7 (timeMap i .v7)

private theorem pick_bit (b : Bool) (m k : Nat) :
    (pick b m).testBit k = (b && m.testBit k) := by
  cases b <;> simp [pick]

theorem sample_pack {k : Nat} (hk : k < 40320) (m : Mask) :
    sample (pack m) k = relabel (unrank k) m := by
  apply congrArg makeMask
  funext i
  simp only [pack, Nat.testBit_or, pick_bit, timeMap_bit _ _ hk]
  cases (unrank k).time i <;> simp [Mask.atSlot]

def rule (L : Nat) (m : Mask) (c : Int) : Nat := laneFees L (pack m) m.weight c

theorem rule_bit {k : Nat} (hk : k < 40320) (L : Nat) (m : Mask) (c : Int) :
    (rule L m c).testBit k = fees L (relabel (unrank k) m) c := by
  have hw : (sample (pack m) k).weight = m.weight := by
    rw [sample_pack hk, weight_relabel]
  rw [rule, fees_bit hk _ _ _ _ hw, sample_pack hk]

-- Force each Boolean index to a constructor. Equal masks at different
-- placements then share the same kernel reduction of the word formula.
private def dispatch (b : Bool) (f : Bool → Nat) := if b then f true else f false
private theorem dispatch_eq (b : Bool) (f : Bool → Nat) : dispatch b f = f b := by
  cases b <;> rfl

def table (L : Nat) (m : Mask) (c : Int) : Nat :=
  dispatch m.v0 fun a =>
  dispatch m.v1 fun b =>
  dispatch m.v2 fun d =>
  dispatch m.v3 fun e =>
  dispatch m.v4 fun f =>
  dispatch m.v5 fun g =>
  dispatch m.v6 fun h =>
  dispatch m.v7 fun i =>
  rule L ⟨a,b,d,e,f,g,h,i⟩ c

theorem table_eq (L : Nat) (m : Mask) (c : Int) :
    table L m c = rule L m c := by
  simp only [table, dispatch_eq]

def query (L : Nat) (m : Mask) (c : Int) : Nat :=
  if 4 ≤ c then allBits else
  if c = 3 then table L m 3 else
  if c = 2 then table L m 2 else
  if c = 1 then table L m 1 else table L m c

theorem query_eq (L : Nat) (m : Mask) (c : Int) :
    query L m c = rule L m c := by
  unfold query
  split
  · rename_i h; simp [rule,laneFees,h]
  · simp only [table_eq]; split <;> try subst c; rfl
    split <;> try subst c; rfl
    split <;> simp_all

open Examples

/-- Check the shortest windows at the two ends first. The second
component stores the number of toggles, before paying for the flags. -/
def plan : List (Nat × Int) :=
  [(0,1),(15,1),(1,1),(7,1),(3,1),
   (2,2),(19,2),(4,2),(13,2),(5,2),(17,2),(6,2),(9,2),(8,2),(11,2),(10,2),(16,2),
   (12,3),(14,3),(18,3),(20,3)]

def readMask (p j : Nat) : Mask :=
  makeMask fun i => (tracesOf p (.data i)).testBit j

def readCost (p j : Nat) (w : Int) : Int :=
  w + bit ((tracesOf p (.flag false)).testBit j) + bit ((tracesOf p (.flag true)).testBit j)

def lookup (L p : Nat) (x : Nat × Int) :=
  query L (readMask p x.1) (readCost p x.1 x.2)

def walk (f : (Nat × Int) → Nat) (a : Nat) : List (Nat × Int) → Nat
  | [] => a
  | i :: is => if a = 0 then 0 else walk f (a &&& f i) is

def screen (L : Nat) (S : Gadget) :=
  walk (lookup L (allTraces S)) allBits plan

private theorem incidence :
    (plan.all fun x => (final21[x.1]?.any fun bs => Gadget.flips bs == x.2)) = true ∧
    (final21.all fun bs => plan.any fun x => final21[x.1]? == some bs) = true := by
  decide +kernel

private theorem lookup_bit (L : Nat) (S : Gadget) {k : Nat} (hk : k < 40320)
    (x : Nat × Int) (bs : List Bool) (h : final21[x.1]? = some bs)
    (hw : Gadget.flips bs = x.2) :
    (lookup L (allTraces S) x).testBit k = accept L (rename (unrank k) S) bs := by
  have e (t : Target) := traces_bit S t x.1 bs h
  unfold traces at e
  have hm : readMask (allTraces S) x.1 = S.mask bs := by
    simp only [readMask, makeMask, e, Gadget.mask]
  have hc : readCost (allTraces S) x.1 x.2 = S.toll bs := by
    rw [readCost, e, e, ← hw]
    rfl
  rw [lookup, hm, hc, query_eq, rule_bit hk, ← fees_accept, rename_mask, rename_toll]

private theorem walk_bit (f : (Nat × Int) → Nat) (a k : Nat) (xs : List (Nat × Int)) :
    (walk f a xs).testBit k = (a.testBit k && xs.all (fun x => (f x).testBit k)) := by
  induction xs generalizing a with
  | nil => simp [walk]
  | cons x xs ih =>
    rw [walk]
    split
    · subst a; simp
    · rw [ih, Nat.testBit_and, List.all_cons, Bool.and_assoc]

theorem screen_bit (L : Nat) (S : Gadget) (k : Nat) (hk : k < 40320) :
    (screen L S).testBit k = compact21 L (rename (unrank k) S) := by
  rw [screen, walk_bit, allBits_bit hk, Bool.true_and, compact21, Bool.eq_iff_iff,
    List.all_eq_true, List.all_eq_true]
  have ok (x : Nat × Int) (hx : x ∈ plan) :
      ∃ bs, final21[x.1]? = some bs ∧ Gadget.flips bs = x.2 := by
    have r := List.all_eq_true.mp incidence.1 x hx
    cases h : final21[x.1]? with
    | none => rw [h] at r; contradiction
    | some bs =>
      rw [h] at r
      exact ⟨bs, rfl, eq_of_beq r⟩
  constructor
  · intro g bs hb
    obtain ⟨x, hx, same⟩ := List.any_eq_true.mp (List.all_eq_true.mp incidence.2 bs hb)
    obtain ⟨cs, hc, hw⟩ := ok x hx
    have eq : some cs = some bs := hc.symm.trans (eq_of_beq same)
    obtain rfl := Option.some.inj eq
    rw [← lookup_bit L S hk x cs hc hw]
    exact g x hx
  · intro g x hx
    obtain ⟨bs, h, hw⟩ := ok x hx
    rw [lookup_bit L S hk x bs h hw]
    exact g bs (List.mem_of_getElem? h)

theorem screen_tally (L : Nat) :
    (good L).length = (placements.map fun S => population (screen L S)).sum :=
  tally_eq L _ (screen_bit L)

end TwoFlag.Chain.Census
