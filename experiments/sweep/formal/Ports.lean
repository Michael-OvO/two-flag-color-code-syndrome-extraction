import Raw

/-! Two coordinate systems for physical vertices and the finite list of all sites. -/
namespace TwoFlag.Chain

private theorem site_plug (f : Addr) (j : Sharp.Slot) :
    site (plug f j) = Sharp.atOct f.1 f.2 j := by
  by_cases h : (f.1+f.2)%2 = 0 <;> cases j <;> simp [site,plug,normalize,h,Sharp.rho]

theorem site_input (p : Sharp.Point) : site (input p) = p := by
  rcases p with ⟨i,j,k⟩
  cases k <;> simp [input,site_plug,Sharp.atOct]

theorem site_output (p : Sharp.Point) : site (output p) = p := by
  rcases p with ⟨i,j,k⟩
  cases k <;> simp [output,site_plug,Sharp.atOct]

theorem input_site (s : Socket) (h : inner s.j = true) : input (site s) = s := by
  rcases s with ⟨⟨i,j⟩,k⟩
  by_cases he : (i+j)%2 = 0 <;> cases k <;>
    simp [inner,site,input,plug,normalize,he,Sharp.rho,Sharp.atOct] at h ⊢

theorem output_site (s : Socket) (h : inner s.j = false) : output (site s) = s := by
  rcases s with ⟨⟨i,j⟩,k⟩
  by_cases he : (i+j)%2 = 0 <;> cases k <;>
    simp [inner,site,output,plug,normalize,he,Sharp.rho,Sharp.atOct] at h ⊢

theorem input_inner (p : Sharp.Point) : inner (input p).j = true := by
  rcases p with ⟨i,j,k⟩
  cases k <;> simp [input,plug,normalize] <;> split <;> rfl

theorem output_outer (p : Sharp.Point) : inner (output p).j = false := by
  rcases p with ⟨i,j,k⟩
  cases k <;> simp [output,plug,normalize] <;> split <;> rfl

theorem port_parity (p : Sharp.Point) :
    evenSlot (output p).j = evenSlot (input p).j := by
  rcases p with ⟨i,j,k⟩
  cases k <;> simp [input,output,plug,normalize] <;>
    split <;> split <;> first | rfl | omega

private theorem grid_nodup (n : Nat) (f : Nat → List Sharp.Point) (key : Sharp.Point → Int)
    (hd : ∀ i, (f i).Nodup) (hk : ∀ i, ∀ p ∈ f i, key p = i) :
    ((List.range n).flatMap f).Nodup := by
  apply List.pairwise_flatMap.mpr
  refine ⟨fun i _ => hd i, ?_⟩
  apply List.Pairwise.imp _ List.nodup_range
  intro i j hij p hp q hq he
  subst q
  have ha := hk i p hp
  have hb := hk j p hq
  omega

/-- Enumerate the complete squares of the ambient rectangle, including
the boundary outside the checked squares. Restrict to physical points. -/
theorem universe_list (L : Nat) :
    ∃ qs : List Sharp.Point, qs.Nodup ∧ ∀ p, p ∈ qs ↔ Sharp.physical L 0 p := by
  let row (i : Nat) := (List.range (L+2)).flatMap (fun (j : Nat) => Sharp.square i j)
  let grid := (List.range (L+2)).flatMap row
  have hd : grid.Nodup := by
    apply grid_nodup (L+2) row Sharp.Point.i
    · intro i
      apply grid_nodup (L+2) (fun (j : Nat) => Sharp.square i j) Sharp.Point.j
      · intro j
        simp [Sharp.square]
      · intro j p hp
        simp [Sharp.square] at hp
        rcases hp with rfl | rfl | rfl | rfl <;> rfl
    · intro i p hp
      obtain ⟨j,_,hp⟩ := List.mem_flatMap.mp hp
      simp [Sharp.square] at hp
      rcases hp with rfl | rfl | rfl | rfl <;> rfl
  refine ⟨grid.filter (fun p => decide (Sharp.physical L 0 p)),hd.filter _,?_⟩
  intro p
  rw [List.mem_filter,decide_eq_true_eq]
  constructor
  · exact And.right
  · intro hp
    refine ⟨?_,hp⟩
    rcases p with ⟨i,j,k⟩
    simp only [Sharp.physical] at hp
    have hi : (i.toNat : Int) = i := by omega
    have hj : (j.toNat : Int) = j := by omega
    refine List.mem_flatMap.mpr ⟨i.toNat,List.mem_range.mpr (by omega),?_⟩
    refine List.mem_flatMap.mpr ⟨j.toNat,List.mem_range.mpr (by omega),?_⟩
    cases k <;> simp [Sharp.square,hi,hj]

end TwoFlag.Chain
