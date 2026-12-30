import Compact21
import CensusCore

/-! Twenty-one selections are simulated together. A 210-bit word has
one 21-bit segment per target. Each of the twelve events XORs its
precomputed column of ancilla levels into its target's segment. -/
namespace TwoFlag.Chain.Census
open Examples

/-- Data slots 0 through 7, then the false and true flags. -/
def bucket : Target → Nat
  | .data i => number i
  | .flag b => if b then 9 else 8

/-- Event order along the list, selection index along the bits.
The finite identity level_table below verifies all 12 × 21 entries. -/
def levelWords : List Nat :=
  [0, 0, 2064384, 2096128, 2097024, 524256, 237560, 101884, 99774, 1098926, 1364107, 1364107]

def packTrails : List Target → List Nat → Nat
  | e :: es, w :: ws => (w <<< (21 * bucket e)) ^^^ packTrails es ws
  | _, _ => 0

def allTraces (S : Gadget) : Nat := packTrails S.events levelWords

def tracesOf (packet : Nat) (t : Target) : Nat :=
  (packet >>> (21 * bucket t)) &&& ((1 <<< 21) - 1)

def traces (S : Gadget) (t : Target) : Nat := tracesOf (allTraces S) t

private def levels : List Bool → Bool → List Bool
  | [], _ => []
  | b :: bs, a => (a ^^ b) :: levels bs (a ^^ b)

private theorem level_table : ∀ j : Fin 21,
    final21[j.val]?.map (fun bs => levels bs false) =
      some (levelWords.map (fun w => w.testBit j.val)) := by decide +kernel

private theorem bounded : ∀ w ∈ levelWords, w < 2^21 := by decide

private theorem bucket_inj {e t : Target} (he : bucket e = bucket t) : e = t := by
  let inv (n : Nat) : Target :=
    if n < 8 then .data (vertex n) else .flag (decide (n = 9))
  have h (x : Target) : inv (bucket x) = x := by
    cases x with
    | data i => simp [inv,bucket,number_lt i,vertex_number]
    | flag b => cases b <;> rfl
  simpa only [h] using congrArg inv he

private theorem insert_bit (w : Nat) (hw : w < 2^21) (e t : Target) (j : Nat)
    (hj : j < 21) : (w <<< (21 * bucket e)).testBit (21 * bucket t + j) =
      (w.testBit j && decide (e = t)) := by
  rw [Nat.testBit_shiftLeft]
  by_cases h : e = t
  · subst e
    simp
  have he : bucket e ≠ bucket t := fun eq => h (bucket_inj eq)
  by_cases hi : bucket t < bucket e
  · have hn : ¬(21 * bucket t + j ≥ 21 * bucket e) := by omega
    simp [h,hn]
  · have hl : 21 ≤ 21 * bucket t + j - 21 * bucket e := by omega
    have hx : w < 2^(21 * bucket t + j - 21 * bucket e) :=
      Nat.lt_of_lt_of_le hw (Nat.pow_le_pow_right (by decide) hl)
    simp [h,Nat.testBit_lt_two_pow hx]

private def targetFold : List Target → List Bool → Target → Bool
  | e :: es, b :: bs, t => (b && decide (e = t)) ^^ targetFold es bs t
  | _, _, _ => false

private theorem packed_bit (es : List Target) (ws : List Nat) (t : Target)
    (j : Nat) (hj : j < 21) (hw : ∀ w ∈ ws, w < 2^21) :
    (packTrails es ws).testBit (21 * bucket t + j) =
      targetFold es (ws.map (fun w => w.testBit j)) t := by
  induction es generalizing ws with
  | nil => cases ws <;> simp [packTrails,targetFold]
  | cons e es ih =>
    cases ws with
    | nil => simp [packTrails,targetFold]
    | cons w ws =>
      rw [packTrails,Nat.testBit_xor,insert_bit w (hw w (by simp)) e t j hj,
          ih ws (fun x h => hw x (by simp [h]))]
      rfl

private theorem fold_scan (es : List Target) (bs : List Bool) (a : Bool) (t : Target) :
    targetFold es (levels bs a) t = Gadget.scan es bs a t := by
  induction es generalizing bs a with
  | nil => rfl
  | cons e es ih =>
    cases bs with
    | nil => rfl
    | cons b bs => simp only [levels,targetFold,Gadget.scan,ih]

theorem traces_bit (S : Gadget) (t : Target) (j : Nat) (bs : List Bool)
    (h : Examples.final21[j]? = some bs) :
    (traces S t).testBit j = Gadget.scan S.events bs false t := by
  have hj : j < 21 := by
    obtain ⟨hj,_⟩ := List.getElem?_eq_some_iff.mp h
    rwa [final21_size] at hj
  have ht := level_table ⟨j,hj⟩
  change final21[j]?.map (fun xs => levels xs false) =
    some (levelWords.map (fun w => w.testBit j)) at ht
  rw [h,Option.map_some] at ht
  unfold traces tracesOf allTraces
  rw [Nat.testBit_and,Nat.testBit_shiftRight,packed_bit _ _ _ _ hj bounded,
      ← Option.some.inj ht,fold_scan]
  rw [Nat.shiftLeft_eq,Nat.one_mul,Nat.testBit_two_pow_sub_one,decide_eq_true hj,Bool.and_true]

end TwoFlag.Chain.Census
