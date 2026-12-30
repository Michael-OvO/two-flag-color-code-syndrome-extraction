import Spec

/-!
# At most one useful flag is not enough

A flag that sees no data coupling between its two couplings is useless.  If all flags but one are useless, two faults and
perhaps one flipped flag leave a critical pattern or all but a few of its qubits.  The check runs over all words that say, for
each coupling, whether it acts on `3,5,7`, on another corner, or on the useful flag.
-/
set_option autoImplicit false
namespace Spec

inductive Letter | b | o | f
  deriving DecidableEq

/-! ### The search over words -/

/-- numbers of `b` and `o`, parity of the number of `f` -/
def tally : List Letter → Nat × Nat × Bool
  | [] => (0, 0, false)
  | .b :: w => ((tally w).1 + 1, (tally w).2.1, (tally w).2.2)
  | .o :: w => ((tally w).1, (tally w).2.1 + 1, (tally w).2.2)
  | .f :: w => ((tally w).1, (tally w).2.1, !(tally w).2.2)

/-- the faults: just before and just after each coupling to a data qubit -/
def cuts : List Letter → List (Nat × Nat × Bool)
  | [] => []
  | .f :: w => cuts w
  | x :: w => tally (x :: w) :: tally w :: cuts w

/-- `n` faults that leave errors on `b` of the three and `o` of the five corners are too few for some critical pattern. -/
def low (n b o : Nat) : Bool :=
  (n + (3-b) + (o-1) + (1-o) ≤ 3) || (n + b + (4-o) + (o-4) ≤ 3)

def fails (w : List Letter) : Bool :=
  let cs := cuts w
  cs.any (fun s => low (1 + s.2.2.toNat) s.1 s.2.1) ||
    cs.any fun s => cs.any fun t => decide (t.1 ≤ s.1) && decide (t.2.1 ≤ s.2.1) &&
      low (2 + (s.2.2 ^^ t.2.2).toNat) (s.1 - t.1) (s.2.1 - t.2.1)

def words : Nat → Nat → Nat → Nat → List (List Letter)
  | 0, _, _, _ => [[]]
  | n+1, b, o, f => (if b = 0 then [] else (words n (b-1) o f).map (.b :: ·)) ++
      (if o = 0 then [] else (words n b (o-1) f).map (.o :: ·)) ++ (if f = 0 then [] else (words n b o (f-1)).map (.f :: ·))

theorem mem_words (w : List Letter) : w ∈ words w.length (w.count .b) (w.count .o) (w.count .f) := by
  induction w with
  | nil => simp [words]
  | cons x w ih => cases x <;> simp [words, ih]

set_option maxRecDepth 100000 in
theorem no_flag_fails : ∀ w ∈ words 8 3 5 0, fails w = true := by decide +kernel

set_option maxRecDepth 100000 in
theorem one_flag_fails : ∀ w ∈ words 10 3 5 2, fails w = true := by decide +kernel

end Spec
