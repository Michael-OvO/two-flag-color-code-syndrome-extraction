import Columns
namespace TwoFlag.Chain

/-! The criterion of the theorem as a test that can be run, and its value for Eq. (1) of the article. -/

def bools : List Bool := [false, true]
def slotList : List Slot := [.zero, .one, .two, .four, .last]
def allMasks : List Mask :=
  bools.flatMap fun a => bools.flatMap fun b => bools.flatMap fun c => bools.flatMap fun d =>
  bools.flatMap fun e => bools.flatMap fun f => bools.flatMap fun g => bools.map fun h => ⟨a,b,c,d,e,f,g,h⟩

theorem mem_bools (b : Bool) : b ∈ bools := by cases b <;> decide
theorem mem_slots (i : Slot) : i ∈ slotList := by cases i <;> simp [slotList]
theorem mem_masks (v : Mask) : v ∈ allMasks := by
  obtain ⟨a,b,c,d,e,f,g,h⟩ := v
  simp only [allMasks, List.mem_flatMap, List.mem_map]
  exact ⟨a, mem_bools a, b, mem_bools b, c, mem_bools c, d, mem_bools d,
         e, mem_bools e, f, mem_bools f, g, mem_bools g, h, mem_bools h, rfl⟩

def paysB (v : Mask) (cost : Int) (last : Bool) : Bool :=
  bools.all fun n => (last && !n) || slotList.all fun i =>
    decide (-cost ≤ score v n i) && decide (score v n i ≤ cost)

theorem paysB_iff (v : Mask) (c : Int) (last : Bool) : paysB v c last = true ↔ Pays v c last := by
  simp only [paysB, List.all_eq_true, Pays, Bool.or_eq_true, Bool.and_eq_true, decide_eq_true_eq]
  constructor
  · intro h n hn i
    rcases h n (mem_bools n) with ⟨a, b⟩ | h
    · rw [hn a] at b; exact absurd b (by decide)
    · exact h i (mem_slots i)
  · intro h n _
    by_cases hn : last = true → n = true
    · exact Or.inr fun i _ => h n hn i
    · left; cases last <;> cases n <;> simp_all

def check (L : Nat) (S : Gadget) : Bool :=
  (List.range L).all fun r => allMasks.all fun v => paysB v (kappa S (orient r v)) (boundary L r)

/-- the executable test is the criterion of the theorem -/
theorem check_iff (L : Nat) (S : Gadget) : check L S = true ↔ criterion L (kappa S) := by
  simp only [check, List.all_eq_true, List.mem_range, criterion, paysB_iff]
  exact ⟨fun h r hr v => h r hr v (mem_masks v), fun h r hr v _ => h r hr v⟩

/-- Eq. (1) of the article: P = 12DDD1DDDD2D, pi = (0,6,7,2,3,1,4,5). -/
def article : Gadget := ⟨[.flag false,.flag true,.data .v0,.data .v6,.data .v7,.flag false,
  .data .v2,.data .v3,.data .v1,.data .v4,.flag true,.data .v5], by decide⟩

set_option maxRecDepth 100000 in
theorem article_nine : check 3 article = true := by decide +kernel

end TwoFlag.Chain
