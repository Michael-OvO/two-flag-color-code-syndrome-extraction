import Valid
import CSSParity

/-!
# Errors of even weight

An error that violates no check and acts on an even number of qubits is a product of checks, so it does no harm.
-/
set_option autoImplicit false
namespace Spec

open TwoFlag.Chain (Points)

theorem value_add (f g : Sharp.Face → Int) (p : Sharp.Point) :
    Sharp.value (fun F => f F + g F) p = Sharp.value f p + Sharp.value g p := by
  rcases p with ⟨i, j, k⟩
  cases k <;> simp only [Sharp.value] <;> omega

theorem value_mod (f g : Sharp.Face → Int) (h : ∀ F, f F % 2 = g F % 2) (p : Sharp.Point) :
    Sharp.value f p % 2 = Sharp.value g p % 2 := by
  rcases p with ⟨i, j, k⟩
  cases k <;> simp only [Sharp.value]
  · have := h (.sq i j); have := h (.oct i j); have := h (.oct (i-1) j); omega
  · have := h (.sq i j); have := h (.oct i j); have := h (.oct i (j-1)); omega
  · have := h (.sq i j); have := h (.oct (i-1) j); have := h (.oct (i-1) (j-1)); omega
  · have := h (.sq i j); have := h (.oct i (j-1)); have := h (.oct (i-1) (j-1)); omega

/-- The sum of the checks in a list. -/
def sum (Gs : List Sharp.Face) (H : Sharp.Face) : Int := ((Gs.map fun F => Sharp.unit F H).sum)

theorem value_sum {L : Nat} (p : Sharp.Point) (hp : Sharp.physical L 0 p) (Gs : List Sharp.Face) (h : ∀ F ∈ Gs, Sharp.actual L 0 F) :
    Sharp.value (sum Gs) p % 2 = ((Gs.countP fun F => decide (p ∈ Sharp.checkPoints L F) : Nat) : Int) % 2 := by
  induction Gs with
  | nil => rcases p with ⟨i, j, k⟩; cases k <;> simp [Sharp.value, sum]
  | cons F Gs ih =>
    have hi := ih fun G hG => h G (List.mem_cons_of_mem _ hG)
    have one := Sharp.dot_is_intersection (h F (by simp)) (ps := [p]) (by simpa using hp)
    have : sum (F :: Gs) = fun H => Sharp.unit F H + sum Gs H := by funext H; simp [sum]
    rw [this, value_add, List.countP_cons]
    simp only [Sharp.dot, Sharp.intersection, List.filter_cons, List.filter_nil] at one
    by_cases m : p ∈ Sharp.checkPoints L F
    · simp only [m, decide_true, if_true, List.length_cons, List.length_nil] at one ⊢
      omega
    · simp only [m, decide_false, Bool.false_eq_true, if_false, List.length_nil] at one ⊢
      omega

theorem sum_count (Gs : List Sharp.Face) (nd : Gs.Nodup) (H : Sharp.Face) : sum Gs H = if H ∈ Gs then 1 else 0 := by
  induction Gs with
  | nil => simp [sum]
  | cons F Gs ih =>
    obtain ⟨fresh, nd⟩ := List.nodup_cons.mp nd
    have hi := ih nd
    have : sum (F :: Gs) H = Sharp.unit F H + sum Gs H := by simp [sum]
    rw [this, hi, Sharp.unit]
    by_cases e : F = H
    · subst e; simp [fresh]
    · simp [e, Ne.symm e]

/-- The checks of the patch, each once. -/
theorem all_checks (L : Nat) : ∃ Fs : List Sharp.Face, Fs.Nodup ∧ ∀ F, F ∈ Fs ↔ Sharp.actual L 0 F := by
  let n : List Int := (List.range (L+2)).map fun k : Nat => (k : Int) - 1
  have mem (i : Int) (h : -1 ≤ i) (h' : i ≤ L) : i ∈ n :=
    List.mem_map.mpr ⟨(i+1).toNat, List.mem_range.mpr (by omega), by omega⟩
  obtain ⟨Fs, nd, hF⟩ := dedup ((n.flatMap fun i => n.flatMap fun j => [Sharp.Face.sq i j, .oct i j]).filter
    fun F => open Classical in decide (Sharp.actual L 0 F))
  refine ⟨Fs, nd, fun F => ?_⟩
  rw [hF, List.mem_filter]
  simp only [decide_eq_true_eq]
  refine ⟨fun h => h.2, fun h => ⟨?_, h⟩⟩
  cases F with
  | sq i j =>
    obtain ⟨h1, h2, h3⟩ := h
    exact List.mem_flatMap.mpr ⟨i, mem i (by omega) (by omega), List.mem_flatMap.mpr ⟨j, mem j (by omega) (by omega), by simp⟩⟩
  | oct i j =>
    have : -1 ≤ i ∧ i ≤ L ∧ -1 ≤ j ∧ j ≤ L := by simp only [Sharp.actual] at h; omega
    exact List.mem_flatMap.mpr ⟨i, mem i this.1 this.2.1, List.mem_flatMap.mpr ⟨j, mem j this.2.2.1 this.2.2.2, by simp⟩⟩

theorem products {L : Nat} {e : List Qubit} (nd : e.Nodup) (on : ∀ q ∈ e, OnCode L q)
    (none' : ∀ a : Face, a.On L → odd (a.qubits.countP fun q => q ∈ e) = false) (even : odd e.length = false) :
    ∃ fs : List Face, (∀ a ∈ fs, a.On L) ∧ ∀ q, q ∈ e ↔ odd (fs.countP fun a => q ∈ a.qubits) = true := by
  obtain ⟨ys, h1, h2, h3⟩ := points_of e nd on
  have mem (q : Qubit) : decide (q ∈ e) = true ↔ q ∈ ys.map Sharp.xy := by rw [h3, decide_eq_true_eq]
  have closed : TwoFlag.Chain.closedSupport L ys := ⟨h1, h2, fun F hF => by
    rw [Sharp.dot_is_intersection hF h2, ← is_cut h1 mem hF]
    obtain ⟨a, ha, e'⟩ := of_check hF
    have := none' a ha
    rw [e', odd, beq_eq_false_iff_ne] at this
    omega⟩
  have len : ys.length % 2 = 0 := by
    rw [← h3, List.length_map, odd, beq_eq_false_iff_ne] at even; omega
  obtain ⟨f, support, eval⟩ := (TwoFlag.Chain.stabilizer_iff closed).mpr len
  obtain ⟨Fs, ndF, hF⟩ := all_checks L
  let Gs := Fs.filter fun F => decide (f F % 2 = 1)
  have act : ∀ F ∈ Gs, Sharp.actual L 0 F := fun F h => (hF F).mp (List.mem_filter.mp h).1
  have faces : ∀ Gs : List Sharp.Face, (∀ F ∈ Gs, Sharp.actual L 0 F) → ∃ fs : List Face, (∀ a ∈ fs, a.On L) ∧
      ∀ q, fs.countP (fun a => decide (q ∈ a.qubits)) = Gs.countP fun F => decide (q ∈ (Sharp.checkPoints L F).map Sharp.xy) := by
    intro Gs
    induction Gs with
    | nil => exact fun _ => ⟨[], by simp, fun _ => rfl⟩
    | cons F Gs ih =>
      intro h
      obtain ⟨fs, f1, f2⟩ := ih fun G hG => h G (List.mem_cons_of_mem _ hG)
      obtain ⟨a, ha, e'⟩ := of_check (h F (by simp))
      refine ⟨a :: fs, fun b hb => ?_, fun q => by rw [List.countP_cons, List.countP_cons, f2, e']⟩
      rcases List.mem_cons.mp hb with rfl | hb
      · exact ha
      · exact f1 b hb
  obtain ⟨fs, f1, f2⟩ := faces Gs act
  refine ⟨fs, f1, fun q => ?_⟩
  by_cases hq : OnCode L q
  · obtain ⟨p, hp, rfl⟩ := on_code.mp hq
    have v := value_sum p hp Gs act
    rw [← value_mod f (sum Gs) (fun H => ?_) p, eval p hp] at v
    · rw [f2]
      simp only [mem_xy]
      rw [← h3, mem_xy, odd, beq_iff_eq]
      by_cases m : p ∈ ys
      · rw [if_pos m] at v; exact ⟨fun _ => by omega, fun _ => m⟩
      · rw [if_neg m] at v; exact ⟨fun h => absurd h m, fun h => by omega⟩
    · rw [sum_count Gs (ndF.filter _)]
      by_cases a : Sharp.actual L 0 H
      · by_cases o : f H % 2 = 1
        · rw [if_pos (List.mem_filter.mpr ⟨(hF H).mpr a, by simpa using o⟩), o]; rfl
        · rw [if_neg fun h => o (by simpa using (List.mem_filter.mp h).2)]; omega
      · rw [support H a, if_neg fun h => a (act H h)]
  · refine ⟨fun h => absurd (on q h) hq, fun h => ?_⟩
    rw [List.countP_eq_zero.mpr fun a ha => by simpa using fun m => hq ⟨a, f1 a ha, m⟩] at h
    cases h

end Spec
