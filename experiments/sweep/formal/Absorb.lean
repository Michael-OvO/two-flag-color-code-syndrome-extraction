/-
  Eliminate all flag-neutral four-body selections without changing the
  syndrome or the logical class. Orders may differ from face to
  face. A complementary correction changes the logical by a check row.
-/
import Stabilizers
import Four
import Toggle
import Moves

namespace TwoFlag.Chain

abbrev Layout := Sharp.Face → Points

structure Short where
  face : Sharp.Face
  fault : Four

def Short.valid (L : Nat) (order : Layout) (u : Short) : Prop :=
  Sharp.actual L 0 u.face ∧ (order u.face).Perm (Sharp.checkPoints L u.face) ∧
    (order u.face).length = 4

def Short.data (order : Layout) (u : Short) : Points := u.fault.data (order u.face)

theorem Short.support {L : Nat} {order : Layout} {u : Short} (h : Short.valid L order u) :
    (Short.data order u).Nodup ∧
      (∀ p ∈ Short.data order u, Sharp.physical L 0 p) := by
  have hs := u.fault.sub (order u.face)
  obtain ⟨nd, ph, _⟩ := check_closed h.1
  exact ⟨hs.nodup (h.2.1.nodup_iff.mpr nd), fun p hp =>
    ph p (h.2.1.mem_iff.mp (hs.subset hp))⟩

private theorem size_subset {ps qs : Points} (hn : ps.Nodup) (hs : ps ⊆ qs) :
    ps.length ≤ qs.length := by
  induction ps generalizing qs with
  | nil => simp
  | cons p ps ih =>
    obtain ⟨fresh, hn⟩ := List.nodup_cons.mp hn
    have mem : p ∈ qs := hs (by simp)
    have pos := List.length_pos_of_mem mem
    have ht : ps ⊆ qs.erase p := by
      intro q hq
      have hne : q ≠ p := fun he => fresh (he ▸ hq)
      exact (List.mem_erase_of_ne hne).mpr (hs (List.mem_cons_of_mem _ hq))
    have h := ih hn ht
    rw [List.length_erase_of_mem mem] at h
    rw [List.length_cons]
    omega

private theorem cut_length (ps : Points) (f : Sharp.Point → Bool) :
    (ps.filter f).length + (ps.filter (fun p => !(f p))).length = ps.length := by
  induction ps with
  | nil => rfl
  | cons p ps ih => cases h : f p <;> simp [h] <;> omega

/-- Changing the initial word on a set A can change the result only on A. -/
private theorem same_moves (p : Sharp.Point) (ms : List Move) {xs ys : Points}
    (h : p ∈ xs ↔ p ∈ ys) :
    p ∈ ms.foldl Move.act xs ↔ p ∈ ms.foldl Move.act ys := by
  induction ms generalizing xs ys with
  | nil => exact h
  | cons u us ih =>
    simp only [List.foldl_cons]
    apply ih
    simp only [Move.act, Sharp.xorBlock_mem, h]

private theorem same_flips (p : Sharp.Point) (qs : List Points)
    (hd : ∀ q ∈ qs, q.Nodup) {xs ys : Points}
    (h : p ∈ xs ↔ p ∈ ys) :
    p ∈ qs.foldl flip xs ↔ p ∈ qs.foldl flip ys := by
  induction qs generalizing xs ys with
  | nil => exact h
  | cons q qs ih =>
    simp only [List.foldl_cons]
    apply ih (fun z hz => hd z (List.mem_cons_of_mem _ hz))
    have hq := hd q (by simp)
    simpa only [decide_eq_true_eq] using Bool.eq_iff_iff.mp
      (show decide (p ∈ flip xs q) = decide (p ∈ flip ys q) by
        rw [flip_bit _ hq, flip_bit _ hq]; simp only [h])

private theorem short_choice {L : Nat} {order : Layout} {u : Short}
    (hv : Short.valid L order u) (ms : List Move) {ys : Points}
    (log : Sharp.logical L 0 ys) :
    ∃ zs ds : Points, Sharp.logical L 0 zs ∧ ds.length ≤ u.fault.price ∧
      ∀ p, p ∉ ds → (p ∈ ms.foldl Move.act zs ↔
        p ∈ flip (ms.foldl Move.act ys) (Short.data order u)) := by
  let qt := order u.face
  let d := Short.data order u
  have sub : d ⊆ qt := (u.fault.sub qt).subset
  have hn : d.Nodup := (Short.support hv).1
  obtain ⟨nd, ph, even, par⟩ := check_closed hv.1
  rcases u.fault.neutral hv.2.2 with h | h
  · refine ⟨ys, d, log, h, ?_⟩
    intro p hp
    have eq := flip_bit (ms.foldl Move.act ys) hn p
    simpa [hp, d] using (Bool.eq_iff_iff.mp eq).symm
  · let rem := qt.filter fun p => !(decide (p ∈ d))
    have bound : rem.length ≤ u.fault.price := by
      have hh := cut_length qt (fun p => decide (p ∈ d))
      have le : d.length ≤ (qt.filter fun p => decide (p ∈ d)).length := by
        apply size_subset hn
        intro p hp
        exact List.mem_filter.mpr ⟨sub hp, by simp [hp]⟩
      have sz : qt.length = 4 := hv.2.2
      change 4 ≤ u.fault.price + d.length at h
      change _ + rem.length = _ at hh
      omega
    refine ⟨_, rem, flip_logical log nd ph even par, bound, ?_⟩
    intro p hp
    have he : p ∈ Sharp.checkPoints L u.face ↔ p ∈ d := by
      rw [← hv.2.1.mem_iff]
      exact ⟨fun hq => Classical.byContradiction fun hnot =>
        hp (List.mem_filter.mpr ⟨hq, by simp [hnot]⟩), fun hq => sub hq⟩
    have mov : ∀ (zs : Points), p ∈ ms.foldl Move.act (flip zs (Sharp.checkPoints L u.face)) ↔
        p ∈ flip (ms.foldl Move.act zs) d := by
      intro zs
      induction ms generalizing zs with
      | nil =>
        simp only [List.foldl_nil]
        simpa only [decide_eq_true_eq] using Bool.eq_iff_iff.mp
          (show decide (p ∈ flip zs (Sharp.checkPoints L u.face)) = decide (p ∈ flip zs d) by
            rw [flip_bit _ nd, flip_bit _ hn]; simp only [he])
      | cons a ms ih =>
        simp only [List.foldl_cons]
        refine Iff.trans (same_moves p ms ?_) (ih (Move.act zs a))
        have flip_mem (xs : Points) :
            p ∈ flip xs (Sharp.checkPoints L u.face) ↔
            (p ∈ xs ∧ p ∉ d) ∨ (p ∉ xs ∧ p ∈ d) := by
          have hbit := Bool.eq_iff_iff.mp (flip_bit xs nd p)
          rw [decide_eq_true_eq] at hbit
          rw [hbit]
          by_cases hx : p ∈ xs <;> by_cases ht : p ∈ d <;> simp [hx,he,ht]
        simp only [Move.act, Sharp.xorBlock_mem, flip_mem]
        grind
    exact mov ys

/-- Eliminate all four-body selections at once. The price paid on them
covers any increase of the remaining ordinary data support. -/
theorem absorb_four {L : Nat} {order : Layout} (ms : List Move)
    (hm : Legal L ms) (rs : List Short) (hv : ∀ u ∈ rs, Short.valid L order u)
    {ys : Points} (log : Sharp.logical L 0 ys) :
    ∃ zs : Points, Sharp.logical L 0 zs ∧
      (ms.foldl Move.act zs).length ≤
        ((rs.map (Short.data order)).foldl flip (ms.foldl Move.act ys)).length +
          (rs.map fun u => u.fault.price).sum := by
  induction rs generalizing ys with
  | nil => exact ⟨ys, log, Nat.le_refl _⟩
  | cons u rs ih =>
    have head := hv u (by simp)
    have tail : ∀ a ∈ rs, Short.valid L order a :=
      fun a ha => hv a (List.mem_cons_of_mem _ ha)
    obtain ⟨ys', ds, log', paid, same⟩ := short_choice head ms log
    obtain ⟨zs, hl, le⟩ := ih tail log'
    let qs := rs.map (Short.data order)
    have hd : ∀ q ∈ qs, q.Nodup := by
      intro q hq
      obtain ⟨v, hv, rfl⟩ := List.mem_map.mp hq
      exact (Short.support (tail v hv)).1
    let a := ms.foldl Move.act ys'
    let b := flip (ms.foldl Move.act ys) (Short.data order u)
    have nd : (qs.foldl flip a).Nodup := by
      have aux (xs : Points) (hn : xs.Nodup) (ts : List Points) : (ts.foldl flip xs).Nodup := by
        induction ts generalizing xs with
        | nil => exact hn
        | cons t ts hi => exact hi _ (flip_nodup hn t)
      exact aux a (fold_valid hm log'.1 log'.2.1).1 qs
    have bound : (qs.foldl flip a).length ≤ (qs.foldl flip b ++ ds).length := by
      apply size_subset nd
      intro p hp
      apply List.mem_append.mpr
      by_cases he : p ∈ ds
      · exact Or.inr he
      · exact Or.inl ((same_flips p qs hd (same p he)).mp hp)
    rw [List.length_append] at bound
    refine ⟨zs, hl, ?_⟩
    simp only [List.map_cons, List.foldl_cons, List.sum_cons]
    change _ ≤ (qs.foldl flip b).length + (u.fault.price + _)
    change _ ≤ (qs.foldl flip a).length + _ at le
    omega

end TwoFlag.Chain
