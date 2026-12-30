import Raw

/-! Every entry in each regrouping list occurs exactly once. Row and chain
index recover the unique list position, including the virtual predecessors. -/
namespace TwoFlag.Chain

open ChainGeometry (index row)
open Sharp.Slot

private theorem index_nonneg (f : Addr) : 0 ≤ index f := by
  unfold index
  split <;> omega

private theorem placed (f : Addr) (i : Nat) (r : Int) :
    f = atRow i r ↔ index f = i ∧ row f = r := by
  constructor
  · rintro rfl
    exact ⟨ChainGeometry.index_face (by omega) _, ChainGeometry.row_face _ _⟩
  · rintro ⟨h₁,h₂⟩
    unfold atRow
    rw [← h₁, ← h₂, ChainGeometry.face_index]

private theorem bulk_mem (L i : Nat) (f : Addr) :
    f ∈ bulk L i ↔ index f = i ∧ (i : Int) ≤ row f ∧ row f < L := by
  simp only [bulk, List.mem_map, List.mem_range]
  constructor
  · rintro ⟨t,ht,h⟩
    have := (placed f i _).mp h.symm
    omega
  · rintro ⟨hi,hr,hL⟩
    refine ⟨(row f - i).toNat, by omega, ?_⟩
    exact ((placed f i _).mpr ⟨hi, by omega⟩).symm

/-- A flat map of disjoint lists is duplicate-free. -/
private theorem blocks_nd {α β : Type} {xs : List α} {g : α → List β}
    (hx : xs.Nodup) (each : ∀ i ∈ xs, (g i).Nodup)
    (unique : ∀ i ∈ xs, ∀ j ∈ xs, ∀ b, b ∈ g i → b ∈ g j → i = j) :
    (xs.flatMap g).Nodup := by
  apply List.pairwise_flatMap.mpr
  refine ⟨each, List.Pairwise.imp_of_mem ?_ hx⟩
  intro i j hi hj hij a ha b hb he
  subst b
  exact hij (unique i hi j hj a ha hb)

private theorem bulk_nd (L i : Nat) : (bulk L i).Nodup := by
  apply List.pairwise_map.mpr
  apply List.Pairwise.imp _ List.nodup_range
  intro a b hab he
  have h := congrArg row he
  simp only [atRow, ChainGeometry.row_face] at h
  omega

theorem cells_nodup (L : Nat) : (allCells L).Nodup := by
  apply blocks_nd List.nodup_range (fun i _ => bulk_nd L i)
  intro i _ j _ f h₁ h₂
  rw [bulk_mem] at h₁ h₂
  omega

theorem cell_mem (L : Nat) (f : Addr) : f ∈ allCells L ↔ cell L f := by
  have hi := index_nonneg f
  have h := ChainGeometry.nonleg_iff hi ((L : Int) - 1) (row f)
  rw [ChainGeometry.face_index] at h
  simp only [ChainGeometry.nonleg, row] at h
  simp only [allCells, List.mem_flatMap, List.mem_range, bulk_mem, cell, row]
  constructor
  · rintro ⟨i,hi',hi'',hr,hL⟩
    omega
  · intro hf
    exact ⟨(index f).toNat, by omega, by omega⟩

private theorem heads_mem (xs : List Addr) (s : Socket) :
    s ∈ xs.flatMap edgeHeads ↔ s.f ∈ xs ∧ (s.j = v0 ∨ s.j = v2) := by
  rcases s with ⟨f,j⟩
  simp only [List.mem_flatMap, edgeHeads, List.mem_cons, List.not_mem_nil, or_false,
    Socket.mk.injEq, ← and_or_left]
  constructor
  · rintro ⟨a,ha,hf,h⟩
    subst a
    exact ⟨ha,h⟩
  · rintro ⟨hf,h⟩
    exact ⟨f,hf,rfl,h⟩

private theorem free_mem (xs : List Addr) (s : Socket) :
    s ∈ xs.flatMap freeAt ↔ s.f ∈ xs ∧ (s.j = v1 ∨ s.j = v3 ∨ s.j = v5 ∨ s.j = v7) := by
  rcases s with ⟨f,j⟩
  simp only [List.mem_flatMap, freeAt, List.mem_cons, List.not_mem_nil, or_false,
    Socket.mk.injEq, ← and_or_left]
  constructor
  · rintro ⟨a,ha,hf,h⟩
    subst a
    exact ⟨ha,h⟩
  · rintro ⟨hf,h⟩
    exact ⟨f,hf,rfl,h⟩

private theorem front_one (L i : Nat) (s : Socket) (hi : i ≤ L) :
    s ∈ front L i ↔ index s.f = i ∧
      ((row s.f = (i : Int) - 1 ∧ s.j = v2) ∨
      ((i : Int) ≤ row s.f ∧ row s.f ≤ L ∧ (s.j = v0 ∨ s.j = v2))) := by
  rcases s with ⟨f,j⟩
  simp only [front, List.mem_cons, heads_mem, List.mem_append,
    Socket.mk.injEq, legFace, lastFace, placed, bulk_mem]
  cases j <;> simp <;> omega

private theorem other_one (L i : Nat) (s : Socket) :
    s ∈ other L i ↔ index s.f = i ∧
      (((row s.f = (i : Int) - 2 ∨ row s.f = (i : Int) - 1) ∧ s.j = v7) ∨
      ((i : Int) ≤ row s.f ∧ row s.f < L ∧ (s.j = v1 ∨ s.j = v3 ∨ s.j = v5 ∨ s.j = v7)) ∨
      (row s.f = L ∧ (s.j = v1 ∨ s.j = v3))) := by
  rcases s with ⟨f,j⟩
  simp only [other, List.mem_cons, free_mem, List.mem_append,
    Socket.mk.injEq, legFace, precursor, lastFace, placed, bulk_mem]
  cases j <;> simp <;> omega

private theorem heads_nd {xs : List Addr} (hx : xs.Nodup) :
    (xs.flatMap edgeHeads).Nodup := by
  apply blocks_nd hx
  · intro i _
    simp [edgeHeads]
  · intro i _ j _ s hi hj
    rcases s with ⟨f,t⟩
    simp [edgeHeads] at hi hj
    grind

private theorem free_nd {xs : List Addr} (hx : xs.Nodup) :
    (xs.flatMap freeAt).Nodup := by
  apply blocks_nd hx
  · intro i _
    simp [freeAt]
  · intro i _ j _ s hi hj
    rcases s with ⟨f,t⟩
    simp [freeAt] at hi hj
    grind

private theorem front_nd (L i : Nat) (hi : i ≤ L) : (front L i).Nodup := by
  unfold front
  rw [List.nodup_cons]
  constructor
  · rw [heads_mem]
    rintro ⟨h,_⟩
    rw [List.mem_append, List.mem_singleton, bulk_mem, lastFace, placed] at h
    simp only [legFace, atRow, ChainGeometry.row_face] at h
    omega
  · apply heads_nd
    rw [List.nodup_append]
    refine ⟨bulk_nd _ _, by simp, ?_⟩
    intro a ha b hb he
    subst b
    rw [List.mem_singleton, lastFace, placed] at hb
    rw [bulk_mem] at ha
    omega

theorem fronts_nodup (L : Nat) : (fronts L).Nodup := by
  apply blocks_nd List.nodup_range
  · intro i hi
    exact front_nd _ _ (by rw [List.mem_range] at hi; omega)
  · intro i hi j hj s hs ht
    rw [List.mem_range] at hi hj
    rw [front_one _ _ _ (by omega)] at hs ht
    omega

private theorem other_nd (L i : Nat) : (other L i).Nodup := by
  unfold other
  rw [List.nodup_cons, List.nodup_cons, List.nodup_append]
  refine ⟨?_, ?_, free_nd (bulk_nd L i), by simp, ?_⟩
  · intro h
    rw [List.mem_cons, List.mem_append, free_mem, bulk_mem] at h
    rcases h with h | ⟨h,_⟩ | h
    · have h' := congrArg (fun s => row s.f) h
      simp only [precursor, legFace, atRow, ChainGeometry.row_face] at h'
      omega
    · simp only [precursor, atRow, ChainGeometry.row_face] at h
      omega
    · simp at h
  · intro h
    rw [List.mem_append, free_mem, bulk_mem] at h
    rcases h with ⟨h,_⟩ | h
    · simp only [legFace, atRow, ChainGeometry.row_face] at h
      omega
    · simp at h
  · intro s hs t ht he
    subst t
    rw [free_mem, bulk_mem] at hs
    have h : s.f = lastFace L i := by
      simp at ht
      rcases ht with rfl | rfl <;> rfl
    rw [lastFace, placed] at h
    omega

private theorem other_family_nd (L : Nat) :
    ((List.range (L+1)).flatMap (other L)).Nodup := by
  apply blocks_nd List.nodup_range (fun i _ => other_nd L i)
  intro i _ j _ s hs ht
  rw [other_one] at hs ht
  omega


/- Spare slots belong to virtual predecessors. The final pair is the
   correction at the remote corner, independent of the parity of L. -/
private def legSpare (i : Nat) : List Socket :=
  [⟨precursor (i+1),v3⟩, ⟨precursor (i+1),v5⟩]

private theorem legSpare_mem (i : Nat) (s : Socket) :
    s ∈ legSpare i ↔ index s.f = (i : Int) + 1 ∧
      row s.f = index s.f - 2 ∧ (s.j = v3 ∨ s.j = v5) := by
  rcases s with ⟨f,j⟩
  simp only [legSpare, List.mem_cons, Socket.mk.injEq, precursor, placed]
  cases j <;> simp <;> omega

private theorem legSpare_family (L : Nat) (s : Socket) :
    s ∈ (List.range (L+1)).flatMap legSpare ↔
      1 ≤ index s.f ∧ index s.f ≤ (L : Int)+1 ∧
      row s.f = index s.f - 2 ∧ (s.j = v3 ∨ s.j = v5) := by
  simp only [List.mem_flatMap, List.mem_range, legSpare_mem]
  constructor
  · rintro ⟨i,hi,hf,hr,h⟩
    exact ⟨by omega, by omega, hr, h⟩
  · rintro ⟨hi,hL,hr,h⟩
    exact ⟨(index s.f - 1).toNat, by omega, by omega, hr, h⟩

private theorem spare_mem (L : Nat) (s : Socket) :
    s ∈ spare L ↔ row s.f = index s.f - 2 ∧
      ((1 ≤ index s.f ∧ index s.f ≤ (L : Int)+1 ∧ (s.j = v3 ∨ s.j = v5)) ∨
       (index s.f = (L : Int)+1 ∧ s.j = v7) ∨
       (index s.f = (L : Int)+2 ∧ s.j = v3)) := by
  change s ∈ (List.range (L+1)).flatMap legSpare ++
    [⟨precursor (L+1),v7⟩, ⟨precursor (L+2),v3⟩] ↔ _
  rcases s with ⟨f,j⟩
  simp only [List.mem_append, legSpare_family, List.mem_cons, Socket.mk.injEq, precursor, placed]
  cases j <;> simp <;> omega

private theorem spare_nd (L : Nat) : (spare L).Nodup := by
  change ((List.range (L+1)).flatMap legSpare ++
    ([⟨precursor (L+1),v7⟩, ⟨precursor (L+2),v3⟩] : List Socket)).Nodup
  rw [List.nodup_append]
  refine ⟨?_,by simp,?_⟩
  · apply blocks_nd List.nodup_range
    · intro i _
      simp [legSpare]
    · intro i _ j _ s hi hj
      rw [legSpare_mem] at hi hj
      omega
  · intro s hs t ht he
    subst t
    rw [legSpare_family] at hs
    rcases s with ⟨f,j⟩
    simp only [List.mem_cons, Socket.mk.injEq, precursor, placed] at ht
    cases j <;> simp at ht hs <;> omega

theorem others_nodup (L : Nat) : (others L).Nodup := by
  apply List.nodup_append.mpr
  refine ⟨other_family_nd L,spare_nd L,?_⟩
  intro s hs t ht he
  subst t
  rcases s with ⟨f,j⟩
  rw [spare_mem] at ht
  rw [List.mem_flatMap] at hs
  obtain ⟨i,hi,hs⟩ := hs
  rw [List.mem_range] at hi
  rw [other_one] at hs
  cases j <;> simp at ht hs <;> omega

/- Replace the outer range lookup by its unique index. -/
private theorem front_region (L : Nat) (s : Socket) :
    s ∈ fronts L ↔ index s.f ≤ L ∧
      ((row s.f = index s.f - 1 ∧ s.j = v2) ∨
      (index s.f ≤ row s.f ∧ row s.f ≤ L ∧ (s.j = v0 ∨ s.j = v2))) := by
  have hi := index_nonneg s.f
  simp only [fronts, List.mem_flatMap, List.mem_range]
  constructor
  · rintro ⟨i, h, hs⟩
    rw [front_one _ _ _ (by omega)] at hs
    rw [hs.1]
    exact ⟨by omega, hs.2⟩
  · rintro ⟨h,hs⟩
    refine ⟨(index s.f).toNat, by omega, ?_⟩
    rw [front_one _ _ _ (by omega), Int.toNat_of_nonneg hi]
    exact ⟨rfl,hs⟩

private theorem other_region (L : Nat) (s : Socket) :
    s ∈ (List.range (L+1)).flatMap (other L) ↔ index s.f ≤ L ∧
      (((row s.f = index s.f - 2 ∨ row s.f = index s.f - 1) ∧ s.j = v7) ∨
      (index s.f ≤ row s.f ∧ row s.f < L ∧ (s.j = v1 ∨ s.j = v3 ∨ s.j = v5 ∨ s.j = v7)) ∨
      (row s.f = L ∧ (s.j = v1 ∨ s.j = v3))) := by
  have hi := index_nonneg s.f
  simp only [List.mem_flatMap, List.mem_range, other_one]
  constructor
  · rintro ⟨i, h, he, hs⟩
    rw [he]
    exact ⟨by omega,hs⟩
  · rintro ⟨h,hs⟩
    refine ⟨(index s.f).toNat, by omega, ?_⟩
    rw [Int.toNat_of_nonneg hi]
    exact ⟨rfl,hs⟩

theorem front_mem (L : Nat) (s : Socket) :
    s ∈ fronts L ↔ Sharp.physical L 0 (site s) ∧ evenSlot s.j = true ∧ inner s.j = true := by
  rw [front_region]
  rcases s with ⟨⟨a,b⟩,j⟩
  by_cases hk : 0 < ChainGeometry.k (a,b) <;> by_cases he : (a+b) % 2 = 0 <;>
    cases j <;> simp [index, hk, row, site, normalize, he, Sharp.physical, Sharp.atOct,
      Sharp.rho, evenSlot, inner] <;>
    simp only [ChainGeometry.k, row] at hk ⊢ <;> omega

theorem other_mem (L : Nat) (s : Socket) :
    s ∈ others L ↔ Sharp.physical L 0 (site s) ∧ evenSlot s.j = false := by
  rw [others, List.mem_append, other_region, spare_mem]
  rcases s with ⟨⟨a,b⟩,j⟩
  by_cases hk : 0 < ChainGeometry.k (a,b) <;> by_cases he : (a+b) % 2 = 0 <;>
    cases j <;> simp [index, hk, row, site, normalize, he, Sharp.physical, Sharp.atOct,
      Sharp.rho, evenSlot] <;>
    simp only [ChainGeometry.k, row] at hk ⊢ <;> omega

end TwoFlag.Chain
