import Decision

/-! The CSS row space on every triangular patch. A coefficient function
supported on the actual checks describes their binary sum. The virtual
square phases of two odd closed words cancel in their difference. -/
namespace TwoFlag.Chain

/-- A sum of actual check rows, evaluated on the physical data sites. -/
def stabilizer (L : Nat) (ys : Points) : Prop :=
  ∃ f : Sharp.Face → Int, (∀ F, ¬Sharp.actual L 0 F → f F = 0) ∧
    ∀ p, Sharp.physical L 0 p → Sharp.value f p % 2 = if p ∈ ys then 1 else 0

private theorem parity_on_support (f : Sharp.Face → Int) (ys : Points)
    (on : ∀ p ∈ ys, Sharp.value f p % 2 = 1) :
    Sharp.dot f ys % 2 = (ys.length : Int) % 2 := by
  induction ys with
  | nil => rfl
  | cons p ps ih =>
    have hp := on p (by simp)
    have hs := ih (fun q hq => on q (List.mem_cons_of_mem _ hq))
    rw [Sharp.dot, List.length_cons]
    omega

private theorem odd_closed_exists (L : Nat) : ∃ xs, Sharp.logical L 0 xs := by
  have hw : costs (fun _ => 0) L (dist L) := by
    cases L with
    | zero => exact (distance_three _).1
    | succ l => exact attained _ rfl _ (by omega)
  obtain ⟨xs, _, h, _⟩ := hw
  exact ⟨xs, h⟩

open SpinRecovery

private def sumCoefficients (L : Nat) (a b : Points) : Sharp.Face → Int
  | .sq i j => (squarePhase L a i j ^^ squarePhase L b i j).toInt
  | .oct i j => (x L a i j ^^ x L b i j).toInt

private theorem sum_supported (L : Nat) (a b : Points) (F : Sharp.Face)
    (absent : ¬Sharp.actual L 0 F) : sumCoefficients L a b F = 0 := by
  cases F with
  | sq i j =>
    change ¬(0 ≤ i ∧ 0 ≤ j ∧ i+j ≤ L) at absent
    simp [sumCoefficients, squarePhase, absent]
  | oct i j =>
    have virt : ¬Recovery.actual L i j := by
      unfold Recovery.actual
      simp only [Sharp.actual] at absent
      omega
    simp [sumCoefficients, x, Recovery.virtual_zero L _ i j virt]

private theorem sum_phase (L : Nat) (a b : Points) (p : Sharp.Point) :
    Sharp.value (sumCoefficients L a b) p % 2 =
      (phase (x L a) (squarePhase L a) p ^^ phase (x L b) (squarePhase L b) p).toInt := by
  have xor_sum : ∀ i j k u v w : Bool,
      ((i ^^ u).toInt + ((j ^^ v).toInt + (k ^^ w).toInt)) % 2 =
        ((i ^^ j ^^ k) ^^ (u ^^ v ^^ w)).toInt := by decide
  rcases p with ⟨i,j,k⟩
  cases k <;> simp only [Sharp.value, sumCoefficients, phase, input, output, plug, xor_sum]

/-- A zero-syndrome support represents a stabilizer exactly at even weight.
The no-octagon patch L = 0 is included. -/
theorem stabilizer_iff {L : Nat} {ys : Points} (h : closedSupport L ys) :
    stabilizer L ys ↔ ys.length % 2 = 0 := by
  obtain ⟨nd, phys, closed⟩ := h
  constructor
  · rintro ⟨f, support, eval⟩
    apply Classical.byContradiction
    intro odd
    have log : Sharp.logical L 0 ys := ⟨nd, phys, by omega, closed⟩
    have hz := closedDot log f support
    have hs := parity_on_support f ys (by
      intro p hp
      rw [eval p (phys p hp), if_pos hp])
    omega
  · intro even
    obtain ⟨xs, odd⟩ := odd_closed_exists L
    have other := flip_logical odd nd phys even closed
    refine ⟨sumCoefficients L xs (flip xs ys), sum_supported _ _ _, ?_⟩
    intro p hp
    have hL : 0 ≤ (L : Int) := by omega
    rw [sum_phase, ← readSite hL odd p hp, ← readSite hL other p hp]
    simp only [marked, flip_bit xs nd]
    by_cases hy : p ∈ ys <;> by_cases hx : p ∈ xs <;> simp [hy, hx]

#print axioms stabilizer_iff
end TwoFlag.Chain
