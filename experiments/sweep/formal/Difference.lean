/-
  Compare two collections of row outputs. The discrepancy is paid by
  ordinary point flips. Differences on overlapping rows cancel by XOR.
-/
import Effect

namespace TwoFlag.Chain

def flux : List Points → Sharp.Point → Bool
  | [], _ => false
  | q :: qs, p => decide (p ∈ q) ^^ flux qs p

def Diff (L : Nat) (us vs : List Points) (allowance : Int) : Prop :=
  ∃ zs : Points, zs.Nodup ∧ (∀ p ∈ zs, Sharp.physical L 0 p) ∧
    (zs.length : Int) ≤ allowance ∧
    ∀ p, decide (p ∈ zs) = (flux us p ^^ flux vs p)

theorem Diff.nil (L : Nat) : Diff L [] [] 0 :=
  ⟨[], by simp, by simp, by decide, fun _ => rfl⟩

theorem Diff.single {L : Nat} {u v ds : Points} {w : Int}
    (nd : ds.Nodup) (ph : ∀ p ∈ ds, Sharp.physical L 0 p) (bound : (ds.length : Int) ≤ w)
    (eq : ∀ p, decide (p ∈ ds) = (decide (p ∈ u) ^^ decide (p ∈ v))) :
    Diff L [u] [v] w :=
  ⟨ds, nd, ph, bound, fun p => by simpa [flux] using eq p⟩

private theorem append_flux (us vs : List Points) (p : Sharp.Point) :
    flux (us ++ vs) p = (flux us p ^^ flux vs p) := by
  induction us with
  | nil => simp [flux]
  | cons q qs ih => simp [flux, ih]

theorem Diff.join {L : Nat} {a b c d : List Points} {k j w : Int}
    (h : Diff L a b k) (g : Diff L c d j) (e : k+j ≤ w) :
    Diff L (a ++ c) (b ++ d) w := by
  obtain ⟨xs, hd, hp, le, xe⟩ := h
  obtain ⟨ys, nd, ph, lb, ye⟩ := g
  refine ⟨flip xs ys, flip_nodup hd _, flip_phys hp ph, ?_, ?_⟩
  · have := flip_length xs ys
    omega
  · intro p
    rw [flip_bit xs nd, xe, ye, append_flux, append_flux]
    exact (by decide : ∀ a b c d : Bool,
      ((a ^^ b) ^^ (c ^^ d)) = ((a ^^ c) ^^ (b ^^ d))) _ _ _ _

private theorem flux_eq (xs : Points) (us : List Points) (h : ∀ s ∈ us, s.Nodup)
    (p : Sharp.Point) :
    decide (p ∈ us.foldl flip xs) = (decide (p ∈ xs) ^^ flux us p) := by
  induction us generalizing xs with
  | nil => simp [flux]
  | cons u us ih =>
    rw [List.foldl_cons, ih _ (fun s hs => h s (List.mem_cons_of_mem _ hs)),
        flip_bit _ (h u (by simp)), flux, Bool.xor_assoc]

private theorem many_distinct (xs : Points) (h : xs.Nodup) (vs : List Points) :
    (vs.foldl flip xs).Nodup := by
  induction vs generalizing xs with
  | nil => exact h
  | cons v vs ih => exact ih _ (flip_nodup h v)

/-- A change to all the charged row contributions at once can be
compensated by adding at most the allowed number of data faults. -/
theorem Diff.correct {L : Nat} {us vs : List Points} {k : Int} (h : Diff L us vs k)
    (hu : ∀ q ∈ us, q.Nodup) (hv : ∀ q ∈ vs, q.Nodup)
    {xs : Points} (hd : xs.Nodup) (hp : ∀ p ∈ xs, Sharp.physical L 0 p)
    (log : Sharp.logical L 0 (us.foldl flip xs)) :
    ∃ ys : Points, ys.Nodup ∧ (∀ p ∈ ys, Sharp.physical L 0 p) ∧
      (ys.length : Int) ≤ xs.length + k ∧ Sharp.logical L 0 (vs.foldl flip ys) := by
  obtain ⟨ds, nd, ph, le, eq⟩ := h
  have distinct := flip_nodup hd ds
  refine ⟨_, distinct, flip_phys hp ph, ?_, logical_of_perm ?_ log⟩
  · have := flip_length xs ds
    omega
  · apply List.perm_iff_count.mpr
    intro p
    rw [(many_distinct _ distinct vs).count, log.1.count]
    have he : decide (p ∈ vs.foldl flip (flip xs ds)) = decide (p ∈ us.foldl flip xs) := by
      rw [flux_eq _ _ hv, flux_eq _ _ hu, flip_bit _ nd, eq]
      exact (by decide : ∀ a b c : Bool, ((a ^^ (b ^^ c)) ^^ c) = (a ^^ b)) _ _ _
    have iff_mem := Bool.eq_iff_iff.mp he
    simp only [decide_eq_true_eq] at iff_mem
    simp only [iff_mem]

end TwoFlag.Chain
